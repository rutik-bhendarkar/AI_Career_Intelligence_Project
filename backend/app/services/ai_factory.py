"""Lazy construction of the recovered AI services."""

from __future__ import annotations

from functools import lru_cache

from ai.career_recommendation import CareerRecommendationService
from ai.career_recommendation.artifacts import CareerArtifacts
from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from ai.common.gemini import GeminiClient
from ai.course_recommendation import CourseRecommendationService
from ai.interview import InterviewService
from ai.mentor import MentorService
from ai.resume import ResumeAnalysisService, ResumeParser
from ai.roadmap import CareerPathService, RoadmapService
from ai.salary_prediction import SalaryPredictionService
from ai.skill_gap import SkillGapService


@lru_cache
def ai_services() -> dict[str, object]:
    settings = AISettings.from_environment()
    repository = CareerDataRepository(settings)
    artifacts = CareerArtifacts(settings)
    skill_gap = SkillGapService(repository)
    return {
        "career": CareerRecommendationService(artifacts, repository),
        "skills": skill_gap,
        "salary": SalaryPredictionService(settings),
        "courses": CourseRecommendationService(repository, artifacts),
        "roadmap": RoadmapService(repository),
        "path": CareerPathService(repository),
        "resume_parser": ResumeParser(repository),
        "resume_analysis": ResumeAnalysisService(repository, artifacts),
        "interview": InterviewService(repository, skill_gap, GeminiClient(settings)),
        "mentor": MentorService(GeminiClient(settings)),
    }
