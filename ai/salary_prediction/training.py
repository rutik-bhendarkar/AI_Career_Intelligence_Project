"""Explicit, reproducible training for a historical USD salary estimator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai.common.config import AISettings
from ai.common.errors import DependencyUnavailableError, InvalidInputError

FEATURE_COLUMNS = ["work_year", "experience_level", "employment_type", "job_title", "employee_residence", "remote_ratio", "company_location", "company_size"]


def train_salary_models(settings: AISettings, output_path: Path | None = None) -> dict[str, Any]:
    """Compare regressors using clean, unscaled USD data and save the winner.

    The source is a historical dataset; its output is an estimate, never live
    market data. Training is caller initiated and never occurs in an API path.
    """
    try:
        import joblib
        import numpy as np
        import pandas as pd
        from sklearn.compose import ColumnTransformer
        from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import Ridge
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder
    except ImportError as exc:
        raise DependencyUnavailableError("Salary training requires pandas, scikit-learn, numpy, and joblib.") from exc

    source = settings.require_file(settings.dataset_dir, "salary_clean.csv")
    data = pd.read_csv(source)[FEATURE_COLUMNS + ["salary_in_usd"]].drop_duplicates().copy()
    data["salary_in_usd"] = pd.to_numeric(data["salary_in_usd"], errors="coerce")
    data = data.dropna(subset=["salary_in_usd"])
    if len(data) < 30 or (data["salary_in_usd"] <= 0).any():
        raise InvalidInputError("salary_clean.csv must contain at least 30 positive, unscaled USD targets.")
    if data["salary_in_usd"].abs().max() < 1000:
        raise InvalidInputError("salary_clean.csv appears transformed; refusing to train a monetary predictor.")

    numeric, categorical = ["work_year", "remote_ratio"], [column for column in FEATURE_COLUMNS if column not in {"work_year", "remote_ratio"}]
    def pipeline(model: Any) -> Any:
        preprocessing = ColumnTransformer([("numeric", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric), ("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical)])
        return Pipeline([("preprocessor", preprocessing), ("model", model)])

    candidates: dict[str, Any] = {
        "ridge": pipeline(Ridge(alpha=1.0)),
        "random_forest": pipeline(RandomForestRegressor(n_estimators=250, min_samples_leaf=2, random_state=42, n_jobs=-1)),
        "gradient_boosting": pipeline(GradientBoostingRegressor(random_state=42, n_estimators=200, learning_rate=0.05, max_depth=3)),
    }
    try:
        from xgboost import XGBRegressor
        candidates["xgboost"] = pipeline(XGBRegressor(n_estimators=300, learning_rate=0.05, max_depth=5, subsample=.8, colsample_bytree=.8, random_state=42, n_jobs=1))
    except ImportError:
        pass
    train_x, test_x, train_y, test_y = train_test_split(data[FEATURE_COLUMNS], data["salary_in_usd"], test_size=.2, random_state=42)
    metrics: dict[str, dict[str, float]] = {}
    for name, candidate in candidates.items():
        candidate.fit(train_x, train_y)
        predicted = candidate.predict(test_x)
        metrics[name] = {"mae_usd": round(float(mean_absolute_error(test_y, predicted)), 2), "rmse_usd": round(float(np.sqrt(mean_squared_error(test_y, predicted))), 2), "r2": round(float(r2_score(test_y, predicted)), 4)}
    winner_name = min(metrics, key=lambda name: metrics[name]["mae_usd"])
    winner = candidates[winner_name].fit(data[FEATURE_COLUMNS], data["salary_in_usd"])
    output_path = output_path or settings.model_dir / "salary_predictor.pkl"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(winner, output_path)
    metadata = {"model_version": "salary-historical-v1", "selected_model": winner_name, "metrics": metrics[winner_name], "candidate_metrics": metrics, "target": "salary_in_usd", "target_units": "USD", "source": source.name, "dataset_period": f"{int(data.work_year.min())}-{int(data.work_year.max())}", "trained_at": datetime.now(timezone.utc).isoformat(), "rows": int(len(data))}
    output_path.with_suffix(".metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    print(json.dumps(train_salary_models(AISettings.from_environment()), indent=2))
