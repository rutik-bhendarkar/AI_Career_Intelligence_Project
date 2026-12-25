from __future__ import annotations

import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-with-more-than-thirty-two-characters"

from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.core.database import get_engine, get_session_factory

get_settings.cache_clear()
get_engine.cache_clear()
get_session_factory.cache_clear()

from backend.app.main import create_app


def test_health_auth_and_user_owned_goal_workflow():
    with TestClient(create_app()) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "database": "connected", "ml_models": "ready"}

        register = client.post("/api/auth/register", json={"email": "ada@example.com", "password": "secure-password", "full_name": "Ada Lovelace"})
        assert register.status_code == 201
        assert "password_hash" not in register.json()

        login = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "secure-password"})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        assert client.get("/api/auth/me", headers=headers).status_code == 200
        profile = client.put("/api/auth/profile", headers=headers, json={"current_role": "Data Analyst", "years_experience": 2})
        assert profile.status_code == 200
        assert profile.json()["current_role"] == "Data Analyst"

        goal = client.post("/api/goals", headers=headers, json={"title": "Build a portfolio", "target_value": 3})
        assert goal.status_code == 201
        goal_id = goal.json()["id"]
        assert client.post(f"/api/goals/{goal_id}/progress", headers=headers, json={"value": 1, "progress_percent": 33}).status_code == 201
        goals = client.get("/api/goals", headers=headers)
        assert goals.status_code == 200
        assert goals.json()[0]["current_value"] == 1

        assert client.get("/api/career-twin", headers=headers).status_code == 200
        assert client.post("/api/career-twin/snapshot", headers=headers, json={"note": "Initial baseline"}).status_code == 200
        assert client.get("/api/career-health", headers=headers).status_code == 200
        assert client.get("/api/reports", headers=headers).json() == []


def test_authentication_and_validation_errors_are_structured():
    with TestClient(create_app()) as client:
        missing_auth = client.get("/api/goals")
        assert missing_auth.status_code == 401
        assert missing_auth.json()["error"]["code"] == "not_authenticated"
        invalid = client.post("/api/auth/register", json={"email": "not-an-email", "password": "short", "full_name": ""})
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "validation_error"


def test_logout_revokes_the_current_access_token():
    with TestClient(create_app()) as client:
        client.post("/api/auth/register", json={"email": "logout@example.com", "password": "secure-password", "full_name": "Logout User"})
        token = client.post("/api/auth/login", json={"email": "logout@example.com", "password": "secure-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post("/api/auth/logout", headers=headers).status_code == 204
        revoked = client.get("/api/auth/me", headers=headers)
        assert revoked.status_code == 401
        assert revoked.json()["error"]["code"] == "invalid_token"


def test_deterministic_ai_endpoints_persist_user_history():
    with TestClient(create_app()) as client:
        client.post("/api/auth/register", json={"email": "grace@example.com", "password": "secure-password", "full_name": "Grace Hopper"})
        token = client.post("/api/auth/login", json={"email": "grace@example.com", "password": "secure-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        skills = client.post("/api/skills/analyze", headers=headers, json={"target_role": "machine learning engineer", "skills": ["python", "sql"]})
        assert skills.status_code == 200
        assert "readiness_score" in skills.json()
        assert client.get("/api/skills/history", headers=headers).status_code == 200

        path = client.post("/api/career/path", headers=headers, json={"start_role": "data analyst", "target_role": "data scientist"})
        assert path.status_code == 200
        assert path.json()["path"][0] == "data analyst"

        # This is a real input error from the source roadmap module, not a success stub.
        invalid_roadmap = client.post("/api/roadmap/generate", headers=headers, json={"target_role": "unknown role", "skills": ["python"]})
        assert invalid_roadmap.status_code == 422
        assert invalid_roadmap.json()["error"]["code"] == "invalid_ai_input"
