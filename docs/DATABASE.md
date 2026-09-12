# Database

## Responsibilities

MySQL stores users, profiles, resumes and parsed data, AI prediction history, skill history and gaps, course recommendations, roadmaps and progress, interview sessions, career snapshots, goals, mentor messages, and reports.

Model binaries remain in `models/`. Static and generated datasets remain in `datasets/`. Trained models are never stored in MySQL.

## Connection

Configure `DATABASE_URL` in `backend/.env`, for example:

```text
mysql+pymysql://USER:PASSWORD@127.0.0.1:3307/ai_career_platform?charset=utf8mb4
```

The backend uses SQLAlchemy with `pool_pre_ping`, bounded pool settings, and connection recycling. See [database/README.md](../database/README.md) for XAMPP instructions.

## Schema and ownership

`database/schema.sql` is the portable MySQL bootstrap schema. SQLAlchemy models are under [backend/app/models](../backend/app/models). Foreign keys use user ownership and cascade rules so application queries can enforce per-user isolation.

Every authenticated history query and ID-based mutation must constrain the record by the current user's ID. Do not expose raw database sessions or accept user IDs from the browser.

## Development tests

Backend tests use an in-memory SQLite database to verify model creation, CRUD behavior, authentication, validation, and isolation. They do not prove live MySQL connectivity. Run live verification after configuring XAMPP/MySQL:

```text
python -m pytest backend/tests -q
```

The current startup helper uses `create_all` for initial database creation. Introduce versioned migrations before applying schema changes to an existing deployment.
