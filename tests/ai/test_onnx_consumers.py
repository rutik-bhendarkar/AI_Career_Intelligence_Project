"""Opt-in real ONNX coverage for all shared encoder consumers."""
import os
import pytest


@pytest.mark.skipif(not os.getenv('CAREER_ONNX_DIR'), reason='requires exported ONNX models')
def test_course_and_resume_share_offline_encoder():
    from ai.career_recommendation.artifacts import CareerArtifacts
    from ai.common.config import AISettings
    from ai.common.data import CareerDataRepository
    from ai.course_recommendation.service import CourseRecommendationService
    from ai.resume.analysis import ResumeAnalysisService

    settings = AISettings.from_environment()
    artifacts = CareerArtifacts(settings)
    repository = CareerDataRepository(settings)
    courses = CourseRecommendationService(repository, artifacts)
    result = courses.recommend_courses(target_role='data scientist', user_skill_input='python sql', top_n=3)
    assert len(result) == 3
    try:
        import psutil
        print('RSS after course recommendation MiB:', round(psutil.Process().memory_info().rss / 1048576, 1), flush=True)
    except ImportError:
        pass
    resume = ResumeAnalysisService(repository, artifacts)
    similarity = resume.semantic_similarity('Python data science', 'Python statistics')
    assert 0 <= similarity <= 100
