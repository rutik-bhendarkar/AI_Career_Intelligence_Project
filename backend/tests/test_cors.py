"""CORS coverage for the production Vercel frontend and local development."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-thirty-two-characters")

from backend.app.core.config import _parse_cors_origins, get_settings
from backend.app.core.database import get_engine, get_session_factory
from backend.app.main import create_app

VERCEL_ORIGIN = "https://ai-career-intelligence-rosy.vercel.app"


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv(
        "CORS_ORIGINS",
        f" {VERCEL_ORIGIN}/ , http://localhost:3000 , http://127.0.0.1:3000 ",
    )
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


def test_cors_origins_parsing_is_robust_to_whitespace_and_trailing_slashes() -> None:
    parsed = _parse_cors_origins(f" {VERCEL_ORIGIN}/ ,, http://localhost:3000 , http://127.0.0.1:3000 , ,")
    assert VERCEL_ORIGIN in parsed
    assert "http://localhost:3000" in parsed
    assert "http://127.0.0.1:3000" in parsed
    assert "*" not in parsed
    assert all(not origin.endswith("/") for origin in parsed)


def test_production_vercel_origin_is_allowed_for_normal_api_request(client: TestClient) -> None:
    response = client.get("/api/health", headers={"Origin": VERCEL_ORIGIN})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == VERCEL_ORIGIN


def test_production_vercel_preflight_allows_methods_and_authorization_header(client: TestClient) -> None:
    response = client.options(
        "/api/resume/upload",
        headers={
            "Origin": VERCEL_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == VERCEL_ORIGIN
    allow_methods = response.headers["access-control-allow-methods"].upper()
    for method in ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
        assert method in allow_methods
    allow_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allow_headers
    assert "content-type" in allow_headers


def test_production_vercel_origin_is_allowed_for_multipart_resume_upload(client: TestClient) -> None:
    # Multipart uploads trigger a CORS preflight; the actual POST must also echo origin.
    preflight = client.options(
        "/api/resume/upload",
        headers={
            "Origin": VERCEL_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert preflight.status_code == 200

    client.post(
        "/api/auth/register",
        json={"email": "cors-upload@example.com", "password": "secure-password", "full_name": "Cors Upload"},
    )
    token = client.post(
        "/api/auth/login",
        json={"email": "cors-upload@example.com", "password": "secure-password"},
    ).json()["access_token"]
    response = client.post(
        "/api/resume/upload",
        headers={"Origin": VERCEL_ORIGIN, "Authorization": f"Bearer {token}"},
        files={"file": ("resume.txt", b"Jane Doe\nSkills\nPython, SQL\nProjects\nBuilt a dashboard", "text/plain")},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == VERCEL_ORIGIN
    assert response.json()["resume_id"] > 0


def test_localhost_origins_still_allowed(client: TestClient) -> None:
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        response = client.get("/api/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin


def test_wildcard_origin_is_never_allowed_with_credentials() -> None:
    assert "*" not in _parse_cors_origins("*")
    assert "*" not in _parse_cors_origins("*, https://example.com")
