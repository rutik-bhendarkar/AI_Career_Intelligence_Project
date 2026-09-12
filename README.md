# AI Career Intelligence System

An existing full-stack career intelligence application built around the recovered AI implementation in `notebooks/ai_career_intelligence_system.py`.

## Components

- `ai/`: recovered career, skills, courses, roadmap, resume, interview, mentor, and explainability services.
- `backend/`: FastAPI API, SQLAlchemy persistence, authentication, and user-scoped application services.
- `frontend/`: Next.js workspace UI with light/dark theme support.
- `models/`: preserved career model and preprocessing artifacts. These are read-only runtime resources.
- `datasets/`: reference and generated CSV data used by the recovered services.
- `tests/`: backend, database, integration, and AI regression tests.

User data and analysis history belong in MySQL. Trained models and datasets remain outside MySQL.

## Current capability status

Career prediction, skill analysis, course recommendations, roadmap generation, career paths, resume parsing/analysis, ATS analysis, job-description matching, interview question generation/readiness, explainability, career snapshots, and mentor integration are implemented where their required dependencies and configuration are available.

Salary inference is unavailable until the trusted `models/salary_predictor_xgb.pkl` artifact is recovered. Interview answer evaluation is not part of the recovered source implementation and is intentionally not presented as an available UI action.

## Setup

1. Configure the backend using [backend/.env.example](backend/.env.example). Set a real MySQL `DATABASE_URL` and a random `JWT_SECRET_KEY` of at least 32 characters.
2. Install Python dependencies: `python -m pip install -r backend/requirements.txt`.
3. Create the MySQL schema with `mysql -u USER -p -P PORT < database/schema.sql`, or run `python -m backend.app.init_db` for a new database.
4. Configure the frontend from [frontend/.env.example](frontend/.env.example) with `NEXT_PUBLIC_API_URL`.
5. Install frontend dependencies in `frontend/`: `npm install`.

Detailed setup notes are in [docs/SETUP.md](docs/SETUP.md) and [database/README.md](database/README.md).

## Run

From the repository root:

```text
python -m uvicorn backend.app.main:app --reload
```

In a second terminal:

```text
cd frontend
npm run dev
```

The API health check is `GET /api/health`. FastAPI documentation is available at `/docs`.

## Test

```text
python -m pytest backend/tests -q
python -m pytest tests/ai -q
cd frontend
npm run lint
npm run typecheck
npm run build
```

The backend tests use SQLite for isolation. Live MySQL and browser-level checks require the configured local services.

## Security notes

- Keep `.env` and `backend/.env` private; both are ignored by Git.
- Never commit API keys, database passwords, JWT secrets, uploaded resumes, or generated reports containing personal data.
- Only trusted, release-controlled model artifacts may be deserialized.
- Resume uploads are temporary and are removed after parsing; production deployments should add signature, malware, and parser-resource controls.

## Documentation

- [Setup](docs/SETUP.md)
- [API documentation](docs/API_DOCUMENTATION.md)
- [Database](docs/DATABASE.md)
- [Colab-to-production map](docs/COLAB_TO_PRODUCTION_MAP.md)
- [UI reference](docs/ui-reference.png)
