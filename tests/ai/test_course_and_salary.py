from __future__ import annotations

import pytest


def test_course_query_and_invalid_input(repository, settings):
    from ai.career_recommendation.artifacts import CareerArtifacts
    from ai.common.errors import InvalidInputError
    from ai.course_recommendation import CourseRecommendationService
    service = CourseRecommendationService(repository, CareerArtifacts(settings))
    assert service.build_course_query("Data Scientist", ["Python"], ["TensorFlow"]) == "data scientist python tensorflow"
    with pytest.raises(InvalidInputError):
        service.recommend_courses()


def test_salary_band_and_missing_artifact(settings, tmp_path):
    from dataclasses import replace
    from ai.common.errors import ArtifactLoadError
    from ai.salary_prediction import SalaryPredictionService
    service = SalaryPredictionService(settings)
    assert service.get_salary_band(29999) == "Low"
    assert service.get_salary_band(120000) == "Very High"
    with pytest.raises(ArtifactLoadError):
        SalaryPredictionService(replace(settings, model_dir=tmp_path)).load_model()
