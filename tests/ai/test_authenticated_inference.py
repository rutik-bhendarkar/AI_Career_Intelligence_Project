"""Opt-in integration test using the real cached models and an isolated database."""
import concurrent.futures
import os
import time

import pytest


@pytest.mark.skipif(os.getenv("RUN_REAL_INFERENCE") != "1", reason="requires real ML dependencies and model cache")
def test_authenticated_cold_and_concurrent_predictions():
    from fastapi.testclient import TestClient
    from backend.app.main import create_app

    with TestClient(create_app()) as client:
        assert client.post("/api/auth/register", json={"email": "inference@example.com", "password": "secure-password", "full_name": "Inference Test"}).status_code == 201
        token = client.post("/api/auth/login", json={"email": "inference@example.com", "password": "secure-password"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "Origin": "https://ai-career-intelligence-rosy.vercel.app"}
        payload = {"text": "Python SQL machine learning statistics", "experience_years": 1, "salary_lpa": 6, "top_n": 3}

        def predict(label):
            started = time.perf_counter()
            response = client.post("/api/career/predict", headers=headers, json=payload)
            print(label, response.status_code, round(time.perf_counter() - started, 2), flush=True)
            assert response.status_code == 200, response.text
            assert response.headers["access-control-allow-origin"] == headers["Origin"]
            assert len(response.json()["predictions"]) == 3

        predict("cold")
        predict("warm")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(predict, ("concurrent-1", "concurrent-2")))
