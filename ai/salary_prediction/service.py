"""Exact notebook XGBoost pipeline; training is explicit because its artifact is absent."""

from __future__ import annotations

from pathlib import Path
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

    def load_model(self, filename: str = "salary_predictor_xgb.pkl") -> Any:
        if self._model is None:
            path = self._settings.model_dir / filename
            # Report the deterministic deployment problem first. Loading a file
            # that is not present must not depend on whether its optional loader
            # library happens to be installed.
            if not path.is_file():
                raise ArtifactLoadError("Recovered Colab source requires salary_predictor_xgb.pkl, but that artifact is not present. Run train_from_recovered_dataset explicitly after confirming the original artifact cannot be recovered.")
            try:
                import joblib
            except ImportError as exc:
                raise DependencyUnavailableError("joblib is required to load the salary model.") from exc
            try:
                self._model = joblib.load(path)
            except Exception as exc:
                raise ArtifactLoadError(f"Could not load salary model: {path}") from exc
        return self._model

    def train_from_recovered_dataset(self, output_path: Path | None = None) -> dict[str, float]:
        """Run the source notebook's XGBRegressor training recipe explicitly.

        No training occurs automatically at service startup or inference time.
        ``salary_processed.csv`` is selected because the notebook trains after its
        in-memory salary target has been standard-scaled.
        """
        try:
            import joblib
            import numpy as np
            import pandas as pd
            from sklearn.compose import ColumnTransformer
            from sklearn.impute import SimpleImputer
            from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
            from sklearn.model_selection import train_test_split
            from sklearn.pipeline import Pipeline
            from sklearn.preprocessing import OneHotEncoder
            from xgboost import XGBRegressor
        except ImportError as exc:
            raise DependencyUnavailableError("pandas, scikit-learn, xgboost, joblib, and numpy are required to train the recovered salary pipeline.") from exc
        path = self._settings.require_file(self._settings.dataset_dir, "salary_processed.csv")
        salary_df = pd.read_csv(path)[self.feature_columns + ["salary_in_usd"]].drop_duplicates().reset_index(drop=True)
        numeric = ["work_year", "remote_ratio"]
        categorical = ["experience_level", "employment_type", "job_title", "employee_residence", "company_location", "company_size"]
        preprocessor = ColumnTransformer(transformers=[("num", Pipeline(steps=[("imputer", SimpleImputer(strategy="median"))]), numeric), ("cat", Pipeline(steps=[("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical)])
        train_x, test_x, train_y, test_y = train_test_split(salary_df[self.feature_columns], salary_df["salary_in_usd"], test_size=0.2, random_state=42)
        model = Pipeline(steps=[("preprocessor", preprocessor), ("model", XGBRegressor(n_estimators=300, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8, random_state=42))])
        model.fit(train_x, train_y)
        predictions = model.predict(test_x)
        self._model = model
        if output_path:
            joblib.dump(model, output_path)
        return {"mae": float(mean_absolute_error(test_y, predictions)), "rmse": float(np.sqrt(mean_squared_error(test_y, predictions))), "r2": float(r2_score(test_y, predictions))}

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
        prediction = round(float(self.load_model().predict(pd.DataFrame([values]))[0]), 2)
        return {"predicted_salary_usd": prediction, "salary_band": self.get_salary_band(prediction)}
