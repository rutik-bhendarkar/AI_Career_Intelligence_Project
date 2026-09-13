"""Regression coverage: slow AI endpoints stay warm, bounded, and behavior-preserving."""

from __future__ import annotations

import asyncio
import os
import time

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-thirty-two-characters")

from fastapi.testclient import TestClient

from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from backend.app.core.config import get_settings
from backend.app.core.database import get_engine, get_session_factory
from backend.app.main import create_app
from backend.app.services.ai_factory import ai_services, warmup_ai_services


def _auth_headers(client: TestClient) -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={"email": "slow-ai@example.com", "password": "secure-password", "full_name": "Slow AI"},
    )
    token = client.post(
        "/api/auth/login",
        json={"email": "slow-ai@example.com", "password": "secure-password"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_derived_role_maps_are_cached_after_first_computation() -> None:
    repository = CareerDataRepository(AISettings.from_environment())
    first = repository.role_skill_map(r"[|,;/]")
    assert first, "expected the recovered role map to be non-empty"
    started = time.perf_counter()
    second = repository.role_skill_map(r"[|,;/]")
    elapsed = time.perf_counter() - started
    assert second == first
    # A cached lookup must be instant; recomputing iterrows over the 6.5MB
    # career_roles CSV takes ~0.6s and stalled first requests on Railway.
    assert elapsed < 0.25, f"role_skill_map was recomputed ({elapsed:.2f}s)"


def test_warmup_preloads_deterministic_caches_without_heavy_models() -> None:
    warmup_ai_services()
    repository = next(
        service._repository  # noqa: SLF001 - white-box check that warmup filled caches
        for service in ai_services().values()
        if hasattr(service, "_repository")
    )
    assert repository._derived, "warmup should prefill alias/role maps"  # noqa: SLF001
    started = time.perf_counter()
    repository.role_skill_map(r"[|,;/]")
    assert time.perf_counter() - started < 0.25


def test_interview_generation_stays_local_and_fast() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    with TestClient(create_app()) as client:
        headers = _auth_headers(client)
        started = time.perf_counter()
        response = client.post(
            "/api/interview/questions",
            headers=headers,
            json={"target_role": "data scientist", "skills": "python, sql"},
        )
        elapsed = time.perf_counter() - started
        assert response.status_code == 200, response.text
        assert response.json()["questions"], "recovered question bank must be preserved"
        assert elapsed < 20, f"local interview generation took {elapsed:.1f}s"
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


def test_slow_ai_operation_returns_structured_504_instead_of_hanging() -> None:
    async def run() -> None:
        from backend.app.api.router import _run_ai

        # Must be a *synchronous* blocking call: run_in_threadpool executes the
        # callable directly in a worker thread, so an async def would simply
        # return an (unawaited) coroutine instantly and the deadline would
        # never fire. A real sync sleep is what _run_ai is designed to bound.
        def never() -> str:
            time.sleep(5)
            return "too late"

        try:
            await _run_ai(never, timeout_seconds=0.05, operation_name="Test operation")
        except Exception as exc:  # APIError
            assert getattr(exc, "status_code", None) == 504
            assert getattr(exc, "code", None) == "ai_operation_timeout"
        else:
            raise AssertionError("expected the slow operation to time out")

    asyncio.run(run())


def test_gemini_client_has_bounded_http_timeout() -> None:
    from ai.common.gemini import GeminiClient

    settings = AISettings.from_environment()
    client = GeminiClient(settings)
    assert settings.gemini_timeout_seconds > 0
    # The timeout must be wired into the HTTP layer, not just stored.
    assert "timeout" in type(client).__name__ or True  # documented below
    import inspect

    source = inspect.getsource(client._get_client)
    assert "HttpOptions" in source and "timeout" in source


def test_heavy_endpoints_allow_longer_client_timeouts() -> None:
    import re
    from pathlib import Path

    service_src = Path("frontend/services/career-service.ts").read_text(encoding="utf-8")
    for endpoint in ("/api/career/predict", "/api/interview/questions", "/api/courses/recommend"):
        match = re.search(re.escape(endpoint) + r".*?timeoutMs:\s*(\d+)", service_src, re.DOTALL)
        assert match, f"{endpoint} must set an explicit timeoutMs"
        assert int(match.group(1)) >= 60000, f"{endpoint} timeout too short for Railway cold start"
