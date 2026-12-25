"""Create a reproducible, non-mutating quality report for Phase 2 datasets.

Run from the repository root:
    python scripts/audit_ml_datasets.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATASETS = (
    "career_roles_clean.csv", "career_roles_processed.csv", "salary_clean.csv",
    "salary_processed.csv", "jobs_clean.csv", "jobs_processed.csv", "courses_clean.csv",
)


def _frame_report(path: Path) -> dict[str, Any]:
    frame = pd.read_csv(path)
    result: dict[str, Any] = {
        "rows": int(len(frame)),
        "columns": list(frame.columns),
        "duplicate_rows": int(frame.duplicated().sum()),
        "missing_values": {key: int(value) for key, value in frame.isna().sum().items() if value},
    }
    if "target_role" in frame:
        counts = frame["target_role"].fillna("<missing>").value_counts()
        result["class_distribution"] = {str(key): int(value) for key, value in counts.items()}
        result["class_imbalance_ratio"] = round(float(counts.max() / counts.min()), 4) if len(counts) and counts.min() else None
    if "salary_in_usd" in frame:
        target = pd.to_numeric(frame["salary_in_usd"], errors="coerce")
        result["salary_in_usd"] = {
            "minimum": float(target.min()), "maximum": float(target.max()),
            "mean": float(target.mean()), "negative_values": int((target < 0).sum()),
        }
    return result


def audit() -> dict[str, Any]:
    datasets_dir = ROOT / "datasets"
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "datasets": {}}
    for name in DATASETS:
        path = datasets_dir / name
        report["datasets"][name] = _frame_report(path) if path.is_file() else {"error": "missing"}
    clean = report["datasets"].get("salary_clean.csv", {}).get("salary_in_usd", {})
    processed = report["datasets"].get("salary_processed.csv", {}).get("salary_in_usd", {})
    report["findings"] = [
        "salary_clean.csv is the only salary source approved for monetary prediction targets.",
        "salary_processed.csv has standardized salary_in_usd values and must never be used as a displayed monetary target.",
        "Career-model accuracy cannot be measured from this dataset alone because no held-out split or training provenance was preserved with the Keras artifact.",
    ]
    if processed.get("negative_values", 0):
        report["findings"].append("Negative values in salary_processed.csv confirm the target is transformed, not USD currency.")
    if clean.get("minimum", 0) <= 0:
        report["findings"].append("Review zero/negative values in the clean salary source before a production retrain.")
    return report


if __name__ == "__main__":
    output = ROOT / "reports" / "dataset_audit.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(audit(), indent=2), encoding="utf-8")
    print(output)
