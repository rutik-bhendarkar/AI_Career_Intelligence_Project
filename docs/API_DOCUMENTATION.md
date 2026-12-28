# API Documentation

The API is served by FastAPI under the `/api` prefix. Protected endpoints require `Authorization: Bearer <access_token>`.

## System and authentication

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `PUT /api/auth/profile`

## Career and learning

- `POST /api/career/predict`
- `GET /api/career/history`
- `POST /api/career/path`
- `POST /api/skills/analyze`
- `GET /api/skills/history`
- Salary prediction has been retired. Existing historical records and artifacts are retained.
- `POST /api/courses/recommend`
- `GET /api/courses/recommendations`
- `POST /api/roadmap/generate`
- `GET /api/roadmap`
- `PUT /api/roadmap/progress`

## Resume and interviews

- `POST /api/resume/upload`
- `POST /api/resume/analyze`
- `GET /api/resume/history`
- `POST /api/jd/match`
- `POST /api/interview/questions`
- `GET /api/interview/history`
- `POST /api/interview/evaluate` returns `501` because answer evaluation is not in the recovered AI source.

## Career twin, goals, mentor, and reports

- `GET /api/career-twin`
- `POST /api/career-twin/snapshot`
- `GET /api/career-twin/history`
- `GET /api/career-health`
- `POST /api/goals`
- `GET /api/goals`
- `PUT /api/goals/{goal_id}`
- `POST /api/goals/{goal_id}/progress`
- `POST /api/mentor/chat` (requires the configured Gemini provider)
- `GET /api/mentor/history`
- `GET /api/reports`

Validation and application failures use this shape:

```json
{"error": {"code": "error_code", "message": "Human-readable message"}}
```

Interactive OpenAPI documentation is available at `/docs` when the backend is running.
