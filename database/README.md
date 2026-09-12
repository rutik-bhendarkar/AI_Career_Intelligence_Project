# Database layer

The `ai_career_platform` database stores only account data and user-specific AI requests, results, plans, and history. It does **not** store trained model files or datasets: those remain in the repository-level `models/` and `datasets/` directories.

## Configure XAMPP MySQL

1. Start MySQL in XAMPP and confirm its configured TCP port. XAMPP installations may use `3307`; do not assume `3306`.
2. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` with your real credentials and port. Never commit this file.
3. Create the schema with a MySQL client: `mysql -u YOUR_USER -p -P 3307 < database/schema.sql`.

Alternatively, once `DATABASE_URL` is set, run `python -m backend.app.init_db` from the repository root. This creates the mapped tables through SQLAlchemy. Choose one bootstrap route for a new database; the SQL file is the portable MySQL source of truth.

The connection layer uses `pool_pre_ping`, bounded pool size/overflow, and connection recycling. Tune those through `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, and `DB_POOL_RECYCLE_SECONDS` if needed.

## Migrations and data

No seed data is included: production user data should begin empty, and the static model/dataset resources already live outside MySQL. For later schema changes, introduce Alembic migrations rather than editing an already-deployed database manually.
