"""SQLAlchemy engine, sessions, and schema initialization helpers."""

from __future__ import annotations

import logging
import time
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import get_settings

logger = logging.getLogger(__name__)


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
    """Request dependency: commit successful work and roll back failures."""
    session = get_session_factory()()
    try:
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
) -> None:
    """Create all application tables. Use Alembic migrations for future changes.

    Initialization is bounded so the FastAPI lifespan can never wait forever on
    an unreachable database: every connect carries a PyMySQL timeout, transient
    connection failures retry a small number of times with a short delay, and
    the final failure is raised for the caller to handle (the lifespan bounds it
    with an overall deadline as well).
    """
    from backend.app.models import Base  # Imports every mapped model before creation.

    if max_attempts is None or retry_delay_seconds is None:
        settings = get_settings()
        if max_attempts is None:
            max_attempts = settings.db_init_retry_attempts
        if retry_delay_seconds is None:
            retry_delay_seconds = settings.db_init_retry_delay_seconds

    total_attempts = max(1, int(max_attempts))
    target = engine or get_engine()
    last_error: Exception | None = None
    for attempt in range(1, total_attempts + 1):
        try:
            Base.metadata.create_all(bind=target)
            return
        except OperationalError as exc:
            last_error = exc
            if attempt == total_attempts:
                break
            logger.warning(
                "Database initialization attempt %d/%d failed; retrying in %.0fs: %s",
                attempt,
                total_attempts,
                retry_delay_seconds,
                exc,
            )
            time.sleep(retry_delay_seconds)

    if last_error is not None:
        logger.error(
            "Database initialization failed after %d attempts; giving up.",
            total_attempts,
        )
        raise last_error
