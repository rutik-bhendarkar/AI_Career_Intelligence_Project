"""Trusted-artifact loading for the recovered career DNN pipeline."""

from __future__ import annotations

from typing import Any

from ai.common.config import AISettings
from ai.common.errors import ArtifactLoadError, DependencyUnavailableError


class CareerArtifacts:
    """Lazy, instance-scoped artifact registry; no process-wide mutable state."""

    def __init__(self, settings: AISettings) -> None:
        self.settings = settings
        self._classifier: Any | None = None
        self._encoder: Any | None = None
        self._scaler: Any | None = None
        self._sbert: Any | None = None
        self._sbert_identifier: str | None = None

    @property
    def sbert_identifier(self) -> str:
        if self._sbert_identifier is None:
            path = self.settings.require_file(self.settings.model_dir, "sbert_model.txt")
            value = path.read_text(encoding="utf-8").strip()
            if not value:
                raise ArtifactLoadError(f"Sentence-BERT model identifier is empty: {path}")
            self._sbert_identifier = value
        return self._sbert_identifier

    def load_classifier(self) -> Any:
        if self._classifier is None:
            try:
                from tensorflow import keras
            except ImportError as exc:
                raise DependencyUnavailableError("tensorflow is required to load career_model.keras.") from exc
            path = self.settings.require_file(self.settings.model_dir, "career_model.keras")
            try:
                self._classifier = keras.models.load_model(path)
            except Exception as exc:
                raise ArtifactLoadError(f"Could not load Keras career model: {path}") from exc
        return self._classifier

    def load_encoder(self) -> Any:
        if self._encoder is None:
            self._encoder = self._load_joblib("label_encoder.pkl")
        return self._encoder

    def load_scaler(self) -> Any:
        if self._scaler is None:
            self._scaler = self._load_joblib("scaler.pkl")
        return self._scaler

    def load_tfidf_vectorizer(self) -> Any:
        """Expose the preserved vectorizer; it is not part of the DNN inference vector."""
        return self._load_joblib("tfidf_vectorizer.pkl")

    def _load_joblib(self, filename: str) -> Any:
        try:
            import joblib
        except ImportError as exc:
            raise DependencyUnavailableError("joblib is required to load trusted preprocessing artifacts.") from exc
        path = self.settings.require_file(self.settings.model_dir, filename)
        try:
            return joblib.load(path)
        except Exception as exc:
            raise ArtifactLoadError(f"Could not load trusted artifact: {path}") from exc

    def load_sentence_transformer(self) -> Any:
        if self._sbert is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise DependencyUnavailableError("sentence-transformers is required for SBERT inference.") from exc
            try:
                self._sbert = SentenceTransformer(self.sbert_identifier)
            except Exception as exc:
                raise ArtifactLoadError(f"Could not load Sentence-BERT model '{self.sbert_identifier}'.") from exc
        return self._sbert

