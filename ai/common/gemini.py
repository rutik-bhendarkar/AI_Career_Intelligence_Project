"""Gemini adapter preserving recovered prompts while keeping secrets out of code."""

from __future__ import annotations

import json
from typing import Any

from .config import AISettings
from .errors import ConfigurationError, DependencyUnavailableError


class GeminiClient:
    """Lazy, stateless wrapper around the notebook's Gemini content calls."""

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings
        self._client: Any | None = None

    def _get_client(self) -> tuple[Any, Any]:
        if not self._settings.gemini_api_key:
            raise ConfigurationError("GEMINI_API_KEY must be set for Gemini-backed functionality.")
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise DependencyUnavailableError("google-genai is required for Gemini-backed functionality.") from exc
        if self._client is None:
            # Bound the external call: without an explicit timeout the request
            # can hang indefinitely while the frontend has already aborted.
            timeout_ms = max(1, int(self._settings.gemini_timeout_seconds * 1000))
            self._client = genai.Client(
                api_key=self._settings.gemini_api_key,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
        return self._client, types

    def text(self, prompt: str, system_instruction: str = "", temperature: float = 0.4, max_output_tokens: int = 1200) -> str:
        client, types = self._get_client()
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            system_instruction=system_instruction or None,
        )
        try:
            response = client.models.generate_content(model=self._settings.gemini_model_name, contents=prompt, config=config)
            text = (response.text or "").strip()
        except Exception as exc:
            status = getattr(exc, 'code', None) or getattr(exc, 'status_code', None)
            if status in (401, 403):
                message = 'The AI provider rejected its credentials. Contact the administrator.'
            elif status == 404:
                message = 'The configured AI model is unavailable. Contact the administrator.'
            elif status == 429:
                message = 'The AI provider is rate limited or out of quota. Try again later.'
            else:
                message = 'The AI provider could not complete the request. Please try again later.'
            raise DependencyUnavailableError(message) from None
        if not text:
            raise DependencyUnavailableError('The AI provider returned an empty response. Please try again.')
        return text

    def json(self, prompt: str, system_instruction: str = "", temperature: float = 0.2, max_output_tokens: int = 1800) -> dict[str, Any]:
        client, types = self._get_client()
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            system_instruction=system_instruction or None,
            response_mime_type="application/json",
        )
        response = client.models.generate_content(model=self._settings.gemini_model_name, contents=prompt, config=config)
        raw = (response.text or "").strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"error": "Gemini did not return valid JSON.", "raw_response": raw}
