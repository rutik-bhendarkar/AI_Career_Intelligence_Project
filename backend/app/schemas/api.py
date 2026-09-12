"""Request contracts for the HTTP API."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class CareerPredictRequest(APIModel):
    text: str = Field(min_length=1, max_length=20000)
    experience_years: float = Field(ge=0, le=80)
    salary_lpa: float = Field(ge=0, le=10000)
    top_n: int = Field(default=3, ge=1, le=10)


class SkillAnalyzeRequest(APIModel):
    target_role: str = Field(min_length=1, max_length=150)
    skills: str | list[str] = Field(min_length=1)


class SalaryPredictRequest(APIModel):
    work_year: int = Field(ge=2000, le=2100)
    experience_level: str = Field(min_length=1, max_length=10)
    employment_type: str = Field(min_length=1, max_length=10)
    job_title: str = Field(min_length=1, max_length=150)
    employee_residence: str = Field(min_length=1, max_length=10)
    remote_ratio: float = Field(ge=0, le=100)
    company_location: str = Field(min_length=1, max_length=10)
    company_size: str = Field(min_length=1, max_length=10)


class CourseRecommendRequest(APIModel):
    target_role: str | None = Field(default=None, max_length=150)
    skills: str | list[str] | None = None
    missing_skills: str | list[str] | None = None
    desired_difficulty: str | None = Field(default=None, max_length=50)
    top_n: int = Field(default=5, ge=1, le=20)


class RoadmapGenerateRequest(APIModel):
    target_role: str = Field(min_length=1, max_length=150)
    skills: str | list[str] = Field(min_length=1)
    title: str | None = Field(default=None, max_length=255)


class RoadmapProgressRequest(APIModel):
    roadmap_id: int = Field(gt=0)
    milestone_order: int = Field(gt=0)
    status: str = Field(min_length=1, max_length=30)
    completion_percent: float = Field(ge=0, le=100)
    notes: str | None = Field(default=None, max_length=5000)


class CareerPathRequest(APIModel):
    start_role: str = Field(min_length=1, max_length=150)
    target_role: str = Field(min_length=1, max_length=150)


class ResumeAnalyzeRequest(APIModel):
    resume_id: int = Field(gt=0)
    target_role: str = Field(min_length=1, max_length=150)
    job_description: str | None = Field(default=None, max_length=30000)


class JDMatchRequest(APIModel):
    resume_id: int = Field(gt=0)
    job_description: str = Field(min_length=20, max_length=30000)
    target_role: str | None = Field(default=None, max_length=150)


class InterviewQuestionsRequest(APIModel):
    target_role: str = Field(min_length=1, max_length=150)
    skills: str | list[str] | None = None


class InterviewEvaluateRequest(APIModel):
    session_id: int = Field(gt=0)
    question_id: int = Field(gt=0)
    answer_text: str = Field(min_length=1, max_length=20000)


class GoalCreateRequest(APIModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    goal_type: str = Field(default="career", max_length=50)
    target_date: date | None = None
    target_value: float | None = None


class GoalUpdateRequest(APIModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    status: str | None = Field(default=None, max_length=30)
    target_date: date | None = None
    target_value: float | None = None
    current_value: float | None = None


class GoalProgressRequest(APIModel):
    value: float | None = None
    progress_percent: float | None = Field(default=None, ge=0, le=100)
    note: str | None = Field(default=None, max_length=5000)


class MentorChatRequest(APIModel):
    message: str = Field(min_length=1, max_length=10000)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=36)
    target_role: str | None = Field(default=None, max_length=150)


class SnapshotRequest(APIModel):
    note: str | None = Field(default=None, max_length=1000)


JSONResponse = dict[str, Any]
