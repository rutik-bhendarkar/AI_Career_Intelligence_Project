"""Identity, profile, and resume models."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PrimaryKey, TimestampMixin

if TYPE_CHECKING:
    from .career import CareerGoal, CareerHealth, CareerPrediction, CareerRoadmap, CareerSnapshot, CourseRecommendation, Project, SalaryPrediction, SkillGap, SkillHistory
    from .interview import InterviewSession
    from .mentor import MentorConversation, MentorMemory, Report


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="1")
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped["Profile | None"] = relationship(back_populates="user", cascade="all, delete-orphan", uselist=False)
    resumes: Mapped[list["Resume"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    career_predictions: Mapped[list["CareerPrediction"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    skill_history: Mapped[list["SkillHistory"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    skill_gaps: Mapped[list["SkillGap"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    salary_predictions: Mapped[list["SalaryPrediction"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    course_recommendations: Mapped[list["CourseRecommendation"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    roadmaps: Mapped[list["CareerRoadmap"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    interview_sessions: Mapped[list["InterviewSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    snapshots: Mapped[list["CareerSnapshot"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    goals: Mapped[list["CareerGoal"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    health_records: Mapped[list["CareerHealth"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    mentor_conversations: Mapped[list["MentorConversation"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    mentor_memories: Mapped[list["MentorMemory"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    reports: Mapped[list["Report"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class RevokedAccessToken(Base):
    """Server-side revocation records for otherwise stateless access tokens."""

    __tablename__ = "revoked_access_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    headline: Mapped[str | None] = mapped_column(String(255))
    location: Mapped[str | None] = mapped_column(String(150))
    current_role: Mapped[str | None] = mapped_column(String(150))
    years_experience: Mapped[float | None] = mapped_column(nullable=True)
    education_level: Mapped[str | None] = mapped_column(String(100))
    preferred_roles: Mapped[list[str] | None] = mapped_column(JSON)
    preferred_locations: Mapped[list[str] | None] = mapped_column(JSON)
    profile_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    user: Mapped["User"] = relationship(back_populates="profile")


class Resume(TimestampMixin, Base):
    __tablename__ = "resumes"
    __table_args__ = (UniqueConstraint("user_id", "content_hash", name="uq_resumes_user_content_hash"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str | None] = mapped_column(String(500))
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(100))
    parsed_text: Mapped[str | None] = mapped_column(Text)
    parsed_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="resumes")
    career_predictions: Mapped[list["CareerPrediction"]] = relationship(back_populates="resume")
