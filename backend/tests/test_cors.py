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


def test_cors_on_application_errors() -> None:
    app = create_app()

    @app.get("/test-unhandled-error")
    def fail():
        raise RuntimeError("test failure")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        responses = [
            test_client.get("/api/auth/me", headers={"Origin": VERCEL_ORIGIN}),
            test_client.post("/api/auth/login", headers={"Origin": VERCEL_ORIGIN}, json={}),
            test_client.get("/test-unhandled-error", headers={"Origin": VERCEL_ORIGIN}),
        ]
        assert [response.status_code for response in responses] == [401, 422, 500]
        assert all(response.headers.get("access-control-allow-origin") == VERCEL_ORIGIN for response in responses)
        forbidden = test_client.get("/test-unhandled-error", headers={"Origin": "https://untrusted.example"})
        assert "access-control-allow-origin" not in forbidden.headers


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


def test_stale_cors_env_override_never_drops_production_vercel_origin() -> None:
    # Regression: the deployed Railway host carries a stale CORS_ORIGINS with the
    # OLD local-only value (no Vercel). It must be ADDITIVE, never a replacement.
    stale = "http://localhost:3000,http://127.0.0.1:3000"
    parsed = _parse_cors_origins(stale)
    assert VERCEL_ORIGIN in parsed
    assert "http://localhost:3000" in parsed
    assert "http://127.0.0.1:3000" in parsed
    assert "localhost:3000" not in parsed  # no scheme-less junk entries
    # Same guarantees when the env value is unset/blank.
    assert VERCEL_ORIGIN in _parse_cors_origins(None)
    assert VERCEL_ORIGIN in _parse_cors_origins("  ")
    # Extra env origins are still accepted additively.
    with_extra = _parse_cors_origins(f"{stale}, https://extra.example.com")
    assert "https://extra.example.com" in with_extra
    assert VERCEL_ORIGIN in with_extra


def test_vercel_preflight_for_career_predict_with_stale_cors_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Regression: the deploy previously shipped CORS_ORIGINS=https://... local-only
    # (or unset in old code), so the exact production frontend could not reach
    # POST /api/career/predict. The preflight must now pass for the exact Vercel
    # origin even when CORS_ORIGINS still contains no Vercel entry.
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    try:
        with TestClient(create_app()) as test_client:
            preflight = test_client.options(
                "/api/career/predict",
                headers={
                    "Origin": VERCEL_ORIGIN,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "authorization,content-type",
                },
            )
            assert preflight.status_code == 200
            assert preflight.headers["access-control-allow-origin"] == VERCEL_ORIGIN
            assert preflight.headers["access-control-allow-credentials"] == "true"
            allow_headers = preflight.headers["access-control-allow-headers"].lower()
            assert "authorization" in allow_headers
            assert "content-type" in allow_headers
            # The actual browser request also echoes the origin (simple + preflighted):
            # use /api/health so the assertion never triggers heavy AI model loading.
            response = test_client.get("/api/health", headers={"Origin": VERCEL_ORIGIN})
            assert response.status_code == 200
            assert response.headers.get("access-control-allow-origin") == VERCEL_ORIGIN
    finally:
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_session_factory.cache_clear()
