"""Interview practice sessions, generated questions, and assessed results."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, PrimaryKey, TimestampMixin

if TYPE_CHECKING:
    from .user import User


class InterviewSession(TimestampMixin, Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    interview_type: Mapped[str] = mapped_column(String(50), nullable=False, server_default="technical")
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False, server_default="intermediate")
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="started")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    overall_score: Mapped[float | None] = mapped_column(Float)
    session_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    user: Mapped["User"] = relationship(back_populates="interview_sessions")
    questions: Mapped[list["InterviewQuestion"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    results: Mapped[list["InterviewResult"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class InterviewQuestion(TimestampMixin, Base):
    __tablename__ = "interview_questions"
    __table_args__ = (UniqueConstraint("session_id", "question_order", name="uq_interview_questions_session_order"),)

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_order: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(100))
    difficulty: Mapped[str | None] = mapped_column(String(30))
    expected_skills: Mapped[list[str] | None] = mapped_column(JSON)
    reference_answer: Mapped[str | None] = mapped_column(Text)

    session: Mapped["InterviewSession"] = relationship(back_populates="questions")
    result: Mapped["InterviewResult | None"] = relationship(back_populates="question", cascade="all, delete-orphan", uselist=False)


class InterviewResult(TimestampMixin, Base):
    __tablename__ = "interview_results"

    id: Mapped[int] = mapped_column(PrimaryKey, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("interview_questions.id", ondelete="CASCADE"), unique=True, nullable=False)
    answer_text: Mapped[str | None] = mapped_column(Text)
    score: Mapped[float | None] = mapped_column(Float)
    feedback: Mapped[str | None] = mapped_column(Text)
    strengths: Mapped[list[str] | None] = mapped_column(JSON)
    improvements: Mapped[list[str] | None] = mapped_column(JSON)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped["InterviewSession"] = relationship(back_populates="results")
    question: Mapped["InterviewQuestion"] = relationship(back_populates="result")
