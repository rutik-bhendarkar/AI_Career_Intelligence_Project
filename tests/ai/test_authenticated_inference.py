"""Opt-in integration test using the real cached models and an isolated database."""
import concurrent.futures
import os
import time

import pytest


@pytest.fixture
def concurrent_database(monkeypatch, tmp_path):
    from backend.app.core.config import get_settings
    from backend.app.core.database import get_engine, get_session_factory, get_health_check_engine
    # A single StaticPool connection for SQLite :memory: cannot safely host
    # concurrent transactions. Use a disposable file with separate connections.
    monkeypatch.setenv('DATABASE_URL', f"sqlite+pysqlite:///{(tmp_path / 'inference.sqlite').as_posix()}")
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    get_health_check_engine.cache_clear()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    get_health_check_engine.cache_clear()


@pytest.mark.skipif(os.getenv("RUN_REAL_INFERENCE") != "1", reason="requires real ML dependencies and model cache")
def test_authenticated_cold_and_concurrent_predictions(concurrent_database):
    from fastapi.testclient import TestClient
    from backend.app.main import create_app

    with TestClient(create_app()) as client:
        started = time.perf_counter()
        while time.perf_counter() - started < 180:
            readiness = client.get('/api/models/readiness')
            if readiness.status_code == 200:
                break
            assert readiness.json()['status'] != 'failed', readiness.text
            time.sleep(1)
        assert readiness.status_code == 200, readiness.text
        print('warmup seconds', round(time.perf_counter() - started, 2), flush=True)
        assert client.post("/api/auth/register", json={"email": "inference@example.com", "password": "secure-password", "full_name": "Inference Test"}).status_code == 201
        token = client.post("/api/auth/login", json={"email": "inference@example.com", "password": "secure-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "Origin": "https://ai-career-intelligence-rosy.vercel.app"}
        payload = {"text": "Python SQL machine learning statistics", "experience_years": 1, "top_n": 3}

        def predict(label):
            started = time.perf_counter()
            response = client.post("/api/career/predict", headers=headers, json=payload)
            print(label, response.status_code, round(time.perf_counter() - started, 2), flush=True)
            if response.status_code == 503:
                assert response.json()['error']['code'] == 'model_busy'
                return response.status_code
            assert response.status_code == 200, response.text
            assert response.headers["access-control-allow-origin"] == headers["Origin"]
            assert len(response.json()["predictions"]) == 3
            assert response.json()['scoring_version'] == 'hybrid-role-coverage-v1'
            return response.status_code

        assert predict("first") == 200
        assert predict("warm") == 200
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(predict, ("concurrent-1", "concurrent-2")))
            assert 200 in statuses
        history = client.get('/api/career/history', headers=headers).json()
        assert history and history[0]['confidence_score'] is None
        assert history[0]['prediction_data']['scoring_version'] == 'hybrid-role-coverage-v1'
