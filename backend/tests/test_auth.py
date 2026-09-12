"""Security-focused coverage for the public authentication contract."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-thirty-two-characters")

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.core.database import get_session_factory
from backend.app.main import create_app
from backend.app.models import (
    CareerPrediction,
    CareerRoadmap,
    CareerSnapshot,
    InterviewSession,
    MentorConversation,
    Report,
    Resume,
    SkillHistory,
    User,
)


def _register(client: TestClient, email: str, name: str) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "secure-password", "full_name": name},
    )
    assert response.status_code == 201, response.text


def _login_headers(client: TestClient, email: str) -> dict[str, str]:
    response = client.post("/api/auth/login", json={"email": email, "password": "secure-password"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_register_login_profile_and_invalid_credential_contract():
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        _register(client, "auth-ada@example.com", "Ada Lovelace")

        duplicate = client.post(
            "/api/auth/register",
            json={"email": "AUTH-ADA@example.com", "password": "secure-password", "full_name": "Another Ada"},
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["error"]["code"] == "email_in_use"

        invalid_login = client.post("/api/auth/login", json={"email": "auth-ada@example.com", "password": "wrong-password"})
        assert invalid_login.status_code == 401
        assert invalid_login.json()["error"]["code"] == "invalid_credentials"

        assert client.get("/api/auth/me").status_code == 401
        headers = _login_headers(client, "auth-ada@example.com")
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "auth-ada@example.com"
        assert "password_hash" not in me.json()

        profile = client.put(
            "/api/auth/profile",
            headers=headers,
            json={"current_role": "Data Analyst", "location": "London", "years_experience": 2},
        )
        assert profile.status_code == 200
        assert profile.json()["current_role"] == "Data Analyst"

        with get_session_factory()() as db:
            user = db.scalar(select(User).where(User.email == "auth-ada@example.com"))
            assert user is not None
            assert user.password_hash != "secure-password"
            assert user.password_hash.startswith("scrypt$")
            assert user.last_login_at is not None


def test_protected_routes_and_user_owned_data_are_isolated():
    with TestClient(create_app()) as client:
        _register(client, "isolation-a@example.com", "User A")
        _register(client, "isolation-b@example.com", "User B")
        owner_headers = _login_headers(client, "isolation-a@example.com")
        other_headers = _login_headers(client, "isolation-b@example.com")

        # Seed every persisted data category under user A. User B must never
        # receive any of these rows through its own authenticated session.
        now = datetime.now(timezone.utc)
        with get_session_factory()() as db:
            owner = db.scalar(select(User).where(User.email == "isolation-a@example.com"))
            assert owner is not None
            db.add_all([
                Resume(user=owner, original_filename="private.txt", content_hash="a" * 64),
                CareerPrediction(user=owner, predicted_role="Data Scientist", generated_at=now),
                SkillHistory(user=owner, skill_name="Python", recorded_at=now),
                CareerRoadmap(user=owner, target_role="Data Scientist", title="Private roadmap"),
                InterviewSession(user=owner, target_role="Data Scientist", started_at=now),
                CareerSnapshot(user=owner, captured_at=now),
                MentorConversation(user=owner, conversation_id="private-conversation", message_order=1, role="user", content="private", sent_at=now),
                Report(user=owner, report_type="summary", title="Private report", generated_at=now),
            ])
            db.commit()

        protected_get_routes = [
            "/api/auth/me", "/api/resume/history", "/api/career/history", "/api/skills/history",
            "/api/roadmap", "/api/interview/history", "/api/goals", "/api/mentor/history",
            "/api/career-twin/history", "/api/reports",
        ]
        for path in protected_get_routes:
            assert client.get(path).status_code == 401, path

        created = client.post("/api/goals", headers=owner_headers, json={"title": "Private goal"})
        assert created.status_code == 201
        goal_id = created.json()["id"]
        assert [goal["title"] for goal in client.get("/api/goals", headers=owner_headers).json()] == ["Private goal"]
        assert client.get("/api/goals", headers=other_headers).json() == []

        for path in [
            "/api/resume/history", "/api/career/history", "/api/skills/history", "/api/roadmap",
            "/api/interview/history", "/api/career-twin/history", "/api/mentor/history", "/api/reports",
        ]:
            assert client.get(path, headers=other_headers).json() == [], path

        cross_user_update = client.put(f"/api/goals/{goal_id}", headers=other_headers, json={"status": "completed"})
        assert cross_user_update.status_code == 404
        assert cross_user_update.json()["error"]["code"] == "goal_not_found"


def test_expired_access_token_is_rejected():
    with TestClient(create_app()) as client:
        _register(client, "expired-token@example.com", "Expired Token")
        settings = get_settings()
        now = datetime.now(timezone.utc)
        expired_token = jwt.encode(
            {
                "sub": "1", "type": "access", "iss": settings.jwt_issuer,
                "aud": settings.jwt_audience, "iat": now - timedelta(minutes=2),
                "nbf": now - timedelta(minutes=2), "exp": now - timedelta(seconds=1),
                "jti": "expired-test-token",
            },
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_token"
