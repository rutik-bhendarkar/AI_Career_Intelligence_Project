"""FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from backend.app.api.router import router
from backend.app.core.config import Settings, get_settings
from backend.app.core.database import init_db
from backend.app.core.errors import APIError, api_error_handler, unhandled_error_handler, validation_error_handler
from backend.app.services.ai_factory import warmup_ai_services

logger = logging.getLogger(__name__)


# The browser sends exactly these headers: JSON calls use Authorization +
# Content-Type, and the XHR resume upload sends multipart/form-data with the
# bearer Authorization header. The preflight must explicitly allow them.
ALLOWED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
ALLOWED_HEADERS = ("Accept", "Authorization", "Content-Type", "X-Requested-With")


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


async def _init_db_with_deadline(settings: Settings) -> bool:
    """Run schema initialization for one bounded attempt.

    ``init_db`` already retries with exponential backoff internally; this only
    caps the total wait so an unreachable MySQL can never keep the process in
    "Waiting for application startup" forever. Returns True when the schema is
    ready and False when the database is unavailable (without raising).
    """
    try:
        await asyncio.wait_for(
            run_in_threadpool(init_db),
            timeout=settings.db_startup_timeout_seconds,
        )
    except asyncio.TimeoutError:
        logger.error(
            "Database initialization exceeded the %ds startup deadline; continuing "
            "startup. Background retries will keep trying until MySQL is reachable.",
            settings.db_startup_timeout_seconds,
        )
        return False
    except OperationalError as exc:
        logger.error(
            "Database initialization failed (%s). Continuing startup so the "
            "application and /api/health stay available; database endpoints will "
            "return 503 until the schema is initialized.",
            exc,
        )
        return False
    return True


async def _retry_db_until_ready(settings: Settings) -> None:
    """Initialize the schema in the background with capped exponential backoff.

    Runs until init_db succeeds or the event loop shuts down (CancelledError).
    Every failure is logged with the attempt number and the next delay, so a
    database outage is never silently ignored.
    """
    cycle = 0
    max_delay = float(settings.db_init_retry_max_delay_seconds)
    while True:
        cycle += 1
        delay = min(float(settings.db_init_retry_delay_seconds) * (2 ** (cycle - 1)), max_delay)
        if await _init_db_with_deadline(settings):
            logger.info("Background database initialization succeeded; schema is ready.")
            return
        logger.warning(
            "Database still unavailable (background retry %d); trying again in %.1fs.",
            cycle,
            delay,
        )
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            logger.info("Background database retry loop stopped during shutdown.")
            raise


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
    # FastAPI/uvicorn must never fail startup just because MySQL is temporarily
    # unavailable. The bounded startup attempt above uses the short PyMySQL
    # connect timeouts and internal exponential-backoff retries configured in
    # backend/app/core/database.py; when it fails, the app still boots so
    # /api/health can respond, and a background loop finishes schema
    # initialization as soon as MySQL is reachable again.
    db_task = None
    if not await _init_db_with_deadline(settings):
        logger.warning(
            "Application startup continues without a ready database; background "
            "retries will initialize the schema once MySQL becomes available."
        )
        db_task = asyncio.create_task(_retry_db_until_ready(settings))
    # Warm cheap AI caches (CSV maps + tiny joblib artifacts) in a worker
    # thread so the event loop is never blocked and first AI requests do not
    # pay the cold-start cost inside the 15s frontend timeout window.
    logger.info("Application startup: warming AI service caches in a worker thread.")
    await run_in_threadpool(warmup_ai_services)
    logger.info("Application startup: complete; accepting requests.")
    try:
        yield
    finally:
        if db_task is not None:
            db_task.cancel()
            try:
                await db_task
            except asyncio.CancelledError:
                logger.info("Background database retry loop stopped.")


def create_app() -> FastAPI:
    settings = get_settings()
    # Auth uses Bearer tokens (not cookies), but keep allow_credentials=True so
    # the Authorization header is exposed consistently; with explicit origins
    # (never "*") this remains safe.
    app = FastAPI(title="AI Career Intelligence API", version="1.0.0", description="User-scoped career intelligence, planning, and coaching API.", lifespan=lifespan)
    @app.middleware("http")
    async def request_observability(request, call_next):
        """Attach a correlation ID and emit one safe timing record per request."""
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            # The exception handler creates the response; retain the correlation
            # ID in logs even when an unexpected failure interrupts the route.
            logger.exception("request_failed request_id=%s method=%s path=%s", request_id, request.method, request.url.path)
            response = await unhandled_error_handler(request, exc)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.1f}"
        logger.info(
            "request_complete request_id=%s method=%s path=%s status=%s duration_ms=%.1f",
            request_id, request.method, request.url.path, response.status_code, elapsed_ms,
        )
        return response
    # CORS wraps the error-producing middleware, including unexpected 500s.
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
