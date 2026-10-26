"""HTTP-level integration coverage for the authenticated workspace journey."""

from __future__ import annotations

import os

from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-thirty-two-characters")

from backend.app.main import create_app


def test_authenticated_workspace_flow_uses_only_the_calling_users_data():
    with TestClient(create_app()) as client:
        register = client.post("/api/auth/register", json={"email": "flow@example.com", "password": "secure-password", "full_name": "Flow User"})
        assert register.status_code == 201
        token = client.post("/api/auth/login", json={"email": "flow@example.com", "password": "secure-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        assert client.put("/api/auth/profile", headers=headers, json={"current_role": "Data Analyst", "years_experience": 2, "preferred_roles": ["Data Scientist"]}).status_code == 200
        assert client.post("/api/skills/analyze", headers=headers, json={"target_role": "data scientist", "skills": "python, sql"}).status_code == 200
        roadmap = client.post("/api/roadmap/generate", headers=headers, json={"target_role": "data scientist", "skills": "python, sql"})
        assert roadmap.status_code == 200
        roadmap_id = roadmap.json()["roadmap_id"]
        milestone_order = roadmap.json()["milestones"][0]["week"]
        update = client.put("/api/roadmap/progress", headers=headers, json={"roadmap_id": roadmap_id, "milestone_order": milestone_order, "status": "completed", "completion_percent": 100})
        assert update.status_code == 200
        saved = client.get("/api/roadmap", headers=headers)
        assert saved.status_code == 200
        assert saved.json()[0]["roadmap_data"]["milestones"][0]["status"] == "completed"
        assert saved.json()[0]["roadmap_data"]["milestones"][0]["completion_percent"] == 100
        other_register = client.post("/api/auth/register", json={"email": "other-flow@example.com", "password": "secure-password", "full_name": "Other Flow"})
        assert other_register.status_code == 201
        other_token = client.post("/api/auth/login", json={"email": "other-flow@example.com", "password": "secure-password"}).json()["access_token"]
        assert client.get("/api/roadmap", headers={"Authorization": f"Bearer {other_token}"}).json() == []
        resume = client.post("/api/resume/upload", headers=headers, files={"file": ("resume.txt", b"Flow User\nSkills\nPython, SQL\nProjects\nBuilt a dashboard", "text/plain")})
        assert resume.status_code == 200, resume.text
        resume_id = resume.json()["resume_id"]
        assert resume.json()["duplicate"] is False
        duplicate = client.post("/api/resume/upload", headers=headers, files={"file": ("same-resume.txt", b"Flow User\nSkills\nPython, SQL\nProjects\nBuilt a dashboard", "text/plain")})
        assert duplicate.status_code == 200, duplicate.text
        assert duplicate.json()["resume_id"] == resume_id
        assert duplicate.json()["duplicate"] is True
        different = client.post("/api/resume/upload", headers=headers, files={"file": ("updated-resume.txt", b"Flow User\nSkills\nPython, SQL, Docker\nProjects\nBuilt an API", "text/plain")})
        assert different.status_code == 200, different.text
        assert different.json()["resume_id"] != resume_id
        assert len(client.get("/api/resume/history", headers=headers).json()) == 2
        assert client.post("/api/resume/analyze", headers=headers, json={"resume_id": resume_id, "target_role": "data scientist"}).status_code == 200
        analysis_response = client.post("/api/resume/analyze", headers=headers, json={"resume_id": resume_id, "target_role": "data scientist"})
        assert analysis_response.status_code == 200
        assert analysis_response.json()["section_score"] > 0  # skills + projects sections detected
        interview = client.post("/api/interview/questions", headers=headers, json={"target_role": "data scientist", "skills": "python, sql"})
        assert interview.status_code == 200, interview.text
        assert interview.json()["questions"][0]["id"] > 0
        goal = client.post("/api/goals", headers=headers, json={"title": "Build a portfolio", "target_value": 2})
        assert goal.status_code == 201
        assert client.post(f"/api/goals/{goal.json()['id']}/progress", headers=headers, json={"value": 1, "progress_percent": 50}).status_code == 201
        assert client.post("/api/career-twin/snapshot", headers=headers, json={"note": "flow"}).status_code == 200
        for path in ["/api/career/history", "/api/skills/history", "/api/courses/recommendations", "/api/roadmap", "/api/resume/history", "/api/interview/history", "/api/career-health", "/api/goals"]:
            assert client.get(path, headers=headers).status_code == 200, path
