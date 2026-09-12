from __future__ import annotations


from pathlib import Path


def test_resource_directories_default_to_project_root(monkeypatch):
    from ai.common.config import AISettings

    project_root = Path(__file__).resolve().parents[2]
    monkeypatch.setenv("AI_CAREER_PROJECT_ROOT", str(project_root))
    monkeypatch.setenv("AI_CAREER_MODEL_DIR", "")
    monkeypatch.setenv("AI_CAREER_DATASET_DIR", "")
    monkeypatch.setenv("AI_CAREER_REPORTS_DIR", "")

    settings = AISettings.from_environment()

    assert settings.dataset_dir == project_root / "datasets"
    assert (settings.dataset_dir / "skills_clean.csv").is_file()
    assert settings.model_dir == project_root / "models"
    assert settings.reports_dir == project_root / "reports"


def test_relative_resource_directory_is_resolved_from_project_root(monkeypatch):
    from ai.common.config import AISettings

    project_root = Path(__file__).resolve().parents[2]
    monkeypatch.setenv("AI_CAREER_PROJECT_ROOT", str(project_root))
    monkeypatch.setenv("AI_CAREER_DATASET_DIR", "datasets")

    assert AISettings.from_environment().dataset_dir == project_root / "datasets"

def test_sbert_model_file_is_an_identifier(settings):
    from ai.career_recommendation.artifacts import CareerArtifacts
    artifacts = CareerArtifacts(settings)
    assert artifacts.sbert_identifier == "all-MiniLM-L6-v2"


def test_career_artifact_paths_exist(settings):
    for name in ["career_model.keras", "label_encoder.pkl", "scaler.pkl", "tfidf_vectorizer.pkl"]:
        assert (settings.model_dir / name).is_file()


def test_model_loading_when_ml_runtime_is_available(settings):
    import pytest
    pytest.importorskip("joblib")
    pytest.importorskip("tensorflow")
    from ai.career_recommendation.artifacts import CareerArtifacts
    artifacts = CareerArtifacts(settings)
    assert len(artifacts.load_encoder().classes_) == 40
    assert artifacts.load_scaler().n_features_in_ == 2
    assert artifacts.load_classifier().output_shape[-1] == 40
