"""Startup-resilience coverage: the app must boot even when MySQL is down.

These tests run against synthetic unreachable MySQL engines (documented RFC 5737
TEST-NET addresses) with small timeouts so failures happen in seconds, never
minutes. They prove:

* the lifespan does not abort when init_db() cannot reach MySQL,
* /api/health answers regardless of database state,
* database-backed endpoints return a structured 503 instead of hanging,
* the background retry loop keeps trying with exponential backoff until the
  schema is initialized.
"""

from __future__ import annotations

import asyncio
import os

# Pin this module to an in-memory database before importing the application so
# it works both inside the full suite and when run standalone, regardless of
# any local MySQL .env file.
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-with-more-than-thirty-two-characters"

from backend.app.core.config import get_settings
from backend.app.core.database import (
    get_engine,
    get_health_check_engine,
    get_session_factory,
)

get_settings.cache_clear()
get_engine.cache_clear()
get_session_factory.cache_clear()
get_health_check_engine.cache_clear()

import backend.app.main as main_module
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.api import router as router_module
from backend.app.core import database as db_module
from backend.app.core.config import Settings
from backend.app.main import create_app

# A host that cannot be reached; used with 1s connect timeouts so each probe
# fails within a second instead of blocking the test.
UNREACHABLE_URL = "mysql+pymysql://user:password@10.255.255.1:3306/unreachable"


def _unreachable_engine():
    return db_module.create_engine_from_url(
        UNREACHABLE_URL,
        connect_timeout_seconds=1,
        read_timeout_seconds=1,
        write_timeout_seconds=1,
        pool_timeout_seconds=1,
    )


def test_lifespan_and_health_survive_unreachable_database(monkeypatch):
    """The app starts and /api/health answers while MySQL is unreachable."""
    monkeypatch.setenv("DB_INIT_RETRY_ATTEMPTS", "2")
    monkeypatch.setenv("DB_INIT_RETRY_DELAY_SECONDS", "1")
    monkeypatch.setenv("DB_STARTUP_TIMEOUT_SECONDS", "30")
    monkeypatch.setattr(db_module, "get_settings", Settings.from_env)
    monkeypatch.setattr(main_module, "get_settings", Settings.from_env)
    monkeypatch.setattr(db_module, "get_engine", lambda: _unreachable_engine())
    monkeypatch.setattr(router_module, "check_db_connected", lambda: False)

    with TestClient(main_module.create_app()) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "database": "unavailable", "ml_models": "ready"}


def test_db_dependent_endpoint_returns_503_when_database_down(monkeypatch):
    """login is database-backed; with MySQL down it must answer 503, not hang."""
    bad_engine = _unreachable_engine()
    monkeypatch.setattr(
        db_module,
        "get_session_factory",
        lambda: sessionmaker(bind=bad_engine, autoflush=False, expire_on_commit=False),
    )
    with TestClient(main_module.create_app()) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "user@example.com", "password": "secure-password"},
        )
    assert login.status_code == 503
    assert login.json()["error"]["code"] == "database_unavailable"


def test_health_reports_connected_when_database_is_reachable():
    """Sanity check: the same health endpoint reports the happy path too."""
    with TestClient(main_module.create_app()) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "database": "connected", "ml_models": "ready"}


def test_background_retry_loop_stops_when_database_comes_back(monkeypatch):
    """_retry_db_until_ready keeps retrying with exponential backoff until success."""
    attempts = {"count": 0}
    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def flaky_init(settings):
        attempts["count"] += 1
        return attempts["count"] >= 3

    async def fast_sleep(seconds):
        sleeps.append(float(seconds))
        await real_sleep(0)

    monkeypatch.setattr(main_module, "_init_db_with_deadline", flaky_init)
    monkeypatch.setattr(main_module.asyncio, "sleep", fast_sleep)

    asyncio.run(main_module._retry_db_until_ready(db_module.get_settings()))

    assert attempts["count"] == 3
    # Base delay (2s) then twice that (4s); the loop exits on the next success.
    assert sleeps == [2.0, 4.0]
