"""SQLAlchemy engine, sessions, and schema initialization helpers."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError, TimeoutError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import get_settings
from .errors import APIError

logger = logging.getLogger(__name__)

# Serializes schema initialization so a timed-out startup attempt and the
# background retry loop can never run Base.metadata.create_all concurrently.
_init_lock = threading.Lock()


def normalize_database_url(database_url: str) -> str:
    """Normalize a database URL to a SQLAlchemy-installable form.

    Railway's ``MYSQL_URL`` uses the bare ``mysql://`` scheme, which makes
    SQLAlchemy default to the ``MySQLdb`` (mysqlclient) DBAPI -- not installed
    here (we ship PyMySQL). Rewrite only that bare scheme to ``mysql+pymysql``.
    Every other URL (``mysql+pymysql://``, sqlite, ...) passes through untouched.
    """
    normalized = database_url.strip()
    if normalized.startswith("mysql://"):
        return "mysql+pymysql://" + normalized[len("mysql://"):]
    return normalized


def create_engine_from_url(
    database_url: str,
    *,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_recycle_seconds: int = 1800,
    pool_timeout_seconds: int = 30,
    connect_timeout_seconds: int = 10,
    read_timeout_seconds: int = 30,
    write_timeout_seconds: int = 30,
) -> Engine:
    """Create an engine with resilient, bounded pooling for MySQL and test support.

    MySQL engines receive explicit PyMySQL connect/read/write timeouts so an
    unreachable host (for example a stale Railway private ``*.railway.internal``
    endpoint, or a TLS-required proxy that accepts TCP but stalls the handshake)
    fails fast instead of blocking the FastAPI lifespan startup forever. SQLite
    keeps its existing test-friendly configuration.
    """
    database_url = normalize_database_url(database_url)
    url = make_url(database_url)
    if url.get_backend_name() == "sqlite":
        # StaticPool keeps an in-memory database shared across test sessions.
        options: dict[str, object] = {"connect_args": {"check_same_thread": False}}
        if url.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
        return create_engine(database_url, future=True, **options)

    return create_engine(
        database_url,
        future=True,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=pool_recycle_seconds,
        pool_timeout=pool_timeout_seconds,
        connect_args={
            "connect_timeout": connect_timeout_seconds,
            "read_timeout": read_timeout_seconds,
            "write_timeout": write_timeout_seconds,
        },
    )


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine_from_url(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle_seconds=settings.db_pool_recycle_seconds,
        pool_timeout_seconds=settings.db_pool_timeout_seconds,
        connect_timeout_seconds=settings.db_connect_timeout_seconds,
        read_timeout_seconds=settings.db_read_timeout_seconds,
        write_timeout_seconds=settings.db_write_timeout_seconds,
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Request dependency: commit successful work and roll back failures.

    The shared connection is forced before yielding so database-backed
    endpoints return a clear 503 instead of hanging while MySQL is
    unavailable. The engine's PyMySQL connect timeout and the SQLAlchemy pool
    timeout bound how long this can wait.
    """
    session = get_session_factory()()
    try:
        try:
            session.connection()
        except (OperationalError, TimeoutError) as exc:
            session.rollback()
            raise APIError(
                503,
                "database_unavailable",
                "The database is temporarily unavailable. Please try again shortly.",
            ) from exc
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def session_scope(session_factory: sessionmaker[Session] | None = None) -> Iterator[Session]:
    """Transactional context manager for scripts, workers, and services."""
    session = (session_factory or get_session_factory())()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(
    engine: Engine | None = None,
    *,
    max_attempts: int | None = None,
    retry_delay_seconds: float | None = None,
    max_delay_seconds: float | None = None,
) -> None:
    """Create all application tables. Use Alembic migrations for future changes.

    Initialization is bounded and resilient so the FastAPI lifespan can never
    wait forever on an unreachable database:

    * every connect carries a PyMySQL connect/read/write timeout,
    * transient connection failures retry a small number of times,
    * the delay between retries grows exponentially (base, base*2, base*4, ...)
      and is capped by ``max_delay_seconds``,
    * every failed attempt is logged with its attempt number and next delay,
    * the final failure is raised for the caller to decide how to proceed.

    Concurrent callers (a timed-out startup attempt plus the background retry
    loop) are serialized by ``_init_lock`` so ``create_all`` never runs twice at
    the same time.
    """
    from backend.app.models import Base  # Imports every mapped model before creation.

    if max_attempts is None or retry_delay_seconds is None or max_delay_seconds is None:
        settings = get_settings()
        if max_attempts is None:
            max_attempts = settings.db_init_retry_attempts
        if retry_delay_seconds is None:
            retry_delay_seconds = settings.db_init_retry_delay_seconds
        if max_delay_seconds is None:
            max_delay_seconds = settings.db_init_retry_max_delay_seconds

    total_attempts = max(1, int(max_attempts))
    target = engine or get_engine()
    with _init_lock:
        last_error: Exception | None = None
        for attempt in range(1, total_attempts + 1):
            try:
                Base.metadata.create_all(bind=target)
                return
            except OperationalError as exc:
                last_error = exc
                if attempt == total_attempts:
                    break
                delay = min(
                    max(0.0, float(retry_delay_seconds) * (2 ** (attempt - 1))),
                    float(max_delay_seconds),
                )
                logger.warning(
                    "Database initialization attempt %d/%d failed (%s); retrying in %.1fs.",
                    attempt,
                    total_attempts,
                    exc,
                    delay,
                )
                time.sleep(delay)

    logger.error(
        "Database initialization failed after %d attempts; final error: %s",
        total_attempts,
        last_error,
    )
    raise last_error  # type: ignore[misc]  # Non-None whenever the loop breaks.


@lru_cache
def get_health_check_engine() -> Engine:
    """Small, strictly bounded engine used only by the /api/health probe.

    Using a dedicated engine keeps health checks fast (a few seconds at most)
    even while the main pooled engine is waiting on an unreachable MySQL.
    """
    settings = get_settings()
    return create_engine_from_url(
        settings.database_url,
        pool_size=1,
        max_overflow=0,
        pool_recycle_seconds=120,
        pool_timeout_seconds=2,
        connect_timeout_seconds=3,
        read_timeout_seconds=3,
        write_timeout_seconds=3,
    )


def check_db_connected(engine: Engine | None = None) -> bool:
    """Liveness probe used by /api/health.

    Answers True only when a minimal ``SELECT 1`` completes against the
    configured database. It never raises and never blocks longer than the
    health-check engine's bounded timeouts, so the health endpoint itself is
    always available regardless of MySQL state.
    """
    try:
        with (engine or get_health_check_engine()).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False
