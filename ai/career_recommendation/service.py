"""Production-safe extraction of the notebook's career confidence functions."""

from __future__ import annotations

from typing import Any
import logging
import time

from ai.common.data import CareerDataRepository
from ai.common.errors import InvalidInputError
from ai.common.text import normalize_skill

from .artifacts import CareerArtifacts

logger = logging.getLogger(__name__)


class CareerRecommendationService:
    def __init__(self, artifacts: CareerArtifacts, repository: CareerDataRepository) -> None:
        self._artifacts = artifacts
        self._repository = repository

    @staticmethod
    def get_confidence_category(score: float) -> str:
        if score >= 90:
            return "Very High"
        if score >= 75:
            return "High"
        if score >= 60:
            return "Moderate"
        if score >= 40:
            return "Low"
        return "Very Low"

    @staticmethod
    def calculate_entropy(probabilities: Any) -> float:
        import numpy as np
        probs = np.array(probabilities, dtype=float)
        probs = probs[probs > 0]
        return float(-np.sum(probs * np.log(probs))) if len(probs) else 0.0

    @staticmethod
    def normalize_probabilities(probabilities: Any) -> Any:
        import numpy as np
        probs = np.array(probabilities, dtype=float)
        total = probs.sum()
        return probs if total == 0 else probs / total

    def build_user_vector(self, text: str, experience_years: float, salary_lpa: float) -> Any:
        """Exact recovered DNN feature order: 384 SBERT dimensions + two scaled values."""
        if not isinstance(text, str) or not text.strip():
            raise InvalidInputError("text must be a non-empty string.")
        try:
            experience = float(experience_years)
            salary = float(salary_lpa)
        except (TypeError, ValueError) as exc:
            raise InvalidInputError("experience_years and salary_lpa must be numeric.") from exc
        import numpy as np
        encoder = self._artifacts.load_sentence_transformer()
        started = time.perf_counter()
        text_embedding = encoder.encode([text])[0]
        logger.info("career_stage stage=embedding duration_ms=%.1f", (time.perf_counter() - started) * 1000)
        scaler = self._artifacts.load_scaler()
        started = time.perf_counter()
        numeric_features_scaled = scaler.transform(np.array([[experience, salary]]))[0]
        logger.info("career_stage stage=scaling duration_ms=%.1f", (time.perf_counter() - started) * 1000)
        user_vector = np.hstack([text_embedding, numeric_features_scaled]).reshape(1, -1)
        if user_vector.shape[1] != 386:
            raise InvalidInputError(f"Recovered career model expects 386 features; preprocessing produced {user_vector.shape[1]}.")
        return user_vector

    def predict_role_confidence(self, text: str, experience_years: float, salary_lpa: float, top_n: int = 5) -> dict[str, Any]:
        if not isinstance(top_n, int) or top_n < 1:
            raise InvalidInputError("top_n must be a positive integer.")
        import numpy as np
        classifier = self._artifacts.load_classifier()
        vector = self.build_user_vector(text, experience_years, salary_lpa)
        started = time.perf_counter()
        probabilities = classifier.predict(vector, verbose=0)[0]
        logger.info("career_stage stage=prediction duration_ms=%.1f", (time.perf_counter() - started) * 1000)
        probabilities = self.normalize_probabilities(probabilities)
        encoder = self._artifacts.load_encoder()
        top_indices = np.argsort(probabilities)[-top_n:][::-1]
        predictions = []
        for idx in top_indices:
            score = float(probabilities[idx] * 100)
            predictions.append({
                "role": str(encoder.inverse_transform([idx])[0]),
                "confidence": round(score, 2),
                "category": self.get_confidence_category(score),
            })
        return {
            "top_role": predictions[0]["role"],
            "top_score": predictions[0]["confidence"],
            "entropy": round(self.calculate_entropy(probabilities), 4),
            "predictions": predictions,
            "all_probabilities": probabilities.tolist(),
        }

    def recommend_roles(self, user_skills_text: str, top_n: int = 3) -> list[dict[str, Any]]:
        """Notebook wrapper: fixed experience=1 and salary_lpa=12."""
        prediction = self.predict_role_confidence(user_skills_text, experience_years=1, salary_lpa=12, top_n=top_n)
        import pandas as pd
        predictions = pd.DataFrame(prediction["predictions"]).rename(columns={"role": "target_role", "confidence": "score"})
        predictions["target_role"] = predictions["target_role"].apply(normalize_skill)
        roles = self._repository.frame("career_roles")
        metadata = roles.groupby("target_role", as_index=False).agg(
            role_group=("role_group", "first"), seniority=("seniority", "first"), salary_lpa=("salary_lpa", "mean")
        )
        metadata["target_role"] = metadata["target_role"].apply(normalize_skill)
        merged = predictions.merge(metadata, on="target_role", how="left")
        merged["role_group"] = merged["role_group"].fillna("")
        merged["seniority"] = merged["seniority"].fillna("")
        merged["salary_lpa"] = merged["salary_lpa"].fillna(0.0)
        return merged.sort_values("score", ascending=False).head(top_n).to_dict(orient="records")

    @staticmethod
    def interpret_confidence(prediction_result: dict[str, Any]) -> str:
        top_score = float(prediction_result["top_score"])
        if top_score >= 90:
            return "Very strong match. The model is highly confident."
        if top_score >= 75:
            return "Strong match. The predicted role is likely correct."
        if top_score >= 60:
            return "Moderate match. The prediction is useful, but review the top gaps."
        if top_score >= 40:
            return "Weak match. The model is uncertain and may need more data."
        return "Very weak match. The profile may not fit this role closely."
