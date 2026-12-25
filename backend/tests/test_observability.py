"""Regression coverage for API correlation and non-loading ML health probes."""

from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-thirty-two-characters")

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.ai_factory import check_ai_readiness


def test_responses_include_request_id_and_duration() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/health", headers={"X-Request-ID": "client-trace-123"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "client-trace-123"
    assert float(response.headers["x-response-time-ms"]) >= 0


def test_health_reports_ml_artifact_readiness_without_loading_models(monkeypatch) -> None:
    monkeypatch.setattr("backend.app.api.router.check_ai_readiness", lambda: False)
    with TestClient(create_app()) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["ml_models"] == "unavailable"
    # The actual check is artifact-only and must succeed in this checked-in project.
    assert check_ai_readiness() is True
