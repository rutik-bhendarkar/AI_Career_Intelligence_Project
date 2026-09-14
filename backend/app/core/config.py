"""Environment-backed application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


# Loading a local .env is convenient for XAMPP development; deployed environments
# continue to take their values from actual environment variables.
_backend_dir = Path(__file__).resolve().parents[2]
load_dotenv(_backend_dir / ".env")
load_dotenv(_backend_dir.parent / ".env")


def _positive_int(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if value < 1:
        raise ValueError(f"{name} must be greater than zero")
    return value


def _bounded_int(name: str, default: int, *, maximum: int) -> int:
    value = _positive_int(name, default)
    if value > maximum:
        raise ValueError(f"{name} must not exceed {maximum}")
    return value


# Origins that must ALWAYS be allowed, regardless of CORS_ORIGINS. Local
# development needs localhost; the production Vercel frontend must never be
# dropped by a stale/partial CORS_ORIGINS value present on the deployed host.
_ALWAYS_ALLOWED_ORIGINS: tuple[str, ...] = (
    "https://ai-career-intelligence-rosy.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)


def _parse_cors_origins(raw_value: str | None) -> tuple[str, ...]:
    """Parse CORS origins robustly; the safe default set is always kept.

    Strips whitespace and trailing slashes so ``"https://app.vercel.app/ "``
    still matches the browser ``Origin: https://app.vercel.app`` exactly.
    Env-provided ``CORS_ORIGINS`` values are ADDITIVE to the always-allowed
    origins (never a replacement), so a stale/partial environment variable
    cannot take the production frontend down. Falls back to just the
    always-allowed set when the variable is unset/blank.
    """
    origins: list[str] = list(_ALWAYS_ALLOWED_ORIGINS)
    if raw_value:
        for part in raw_value.split(","):
            origin = part.strip().rstrip("/")
            if not origin:
                continue
            if origin == "*":
                # Never allow a wildcard: it is incompatible with credentials and
                # would open the authenticated API to any website.
                continue
            if origin not in origins:
                origins.append(origin)
    return tuple(origins)


@dataclass(frozen=True)
class Settings:
    """Configuration required by the persistence layer."""

    database_url: str
    db_pool_size: int
    db_max_overflow: int
    db_pool_recycle_seconds: int
    db_pool_timeout_seconds: int
    db_connect_timeout_seconds: int
    db_read_timeout_seconds: int
    db_write_timeout_seconds: int
    db_init_retry_attempts: int
    db_init_retry_delay_seconds: int
    db_init_retry_max_delay_seconds: int
    db_startup_timeout_seconds: int
    jwt_secret_key: str
    jwt_algorithm: str
    jwt_issuer: str
    jwt_audience: str
    access_token_expire_minutes: int
    cors_origins: tuple[str, ...]
    upload_max_bytes: int
    temp_upload_dir: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        # Railway's MySQL plugin exposes MYSQL_URL (bare `mysql://` scheme);
        # accept it as a fallback so the service works without manually
        # mirroring it into DATABASE_URL. Local `.env` files keep working
        # unchanged because an explicit DATABASE_URL still takes precedence.
        database_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
        if not database_url:
            raise RuntimeError(
                "DATABASE_URL is required. Set it in the environment or backend/.env. "
                "See backend/.env.example."
            )
        database_url = database_url.strip()
        if database_url.startswith("mysql://"):
            # Bare `mysql://` makes SQLAlchemy default to the MySQLdb
            # (mysqlclient) DBAPI, which is not installed here -- we ship
            # PyMySQL. Rewrite to `mysql+pymysql://` (see normalize_database_url
            # in backend/app/core/database.py, kept inline to avoid a circular import).
            database_url = "mysql+pymysql://" + database_url[len("mysql://"):]
        jwt_secret_key = os.getenv("JWT_SECRET_KEY")
        if (
            not jwt_secret_key
            or len(jwt_secret_key) < 32
            or jwt_secret_key.startswith("REPLACE_WITH_")
        ):
            raise RuntimeError("JWT_SECRET_KEY is required, must contain at least 32 characters, and cannot use the example placeholder.")
        jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        if jwt_algorithm != "HS256":
            raise RuntimeError("JWT_ALGORITHM must be HS256.")
        return cls(
            database_url=database_url,
            db_pool_size=_positive_int("DB_POOL_SIZE", 5),
            db_max_overflow=_positive_int("DB_MAX_OVERFLOW", 10),
            db_pool_recycle_seconds=_positive_int("DB_POOL_RECYCLE_SECONDS", 1800),
            db_pool_timeout_seconds=_positive_int("DB_POOL_TIMEOUT_SECONDS", 30),
            db_connect_timeout_seconds=_positive_int("DB_CONNECT_TIMEOUT_SECONDS", 10),
            db_read_timeout_seconds=_positive_int("DB_READ_TIMEOUT_SECONDS", 30),
            db_write_timeout_seconds=_positive_int("DB_WRITE_TIMEOUT_SECONDS", 30),
            db_init_retry_attempts=_positive_int("DB_INIT_RETRY_ATTEMPTS", 3),
            db_init_retry_delay_seconds=_positive_int("DB_INIT_RETRY_DELAY_SECONDS", 2),
            db_init_retry_max_delay_seconds=_positive_int("DB_INIT_RETRY_MAX_DELAY_SECONDS", 60),
            db_startup_timeout_seconds=_positive_int("DB_STARTUP_TIMEOUT_SECONDS", 60),
            jwt_secret_key=jwt_secret_key,
            jwt_algorithm=jwt_algorithm,
            jwt_issuer=os.getenv("JWT_ISSUER", "ai-career-intelligence-api"),
            jwt_audience=os.getenv("JWT_AUDIENCE", "ai-career-intelligence-web"),
            access_token_expire_minutes=_bounded_int("ACCESS_TOKEN_EXPIRE_MINUTES", 60, maximum=24 * 60),
            cors_origins=_parse_cors_origins(os.getenv("CORS_ORIGINS")),
            upload_max_bytes=_positive_int("UPLOAD_MAX_BYTES", 5 * 1024 * 1024),
            temp_upload_dir=os.getenv("TEMP_UPLOAD_DIR") or None,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
