"""Semantic course ranking with recovered scoring weights."""

from __future__ import annotations

import re
from typing import Any

from ai.career_recommendation.artifacts import CareerArtifacts
from ai.common.data import CareerDataRepository
from ai.common.errors import InvalidInputError


class CourseRecommendationService:
    def __init__(self, repository: CareerDataRepository, artifacts: CareerArtifacts) -> None:
        self._repository = repository
        self._artifacts = artifacts
        self._prepared: Any | None = None
        self._embeddings: Any | None = None

    @staticmethod
    def clean_text(value: Any) -> str:
        if value is None or (isinstance(value, float) and value != value):
            return ""
        text = re.sub(r"[^a-z0-9\s\+\#\.]", " ", str(value).lower().strip())
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def parse_enrollment(value: Any) -> float:
        if value is None or (isinstance(value, float) and value != value):
            return 0.0
        text = str(value).lower().replace(",", "").strip()
        try:
            if "k" in text:
                return float(text.replace("k", "")) * 1000
            if "m" in text:
                return float(text.replace("m", "")) * 1000000
            digits = re.sub(r"[^0-9.]", "", text)
            return float(digits) if digits else 0.0
        except ValueError:
            return 0.0

    def _prepare(self) -> Any:
        if self._prepared is None:
            import pandas as pd
            from sklearn.preprocessing import MinMaxScaler
            courses = self._repository.frame("courses")
            if "Unnamed: 0" in courses.columns:
                courses = courses.drop(columns=["Unnamed: 0"])
            courses["course_text"] = (courses["course_title"].astype(str) + " " + courses["course_organization"].astype(str) + " " + courses["course_Certificate_type"].astype(str) + " " + courses["course_difficulty"].astype(str)).apply(self.clean_text)
            courses["enrolled_num"] = courses["course_students_enrolled"].apply(self.parse_enrollment).fillna(0)
            ratings = pd.to_numeric(courses["course_rating"], errors="coerce")
            extracted = courses["course_rating"].astype(str).str.extract(r"(\d+\.?\d*)")[0].astype(float)
            courses["course_rating_num"] = ratings.fillna(extracted)
            courses["course_rating_num"] = courses["course_rating_num"].fillna(courses["course_rating_num"].median())
            courses[["rating_scaled", "enrollment_scaled"]] = MinMaxScaler().fit_transform(courses[["course_rating_num", "enrolled_num"]])
            self._prepared = courses
        return self._prepared.copy()

    def _course_embeddings(self) -> Any:
        if self._embeddings is None:
            self._embeddings = self._artifacts.load_sentence_transformer().encode(self._prepare()["course_text"].tolist(), show_progress_bar=False)
        return self._embeddings

    def build_course_query(self, target_role: str | None = None, user_skills: str | list[str] | None = None, missing_skills: str | list[str] | None = None, extra_context: str | None = None) -> str:
        parts: list[str] = []
        for value in (target_role, user_skills, missing_skills, extra_context):
            if value:
                parts.append(" ".join(value) if isinstance(value, list) else str(value))
        return self.clean_text(" ".join(parts))

    def recommend_courses(self, target_role: str | None = None, user_skill_input: str | list[str] | None = None, missing_skills: str | list[str] | None = None, desired_difficulty: str | None = None, top_n: int = 5) -> list[dict[str, Any]]:
        if top_n < 1:
            raise InvalidInputError("top_n must be positive.")
        query = self.build_course_query(target_role, user_skill_input, missing_skills)
        if not query.strip():
            raise InvalidInputError("Query text is empty. Provide target_role or user_skill_input.")
        from sklearn.metrics.pairwise import cosine_similarity
        courses = self._prepare()
        similarity = cosine_similarity(self._artifacts.load_sentence_transformer().encode([query]), self._course_embeddings())[0]
        courses["semantic_similarity"] = similarity
        courses["difficulty_boost"] = courses["course_difficulty"].apply(lambda course: 0.05 if desired_difficulty is not None and self.clean_text(desired_difficulty) in self.clean_text(course) else 0.0)
        courses["final_score"] = 0.70 * courses["semantic_similarity"] + 0.20 * courses["rating_scaled"] + 0.05 * courses["enrollment_scaled"] + 0.05 * courses["difficulty_boost"]
        result = courses.sort_values("final_score", ascending=False).head(top_n)[["course_title", "course_organization", "course_Certificate_type", "course_rating", "course_difficulty", "course_students_enrolled", "semantic_similarity", "final_score"]]
        return result.to_dict(orient="records")
