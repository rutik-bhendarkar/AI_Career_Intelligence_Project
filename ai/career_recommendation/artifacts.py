"""Trusted-artifact loading for the recovered career DNN pipeline."""

from __future__ import annotations

import threading
import logging
import time
import os
import importlib
from contextlib import contextmanager
from typing import Any

from ai.common.config import AISettings
from ai.common.errors import ArtifactLoadError, DependencyUnavailableError

logger = logging.getLogger(__name__)


def memory_mb() -> float | None:
    try:
        with open('/proc/self/status', encoding='utf-8') as status:
            return next(int(line.split()[1]) / 1024 for line in status if line.startswith('VmRSS:'))
    except (OSError, StopIteration):
        try:
            import psutil
            return psutil.Process().memory_info().rss / 1048576
        except ImportError:
            return None


@contextmanager
def stage(name: str):
    started = time.perf_counter()
    logger.info('career_stage stage=%s event=start rss_mb=%s', name, memory_mb())
    try:
        yield
    finally:
        logger.info('career_stage stage=%s event=end duration_ms=%.1f rss_mb=%s', name, (time.perf_counter() - started) * 1000, memory_mb())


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
                    if os.getenv('CAREER_ONNX_DIR'):
                        from .onnx_runtime import OnnxClassifier
                        with stage('onnx_classifier_load'):
                            self._classifier = OnnxClassifier(os.environ['CAREER_ONNX_DIR'])
                        return self._classifier
                    try:
                        with stage('tensorflow_import'):
                            from tensorflow import keras
                    except ImportError as exc:
                        raise DependencyUnavailableError("tensorflow is required to load career_model.keras.") from exc
                    path = self.settings.require_file(self.settings.model_dir, "career_model.keras")
                    try:
                        with stage('keras_load'):
                            self._classifier = keras.models.load_model(path, compile=False)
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
                    if os.getenv('CAREER_ONNX_DIR'):
                        from .onnx_runtime import OnnxSentenceTransformer
                        with stage('onnx_encoder_load'):
                            self._sbert = OnnxSentenceTransformer(os.environ['CAREER_ONNX_DIR'], os.environ['SBERT_MODEL_PATH'])
                        return self._sbert
                    try:
                        for module in ('torch', 'transformers', 'sentence_transformers'):
                            with stage(module + '_import'):
                                importlib.import_module(module)
                        from sentence_transformers import SentenceTransformer
                    except ImportError as exc:
                        raise DependencyUnavailableError("sentence-transformers is required for SBERT inference.") from exc
                    try:
                        with stage('huggingface_cache_lookup'):
                            model_path = os.getenv('SBERT_MODEL_PATH')
                            identifier = model_path or self.sbert_identifier
                            logger.info('career_model_source bundled=%s offline=%s', bool(model_path), bool(model_path))
                        with stage('sentence_transformer_init'):
                            self._sbert = SentenceTransformer(identifier, device="cpu", local_files_only=bool(model_path))
                    except Exception as exc:
                        raise ArtifactLoadError(f"Could not load Sentence-BERT model '{self.sbert_identifier}'.") from exc
        return self._sbert

