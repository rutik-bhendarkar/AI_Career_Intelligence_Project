"""Validated payloads for user-specific AI outputs and goals."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class CareerPredictionCreate(BaseModel):
    resume_id: int | None = Field(default=None, gt=0)
    predicted_role: str = Field(min_length=1, max_length=150)
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    model_version: str | None = Field(default=None, max_length=100)
    input_data: dict[str, Any] | None = None
    prediction_data: dict[str, Any] | None = None
    generated_at: datetime


class CareerGoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    goal_type: str = Field(default="career", max_length=50)
    target_date: date | None = None
    target_value: float | None = None
