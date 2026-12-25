"""Exact notebook XGBoost pipeline; training is explicit because its artifact is absent."""

from __future__ import annotations

from pathlib import Path
import json
from typing import Any

from ai.common.config import AISettings
from ai.common.errors import ArtifactLoadError, DependencyUnavailableError, InvalidInputError


class SalaryPredictionService:
    feature_columns = ["work_year", "experience_level", "employment_type", "job_title", "employee_residence", "remote_ratio", "company_location", "company_size"]

    def __init__(self, settings: AISettings, model: Any | None = None) -> None:
        self._settings = settings
        self._model = model

    @staticmethod
    def get_salary_band(salary_usd: float) -> str:
        if salary_usd < 30000:
            return "Low"
        if salary_usd < 70000:
            return "Medium"
        if salary_usd < 120000:
            return "High"
        return "Very High"

    def load_model(self, filename: str = "salary_predictor.pkl") -> Any:
        if self._model is None:
            path = self._settings.model_dir / filename
            # Report the deterministic deployment problem first. Loading a file
            # that is not present must not depend on whether its optional loader
            # library happens to be installed.
            if not path.is_file():
                raise ArtifactLoadError("No validated salary_predictor.pkl is available. Run `python -m ai.salary_prediction.training` only after reviewing the historical dataset audit.")
            try:
                import joblib
            except ImportError as exc:
                raise DependencyUnavailableError("joblib is required to load the salary model.") from exc
            try:
                self._model = joblib.load(path)
            except Exception as exc:
                raise ArtifactLoadError(f"Could not load salary model: {path}") from exc
        return self._model

    def train_from_recovered_dataset(self, output_path: Path | None = None) -> dict[str, Any]:
        """Compatibility wrapper for the safe Phase 2 training pipeline."""
        from .training import train_salary_models
        return train_salary_models(self._settings, output_path)

    def _metadata(self) -> dict[str, Any]:
        path = self._settings.model_dir / "salary_predictor.metadata.json"
        if not path.is_file():
            return {}
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ArtifactLoadError("Salary model metadata is unreadable.") from exc
        if value.get("target_units") != "USD" or value.get("target") != "salary_in_usd":
            raise ArtifactLoadError("Salary model metadata does not prove an unscaled USD target.")
        return value

    def predict_salary(self, *, work_year: int, experience_level: str, employment_type: str, job_title: str, employee_residence: str, remote_ratio: float, company_location: str, company_size: str) -> dict[str, Any]:
        if not 0 <= float(remote_ratio) <= 100:
            raise InvalidInputError("remote_ratio must be between 0 and 100.")
        try:
            import pandas as pd
        except ImportError as exc:
            raise DependencyUnavailableError("pandas is required for salary prediction.") from exc
        values = {"work_year": work_year, "experience_level": experience_level, "employment_type": employment_type, "job_title": job_title, "employee_residence": employee_residence, "remote_ratio": remote_ratio, "company_location": company_location, "company_size": company_size}
        if any(not str(value).strip() for key, value in values.items() if key not in {"work_year", "remote_ratio"}):
            raise InvalidInputError("All categorical salary fields must be non-empty.")
        metadata = self._metadata()
        prediction = round(float(self.load_model().predict(pd.DataFrame([values]))[0]), 2)
        if prediction <= 0:
            raise ArtifactLoadError("Salary model returned a non-positive value; refusing to present it as currency.")
        mae = float(metadata.get("metrics", {}).get("mae_usd", 0))
        return {"predicted_salary_usd": prediction, "estimated_range_usd": [round(max(0, prediction - mae), 2), round(prediction + mae, 2)] if mae else None, "salary_band": self.get_salary_band(prediction), "currency": "USD", "dataset_period": metadata.get("dataset_period"), "model_version": metadata.get("model_version"), "disclaimer": "Historical dataset estimate, not live market data, an offer, or a guarantee."}
