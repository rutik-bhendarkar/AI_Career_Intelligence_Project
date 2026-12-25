"""Path configuration without Colab, Drive, or hard-coded local paths."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .errors import ConfigurationError

# Load a local .env for development, matching the convention in
# backend/app/core/config.py: values from the actual environment always win
# (load_dotenv never overrides them), and a missing .env file is a no-op.
# The ai package is at the repository root, so load the repository-root .env;
# the backend also loads backend/.env (which takes precedence) via
# backend/app/core/config.py.
_load_dotenv_paths = (
    Path(__file__).resolve().parents[2] / ".env",  # repository root
)
for _dotenv_file in _load_dotenv_paths:
    load_dotenv(_dotenv_file)


def _load_local_environment() -> None:
    for dotenv_file in _load_dotenv_paths:
        load_dotenv(dotenv_file)

def _project_root() -> Path:
    configured = os.getenv("AI_CAREER_PROJECT_ROOT")
    if configured and configured.strip():
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def _resource_dir(name: str, root: Path, default_name: str) -> Path:
    configured = os.getenv(name)
    path = Path(configured).expanduser() if configured and configured.strip() else root / default_name
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def _positive_seconds(name: str, default: float) -> float:
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number of seconds") from exc
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero")
    return value


@dataclass(frozen=True, slots=True)
class AISettings:
    """Immutable resource locations for one application instance."""

    project_root: Path
    model_dir: Path
    dataset_dir: Path
    reports_dir: Path
    gemini_api_key: str | None = None
    gemini_model_name: str = "gemini-3.6-flash"
    gemini_timeout_seconds: float = 100.0

    @classmethod
    def from_environment(cls) -> "AISettings":
        _load_local_environment()
        root = _project_root()
        return cls(
            project_root=root,
            model_dir=_resource_dir("AI_CAREER_MODEL_DIR", root, "models"),
            dataset_dir=_resource_dir("AI_CAREER_DATASET_DIR", root, "datasets"),
            reports_dir=_resource_dir("AI_CAREER_REPORTS_DIR", root, "reports"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            gemini_model_name=os.getenv("GEMINI_MODEL_NAME", "gemini-3.6-flash"),
            gemini_timeout_seconds=_positive_seconds("GEMINI_TIMEOUT_SECONDS", 100.0),
        )

    def require_file(self, directory: Path, filename: str) -> Path:
        path = directory / filename
        if not path.is_file():
            raise ConfigurationError(f"Required resource does not exist: {path}")
        return path

