"""Exercise the running image with authenticated real inference."""
import json
import urllib.request

base = 'http://127.0.0.1:18000'


def request(path, body, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=65) as response:
        return json.load(response)


request('/api/auth/register', {'email': 'smoke@example.com', 'password': 'secure-password', 'full_name': 'Smoke Test'})
token = request('/api/auth/login', {'email': 'smoke@example.com', 'password': 'secure-password'})['access_token']
payload = {'text': 'Python SQL machine learning', 'experience_years': 1, 'salary_lpa': 6, 'top_n': 3}
for _ in range(2):
    result = request('/api/career/predict', payload, token)
    assert len(result['all_probabilities']) == 40
    assert len(result['predictions']) == 3
print('Authenticated repeated career inference succeeded')
