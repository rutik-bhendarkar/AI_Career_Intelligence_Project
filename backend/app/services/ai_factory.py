"""Lazy construction of the recovered AI services."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import threading
from functools import lru_cache

from ai.career_recommendation import CareerRecommendationService
from ai.career_recommendation.artifacts import CareerArtifacts
from ai.career_recommendation.hybrid import HybridCareerMatcher
from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from ai.common.gemini import GeminiClient
from ai.course_recommendation import CourseRecommendationService
from ai.interview import InterviewService
from ai.mentor import MentorService
from ai.resume import ResumeAnalysisService, ResumeParser
from ai.roadmap import CareerPathService, RoadmapService
from ai.skill_gap import SkillGapService

logger = logging.getLogger(__name__)


def check_ai_readiness() -> bool:
    """Return whether the preserved career pipeline artifacts are present.

    This is deliberately filesystem-only: health probes must not import
    TensorFlow, load Sentence-BERT, or trigger a model download.
    """
    settings = AISettings.from_environment()
    required = ("career_model.keras", "label_encoder.pkl", "scaler.pkl", "sbert_model.txt")
    if not all((settings.model_dir / filename).is_file() for filename in required):
        return False
    onnx_dir = os.getenv('CAREER_ONNX_DIR')
    if onnx_dir:
        return all((Path(onnx_dir) / name).is_file() for name in ('career.onnx', 'sbert.onnx')) and (Path(os.getenv('SBERT_MODEL_PATH', '')) / 'tokenizer.json').is_file()
    return True


@lru_cache
def ai_services() -> dict[str, object]:
    settings = AISettings.from_environment()
    repository = CareerDataRepository(settings)
    artifacts = CareerArtifacts(settings)
    skill_gap = SkillGapService(repository)
    return {
        "career": CareerRecommendationService(artifacts, repository),
        "career_match": HybridCareerMatcher(repository, artifacts),
        "skills": skill_gap,
        "courses": CourseRecommendationService(repository, artifacts),
        "roadmap": RoadmapService(repository),
        "path": CareerPathService(repository),
        "resume_parser": ResumeParser(repository),
        "resume_analysis": ResumeAnalysisService(repository, artifacts),
        "interview": InterviewService(repository, skill_gap, GeminiClient(settings)),
        "mentor": MentorService(GeminiClient(settings)),
    }


_warmup_lock = threading.Lock()
_warmed = False
_model_lock = threading.Lock()
_model_state = 'uninitialized'


def career_model_status() -> str:
    with _model_lock:
        return _model_state


def start_career_warmup() -> None:
    global _model_state
    with _model_lock:
        if _model_state != 'uninitialized':
            return
        _model_state = 'loading'
    # Construct the cached service before starting the thread; the cached
    # artifact registry is shared with requests in this single-worker process.
    try:
        career = ai_services()['career']
    except Exception:
        logger.exception('Career model service initialization failed')
        with _model_lock:
            _model_state = 'failed'
        return

    def load() -> None:
        global _model_state
        try:
            warmup_ai_services()
            artifacts = career._artifacts
            artifacts.load_sentence_transformer()
            artifacts.load_classifier()
            artifacts.load_scaler()
            artifacts.load_encoder()
            state = 'ready'
        except Exception:
            logger.exception('Career model warmup failed')
            state = 'failed'
        with _model_lock:
            _model_state = state
        logger.info('career_model state=%s', state)

    threading.Thread(target=load, name='career-model-warmup', daemon=True).start()


def warmup_ai_services() -> None:
    """Preload cheap deterministic data at startup so first requests stay fast.

    Only CSV-derived maps and tiny joblib artifacts are warmed. Heavy models
    (SBERT/TensorFlow) stay lazy so Railway's limited memory is not consumed
    unless the endpoint that needs them is actually called. Behavior of the
    recovered Colab implementation is unchanged; this only front-loads cache
    fills that would otherwise happen inside the first request and trip the
    frontend timeout.
    """
    global _warmed
    if _warmed:
        return
    with _warmup_lock:
        if _warmed:
            return
        try:
            services = ai_services()
            repository = getattr(services.get("skills"), "_repository", None)
            if repository is not None:
                for pattern in (r"[|,;/]", r"\|"):
                    repository.alias_map(pattern)
                    repository.role_skill_map(pattern)
            artifacts = getattr(services.get("career"), "_artifacts", None)
            if artifacts is not None:
                artifacts.load_encoder()
                artifacts.load_scaler()
        except Exception as exc:  # Startup must never fail because AI data is absent.
            logger.warning("AI warmup skipped: %s", exc)
        finally:
            _warmed = True
