"""Trusted-artifact loading for the recovered career DNN pipeline."""

from __future__ import annotations

import threading
import logging
import time
from typing import Any

from ai.common.config import AISettings
from ai.common.errors import ArtifactLoadError, DependencyUnavailableError

logger = logging.getLogger(__name__)


class CareerArtifacts:
    """Lazy, thread-safe artifact registry; large models load at most once."""

    def __init__(self, settings: AISettings) -> None:
        self.settings = settings
        # Reentrant: load_encoder/load_scaler hold the lock while calling
        # _load_joblib, which also locks to update the cache. A plain Lock
        # self-deadlocks on that nesting.
        self._lock = threading.RLock()
        self._classifier: Any | None = None
        self._encoder: Any | None = None
        self._scaler: Any | None = None
        self._sbert: Any | None = None
        self._sbert_identifier: str | None = None
        self._joblib_cache: dict[str, Any] = {}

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
        # Double-checked locking: many concurrent first requests must share one
        # TensorFlow load instead of each paying the multi-second cold start.
        if self._classifier is None:
            with self._lock:
                if self._classifier is None:
                    try:
                        started = time.perf_counter()
                        from tensorflow import keras
                        logger.info("career_stage stage=tensorflow_import duration_ms=%.1f", (time.perf_counter() - started) * 1000)
                    except ImportError as exc:
                        raise DependencyUnavailableError("tensorflow is required to load career_model.keras.") from exc
                    path = self.settings.require_file(self.settings.model_dir, "career_model.keras")
                    try:
                        started = time.perf_counter()
                        self._classifier = keras.models.load_model(path, compile=False)
                        logger.info("career_stage stage=keras_load duration_ms=%.1f", (time.perf_counter() - started) * 1000)
                    except Exception as exc:
                        raise ArtifactLoadError(f"Could not load Keras career model: {path}") from exc
        return self._classifier

    def load_encoder(self) -> Any:
        if self._encoder is None:
            with self._lock:
                if self._encoder is None:
                    self._encoder = self._load_joblib("label_encoder.pkl")
        return self._encoder

    def load_scaler(self) -> Any:
        if self._scaler is None:
            with self._lock:
                if self._scaler is None:
                    self._scaler = self._load_joblib("scaler.pkl")
        return self._scaler

    def load_tfidf_vectorizer(self) -> Any:
        """Expose the preserved vectorizer; it is not part of the DNN inference vector."""
        return self._load_joblib("tfidf_vectorizer.pkl")

    def _load_joblib(self, filename: str) -> Any:
        # Small trusted artifacts load once per process instead of per request.
        if filename in self._joblib_cache:
            return self._joblib_cache[filename]
        try:
            import joblib
        except ImportError as exc:
            raise DependencyUnavailableError("joblib is required to load trusted preprocessing artifacts.") from exc
        path = self.settings.require_file(self.settings.model_dir, filename)
        try:
            value = joblib.load(path)
        except Exception as exc:
            raise ArtifactLoadError(f"Could not load trusted artifact: {path}") from exc
        with self._lock:
            self._joblib_cache[filename] = value
        return value

    def load_sentence_transformer(self) -> Any:
        # SBERT downloads/loads once; concurrent first requests share the load.
        if self._sbert is None:
            with self._lock:
                if self._sbert is None:
                    try:
                        started = time.perf_counter()
                        from sentence_transformers import SentenceTransformer
                        logger.info("career_stage stage=sentence_transformers_import duration_ms=%.1f", (time.perf_counter() - started) * 1000)
                    except ImportError as exc:
                        raise DependencyUnavailableError("sentence-transformers is required for SBERT inference.") from exc
                    try:
                        started = time.perf_counter()
                        self._sbert = SentenceTransformer(self.sbert_identifier, device="cpu")
                        logger.info("career_stage stage=sentence_transformer_init duration_ms=%.1f", (time.perf_counter() - started) * 1000)
                    except Exception as exc:
                        raise ArtifactLoadError(f"Could not load Sentence-BERT model '{self.sbert_identifier}'.") from exc
        return self._sbert

