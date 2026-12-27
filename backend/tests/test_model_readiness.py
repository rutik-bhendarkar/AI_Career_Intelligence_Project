"""Readiness and bounded prediction behavior without loading ML artifacts."""
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.api import router as router_module


def test_readiness_reports_loading_failure_and_ready(monkeypatch):
    app = create_app()
    with TestClient(app) as client:
        for state in ('uninitialized', 'loading', 'failed', 'ready'):
            monkeypatch.setattr(router_module, 'career_model_status', lambda: state)
            response = client.get('/api/models/readiness')
            assert response.status_code == (200 if state == 'ready' else 503)
            assert response.json()['status'] == state
            if state != 'ready':
                assert response.headers['retry-after'] == '5'


def test_loading_prediction_is_not_started(monkeypatch):
    monkeypatch.setattr(router_module, 'career_model_status', lambda: 'loading')
    with TestClient(create_app()) as client:
        client.post('/api/auth/register', json={'email': 'readiness@example.com', 'password': 'secure-password', 'full_name': 'Readiness'})
        token = client.post('/api/auth/login', json={'email': 'readiness@example.com', 'password': 'secure-password'}).json()['access_token']
        response = client.post('/api/career/predict', headers={'Authorization': f'Bearer {token}'}, json={'text': 'Python', 'experience_years': 1, 'salary_lpa': 5})
        assert response.status_code == 503
        assert response.json()['status'] == 'loading'
        assert client.get('/api/career/history', headers={'Authorization': f'Bearer {token}'}).json() == []


def test_timed_out_inference_does_not_save_prediction(monkeypatch):
    from backend.app.core.errors import APIError

    async def timed_out(*args, **kwargs):
        raise APIError(504, 'ai_operation_timeout', 'Timed out')

    monkeypatch.setattr(router_module, 'career_model_status', lambda: 'ready')
    monkeypatch.setattr(router_module, '_run_ai', timed_out)
    with TestClient(create_app()) as client:
        client.post('/api/auth/register', json={'email': 'timeout@example.com', 'password': 'secure-password', 'full_name': 'Timeout'})
        token = client.post('/api/auth/login', json={'email': 'timeout@example.com', 'password': 'secure-password'}).json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        response = client.post('/api/career/predict', headers=headers, json={'text': 'Python', 'experience_years': 1, 'salary_lpa': 5})
        assert response.status_code == 504
        assert client.get('/api/career/history', headers=headers).json() == []
