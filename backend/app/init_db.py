"""Run `python -m backend.app.init_db` to create the configured schema."""

from .core.database import init_db


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully.")
