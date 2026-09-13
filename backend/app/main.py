"""FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import make_url

from backend.app.api.router import router
from backend.app.core.config import get_settings
from backend.app.core.database import init_db
from backend.app.core.errors import APIError, api_error_handler, unhandled_error_handler, validation_error_handler
from backend.app.services.ai_factory import warmup_ai_services
from fastapi.exceptions import RequestValidationError

logger = logging.getLogger(__name__)


# The browser sends exactly these headers: JSON calls use Authorization +
# Content-Type, and the XHR resume upload sends multipart/form-data with the
# bearer Authorization header. The preflight must explicitly allow them.
ALLOWED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
ALLOWED_HEADERS = ("Accept", "Authorization", "Content-Type", "X-Requested-With")


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    _configure_logging()
    settings = get_settings()
    url = make_url(settings.database_url)
    logger.info(
        "Application startup: initializing database schema on host=%r database=%r.",
        url.host or "local",
        url.database or "",
    )
    # Keep startup bounded: run the blocking schema initialization off the event
    # loop and enforce an overall deadline so an unreachable MySQL (for example
    # a stale Railway `*.railway.internal` endpoint) can never hang the process
    # in "Waiting for application startup". The connection-level timeouts are
    # configured in backend/app/core/database.py.
    try:
        await asyncio.wait_for(
            run_in_threadpool(init_db),
            timeout=settings.db_startup_timeout_seconds,
        )
    except asyncio.TimeoutError as exc:
        logger.error(
            "Database initialization timed out after %ds; aborting startup. "
            "Check DATABASE_URL/MYSQL_URL and that the MySQL host is reachable.",
            settings.db_startup_timeout_seconds,
        )
        raise RuntimeError(
            f"Database initialization did not complete within "
            f"{settings.db_startup_timeout_seconds}s. Check DATABASE_URL/MYSQL_URL "
            f"and MySQL host reachability."
        ) from exc
    logger.info("Application startup: database schema is ready.")
    # Warm cheap AI caches (CSV maps + tiny joblib artifacts) in a worker
    # thread so the event loop is never blocked and first AI requests do not
    # pay the cold-start cost inside the 15s frontend timeout window.
    logger.info("Application startup: warming AI service caches in a worker thread.")
    await run_in_threadpool(warmup_ai_services)
    logger.info("Application startup: complete; accepting requests.")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    # Auth uses Bearer tokens (not cookies), but keep allow_credentials=True so
    # the Authorization header is exposed consistently; with explicit origins
    # (never "*") this remains safe.
    app = FastAPI(title="AI Career Intelligence API", version="1.0.0", description="User-scoped career intelligence, planning, and coaching API.", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=list(ALLOWED_METHODS),
        allow_headers=list(ALLOWED_HEADERS),
        expose_headers=["Content-Type"],
    )
    app.add_exception_handler(APIError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
    app.include_router(router)
    return app


app = create_app()
