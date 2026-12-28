"""Gemini configuration loading: environment/.env, missing-key error, no network.

These tests never call the real Gemini API: a missing key raises before the
Google SDK is imported, and the client call is covered with a mock.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from ai.common.config import AISettings
from ai.common.errors import ConfigurationError
from ai.common.gemini import GeminiClient


def test_from_environment_reads_gemini_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key-12345")
    settings = AISettings.from_environment()
    assert settings.gemini_api_key == "test-gemini-key-12345"
    assert settings.gemini_model_name == "gemini-3.6-flash"
    assert settings.gemini_timeout_seconds == 100.0


def test_from_environment_without_gemini_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert AISettings.from_environment().gemini_api_key is None


def test_mentor_context_includes_target_role() -> None:
    from ai.mentor.service import MentorService
    assert 'Data Scientist' in MentorService.build_career_context(target_role='Data Scientist')


def test_from_environment_loads_gemini_api_key_from_dot_env_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import ai.common.config as config_module

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=file-only-gemini-key\n", encoding="utf-8")
    monkeypatch.setattr(config_module, "_load_dotenv_paths", (env_file,))
    config_module._load_local_environment()

    assert config_module.AISettings.from_environment().gemini_api_key == "file-only-gemini-key"

def _settings_with_key() -> AISettings:
    return AISettings(
        project_root=Path(".").resolve(),
        model_dir=Path("models"),
        dataset_dir=Path("datasets"),
        reports_dir=Path("reports"),
        gemini_api_key="test-gemini-key-12345",
        gemini_model_name="gemini-3.6-flash",
        gemini_timeout_seconds=100.0,
    )


def test_gemini_client_raises_clear_error_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = AISettings.from_environment()
    assert settings.gemini_api_key is None

    client = GeminiClient(settings)
    # The configuration error must surface before the Gemini SDK or network.
    assert "google.genai" not in sys.modules
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY must be set"):
        client.text("Say hello.")
    assert "google.genai" not in sys.modules


def test_gemini_client_text_uses_mocked_client_no_network(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import google.genai

    captured: dict[str, object] = {}

    class FakeModelResult:
        text = "mocked mentor reply"

    class FakeModels:
        def generate_content(self, model, contents, config=None):
            captured["model"] = model
            captured["contents"] = contents
            return FakeModelResult()

    class FakeClient:
        def __init__(self, api_key, http_options=None):
            captured["api_key"] = api_key
            captured["http_options"] = http_options
            self.models = FakeModels()

    monkeypatch.setattr(google.genai, "Client", FakeClient)

    client = GeminiClient(_settings_with_key())
    reply = client.text(
        "How do I transition to data science?",
        system_instruction="You are a career coach.",
        temperature=0.5,
        max_output_tokens=1200,
    )
    assert reply == "mocked mentor reply"
    assert captured["api_key"] == "test-gemini-key-12345"
    assert captured["model"] == "gemini-3.6-flash"
    assert isinstance(captured["contents"], str)
    assert "transition to data science" in captured["contents"]
    # The fake client handled the call: no real Gemini request was made.
    assert captured["http_options"] is not None


def test_mentor_chat_returns_503_without_gemini_key(monkeypatch: pytest.MonkeyPatch) -> None:
    os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
    os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-with-more-than-thirty-two-characters"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    from backend.app.main import create_app
    from backend.app.services.ai_factory import ai_services
    from fastapi.testclient import TestClient

    ai_services.cache_clear()

    with TestClient(create_app()) as client:
        client.post(
            "/api/auth/register",
            json={
                "email": "mentor@example.com",
                "password": "secure-password",
                "full_name": "Mentor User",
            },
        )
        token = client.post(
            "/api/auth/login",
            json={"email": "mentor@example.com", "password": "secure-password"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        response = client.post(
            "/api/mentor/chat",
            headers=headers,
            json={"message": "How do I grow in data science?", "target_role": "Data Scientist"},
        )
        assert response.status_code == 503, response.text
        body = response.json()
        assert body["error"]["code"] == "ai_capability_unavailable"
        assert "GEMINI_API_KEY" in body["error"]["message"]
        # No fabricated Gemini response is returned.
        assert "reply" not in body


@pytest.fixture(autouse=True)
def _isolate_ai_services_cache() -> None:
    from backend.app.services.ai_factory import ai_services

    ai_services.cache_clear()
    yield
    ai_services.cache_clear()
