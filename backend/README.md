# FastAPI backend

1. Copy the repository [`.env.example`](../.env.example) to `.env` (or use `backend/.env`) and set your real MySQL/XAMPP `DATABASE_URL` and a cryptographically random `JWT_SECRET_KEY` of at least 32 characters. Keep `JWT_ALGORITHM=HS256`; set the issuer/audience values to match the deployed API and web client.
2. Install dependencies: `python -m pip install -r backend/requirements.txt`.
3. Start the API from the repository root: `python -m uvicorn backend.app.main:app --reload`.

OpenAPI is available at `/docs` and `/openapi.json`; the health probe is `GET /api/health`.

The server initializes mapped tables at startup. Model-backed endpoints require the existing artifacts in `models/`; if an artifact or optional dependency is unavailable, the API returns a structured `503` rather than a fabricated result. The recovered salary model artifact is currently absent, so salary inference remains unavailable until a trusted `salary_predictor_xgb.pkl` is supplied or explicitly trained through the AI layer.
