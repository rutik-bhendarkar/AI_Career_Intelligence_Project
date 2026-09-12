from __future__ import annotations

import pytest
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.database import create_engine_from_url, init_db
from backend.app.models import Base


@pytest.fixture()
def engine():
    engine = create_engine_from_url("sqlite+pysqlite:///:memory:")
    init_db(engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def db_session(engine):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session: Session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
