"""Exercise the running image with authenticated real inference."""
import json
import concurrent.futures
import time
import urllib.error
import urllib.request

base = 'http://127.0.0.1:18000'
origin = 'https://ai-career-intelligence-rosy.vercel.app'


def request(path, body, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=65) as response:
        return json.load(response)


request('/api/auth/register', {'email': 'smoke@example.com', 'password': 'secure-password', 'full_name': 'Smoke Test'})
token = request('/api/auth/login', {'email': 'smoke@example.com', 'password': 'secure-password'})['access_token']
preflight = urllib.request.Request(base + '/api/career/predict', method='OPTIONS', headers={'Origin': origin, 'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'authorization,content-type'})
with urllib.request.urlopen(preflight, timeout=10) as response:
    assert response.headers['Access-Control-Allow-Origin'] == origin
payload = {'text': 'Python SQL machine learning', 'experience_years': 1, 'salary_lpa': 6, 'top_n': 3}
for _ in range(2):
    started = time.perf_counter()
    result = request('/api/career/predict', payload, token)
    assert len(result['all_probabilities']) == 40
    assert len(result['predictions']) == 3
    print('career prediction seconds', round(time.perf_counter() - started, 3))
def concurrent_prediction(_):
    try:
        request('/api/career/predict', payload, token)
        return 200
    except urllib.error.HTTPError as error:
        return error.code
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    statuses = list(pool.map(concurrent_prediction, range(2)))
    assert 200 in statuses and all(code in (200, 503) for code in statuses), statuses
salary = request('/api/salary/predict', {'work_year': 2022, 'experience_level': 'SE', 'employment_type': 'FT', 'job_title': 'Data Scientist', 'employee_residence': 'US', 'remote_ratio': 100, 'company_location': 'US', 'company_size': 'M'}, token)
assert salary['predicted_salary_usd'] > 0
courses = request('/api/courses/recommend', {'target_role': 'data scientist', 'skills': 'python sql', 'top_n': 3}, token)
assert courses
skills = request('/api/skills/analyze', {'target_role': 'data scientist', 'skills': 'python sql'}, token)
assert 'readiness_score' in skills
boundary = 'career-smoke-boundary'
upload_body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="resume.txt"\r\nContent-Type: text/plain\r\n\r\nPython SQL data science projects and statistics\r\n--{boundary}--\r\n').encode()
upload_request = urllib.request.Request(base + '/api/resume/upload', data=upload_body, headers={'Authorization': f'Bearer {token}', 'Content-Type': f'multipart/form-data; boundary={boundary}'})
with urllib.request.urlopen(upload_request, timeout=20) as response:
    resume_id = json.load(response)['resume_id']
analysis = request('/api/resume/analyze', {'resume_id': resume_id, 'target_role': 'data scientist', 'job_description': 'Python data science and statistics experience'}, token)
assert 'final_ats_score' in analysis
history_request = urllib.request.Request(base + '/api/career/history', headers={'Authorization': f'Bearer {token}'})
with urllib.request.urlopen(history_request, timeout=10) as response:
    assert len(json.load(response)) >= 2
print('Authenticated repeated career inference succeeded')
