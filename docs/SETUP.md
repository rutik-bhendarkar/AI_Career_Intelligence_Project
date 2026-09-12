# Setup

## Backend

Use Python with the dependencies in [backend/requirements.txt](../backend/requirements.txt). From the repository root:

```text
python -m pip install -r backend/requirements.txt
```

Copy [backend/.env.example](../backend/.env.example) to `backend/.env` and set:

- `DATABASE_URL`: MySQL connection string, including the XAMPP port.
- `JWT_SECRET_KEY`: private random value with at least 32 characters.
- `CORS_ORIGINS`: comma-separated frontend origins.
- `AI_CAREER_*_DIR`: optional resource-directory overrides.
- `GEMINI_API_KEY`: required only for the mentor provider.

Start the API:

```text
python -m uvicorn backend.app.main:app --reload
```

Check `http://127.0.0.1:8000/api/health` and `http://127.0.0.1:8000/docs`.

## XAMPP/MySQL

1. Start MySQL in XAMPP and confirm its port.
2. Create a database named by the `DATABASE_URL`.
3. Apply `database/schema.sql`, or run `python -m backend.app.init_db` for a new database.
4. Keep credentials in `backend/.env`; do not commit that file.

The current startup helper creates mapped tables. A versioned migration system is still recommended before schema changes are deployed to an existing database.

## Frontend

Copy [frontend/.env.example](../frontend/.env.example) to `frontend/.env.local` and set `NEXT_PUBLIC_API_URL` to the API origin without a trailing slash.

```text
cd frontend
npm install
npm run dev
```

Release checks:

```text
npm run lint
npm run typecheck
npm run build
```

## Troubleshooting

- `DATABASE_URL is required`: configure `backend/.env` or the process environment.
- `JWT_SECRET_KEY is required`: replace the example placeholder with a private value.
- `ai_capability_unavailable`: verify the required artifact exists under `models/` and the Python dependency is installed.
- Salary prediction `503`: the trusted `salary_predictor_xgb.pkl` artifact is not currently included.
- Frontend API configuration error: set `NEXT_PUBLIC_API_URL` before building or running Next.js.
