"""User-scoped career intelligence history and planning models."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PrimaryKey, TimestampMixin

if TYPE_CHECKING:
    from .user import Resume, User


class CareerPrediction(TimestampMixin, Base):
    __tablename__ = "career_predictions"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id: Mapped[int | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), index=True)
    predicted_role: Mapped[str] = mapped_column(String(150), nullable=False)
    confidence_score: Mapped[float | None] = mapped_column(Float)
    model_version: Mapped[str | None] = mapped_column(String(100))
    input_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    prediction_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship(back_populates="career_predictions")
    resume: Mapped["Resume | None"] = relationship(back_populates="career_predictions")
    skill_gaps: Mapped[list["SkillGap"]] = relationship(back_populates="career_prediction")
    salary_predictions: Mapped[list["SalaryPrediction"]] = relationship(back_populates="career_prediction")
    roadmaps: Mapped[list["CareerRoadmap"]] = relationship(back_populates="career_prediction")


class SkillHistory(TimestampMixin, Base):
    __tablename__ = "skill_history"
    __table_args__ = (UniqueConstraint("user_id", "skill_name", "recorded_at", name="uq_skill_history_user_skill_recorded"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    proficiency_level: Mapped[str | None] = mapped_column(String(30))
    proficiency_score: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(50), nullable=False, server_default="assessment")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="skill_history")


class SkillGap(TimestampMixin, Base):
    __tablename__ = "skill_gaps"
    __table_args__ = (UniqueConstraint("career_prediction_id", "skill_name", name="uq_skill_gaps_prediction_skill"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_prediction_id: Mapped[int | None] = mapped_column(ForeignKey("career_predictions.id", ondelete="SET NULL"), index=True)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    required_level: Mapped[str | None] = mapped_column(String(30))
    current_level: Mapped[str | None] = mapped_column(String(30))
    gap_score: Mapped[float | None] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    is_resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="skill_gaps")
    career_prediction: Mapped["CareerPrediction | None"] = relationship(back_populates="skill_gaps")


class SalaryPrediction(TimestampMixin, Base):
    __tablename__ = "salary_predictions"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_prediction_id: Mapped[int | None] = mapped_column(ForeignKey("career_predictions.id", ondelete="SET NULL"), index=True)
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    location: Mapped[str | None] = mapped_column(String(150))
    currency_code: Mapped[str] = mapped_column(String(3), nullable=False, server_default="USD")
    predicted_min: Mapped[float | None] = mapped_column(Numeric(14, 2))
    predicted_median: Mapped[float | None] = mapped_column(Numeric(14, 2))
    predicted_max: Mapped[float | None] = mapped_column(Numeric(14, 2))
    confidence_score: Mapped[float | None] = mapped_column(Float)
    model_version: Mapped[str | None] = mapped_column(String(100))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship(back_populates="salary_predictions")
    career_prediction: Mapped["CareerPrediction | None"] = relationship(back_populates="salary_predictions")


class CourseRecommendation(TimestampMixin, Base):
    __tablename__ = "course_recommendations"
    __table_args__ = (UniqueConstraint("user_id", "course_url", "recommended_at", name="uq_course_recommendations_user_url_time"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_gap_id: Mapped[int | None] = mapped_column(ForeignKey("skill_gaps.id", ondelete="SET NULL"), index=True)
    course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str | None] = mapped_column(String(100))
    # The recovered course dataset does not include canonical provider URLs.
    course_url: Mapped[str | None] = mapped_column(String(500))
    target_skill: Mapped[str | None] = mapped_column(String(150))
    estimated_hours: Mapped[float | None] = mapped_column(Float)
    relevance_score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="recommended")
    recommended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="course_recommendations")


class CareerRoadmap(TimestampMixin, Base):
    __tablename__ = "career_roadmaps"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    career_prediction_id: Mapped[int | None] = mapped_column(ForeignKey("career_predictions.id", ondelete="SET NULL"), index=True)
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="active")
    target_date: Mapped[date | None] = mapped_column(Date)
    roadmap_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    user: Mapped["User"] = relationship(back_populates="roadmaps")
    career_prediction: Mapped["CareerPrediction | None"] = relationship(back_populates="roadmaps")
    progress_entries: Mapped[list["RoadmapProgress"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="roadmap")


class RoadmapProgress(TimestampMixin, Base):
    __tablename__ = "roadmap_progress"
    __table_args__ = (UniqueConstraint("roadmap_id", "milestone_order", name="uq_roadmap_progress_order"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("career_roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    milestone_order: Mapped[int] = mapped_column(Integer, nullable=False)
    milestone_title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="not_started")
    completion_percent: Mapped[float] = mapped_column(Float, nullable=False, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    roadmap: Mapped["CareerRoadmap"] = relationship(back_populates="progress_entries")


class Project(TimestampMixin, Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    roadmap_id: Mapped[int | None] = mapped_column(ForeignKey("career_roadmaps.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    project_url: Mapped[str | None] = mapped_column(String(1000))
    repository_url: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="planned")
    started_at: Mapped[date | None] = mapped_column(Date)
    completed_at: Mapped[date | None] = mapped_column(Date)

    user: Mapped["User"] = relationship(back_populates="projects")
    roadmap: Mapped["CareerRoadmap | None"] = relationship(back_populates="projects")


class CareerSnapshot(TimestampMixin, Base):
    __tablename__ = "career_snapshots"
    __table_args__ = (UniqueConstraint("user_id", "captured_at", name="uq_career_snapshots_user_captured"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    readiness_score: Mapped[float | None] = mapped_column(Float)
    profile_completeness_score: Mapped[float | None] = mapped_column(Float)
    snapshot_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="snapshots")
    health_records: Mapped[list["CareerHealth"]] = relationship(back_populates="snapshot")


class CareerGoal(TimestampMixin, Base):
    __tablename__ = "career_goals"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    goal_type: Mapped[str] = mapped_column(String(50), nullable=False, server_default="career")
    target_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="active")
    target_value: Mapped[float | None] = mapped_column(Float)
    current_value: Mapped[float | None] = mapped_column(Float)

    user: Mapped["User"] = relationship(back_populates="goals")
    progress_entries: Mapped[list["GoalProgress"]] = relationship(back_populates="goal", cascade="all, delete-orphan")


class GoalProgress(TimestampMixin, Base):
    __tablename__ = "goal_progress"
    __table_args__ = (UniqueConstraint("goal_id", "recorded_at", name="uq_goal_progress_goal_recorded"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("career_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    value: Mapped[float | None] = mapped_column(Float)
    progress_percent: Mapped[float | None] = mapped_column(Float)
    note: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    goal: Mapped["CareerGoal"] = relationship(back_populates="progress_entries")


class CareerHealth(TimestampMixin, Base):
    __tablename__ = "career_health"
    __table_args__ = (UniqueConstraint("user_id", "measured_at", name="uq_career_health_user_measured"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    snapshot_id: Mapped[int | None] = mapped_column(ForeignKey("career_snapshots.id", ondelete="SET NULL"), index=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_score: Mapped[float | None] = mapped_column(Float)
    market_score: Mapped[float | None] = mapped_column(Float)
    readiness_score: Mapped[float | None] = mapped_column(Float)
    health_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="health_records")
    snapshot: Mapped["CareerSnapshot | None"] = relationship(back_populates="health_records")
