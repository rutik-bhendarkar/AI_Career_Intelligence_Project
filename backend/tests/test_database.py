from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError, OperationalError

from backend.app.core.database import (
    check_db_connected,
    create_engine_from_url,
    init_db,
    normalize_database_url,
)
from backend.app.models import (
    Base,
    CareerGoal,
    CareerPrediction,
    CareerRoadmap,
    GoalProgress,
    InterviewQuestion,
    InterviewResult,
    InterviewSession,
    Profile,
    Resume,
    RoadmapProgress,
    User,
)


EXPECTED_TABLES = {
    "users", "profiles", "resumes", "career_predictions", "skill_history",
    "skill_gaps", "salary_predictions", "course_recommendations", "career_roadmaps",
    "roadmap_progress", "projects", "interview_sessions", "interview_questions",
    "interview_results", "career_snapshots", "career_goals", "goal_progress",
    "career_health", "mentor_conversations", "mentor_memory", "reports",
}


def test_bare_mysql_url_is_normalized_to_pymysql_driver():
    assert (
        normalize_database_url("mysql://user:password@host:3306/database")
        == "mysql+pymysql://user:password@host:3306/database"
    )
    # Engine construction must pick the PyMySQL DBAPI, never MySQLdb.
    engine = create_engine_from_url("mysql://user:password@host:3306/database")
    try:
        assert engine.url.get_backend_name() == "mysql"
        assert engine.url.get_driver_name() == "pymysql"
        assert engine.driver == "pymysql"
    finally:
        engine.dispose()
    # Already-qualified and non-MySQL URLs pass through untouched.
    assert (
        normalize_database_url("mysql+pymysql://user:password@host:3306/database")
        == "mysql+pymysql://user:password@host:3306/database"
    )
    assert normalize_database_url("sqlite+pysqlite:///:memory:") == "sqlite+pysqlite:///:memory:"


def test_database_connection(engine):
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_all_application_tables_are_created(engine):
    assert EXPECTED_TABLES <= set(inspect(engine).get_table_names())


def test_mysql_engine_has_bounded_connect_and_pool_timeouts():
    import inspect

    # A MySQL URL must construct an engine whose connections and pool waits are
    # explicitly bounded so an unreachable host cannot hang startup forever.
    engine = create_engine_from_url(
        "mysql+pymysql://user:password@host:3306/database",
        pool_timeout_seconds=7,
        connect_timeout_seconds=3,
        read_timeout_seconds=21,
        write_timeout_seconds=17,
    )
    try:
        assert engine.pool.timeout() == 7
        cparams = inspect.getclosurevars(engine.pool._creator).nonlocals["cparams"]
        assert cparams["connect_timeout"] == 3
        assert cparams["read_timeout"] == 21
        assert cparams["write_timeout"] == 17
    finally:
        engine.dispose()


def test_init_db_retries_transient_connection_failures(monkeypatch):
    attempts = {"count": 0}
    real_create_all = Base.metadata.create_all

    def flaky_create_all(bind=None, **kwargs):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise OperationalError("statement", {}, ConnectionError("server is not reachable"))
        return real_create_all(bind=bind, **kwargs)

    monkeypatch.setattr(Base.metadata, "create_all", flaky_create_all)
    init_db(create_engine_from_url("sqlite+pysqlite:///:memory:"), max_attempts=3, retry_delay_seconds=0)
    assert attempts["count"] == 3


def test_init_db_raises_after_retries_are_exhausted(monkeypatch):
    attempts = {"count": 0}

    def always_fail(bind=None, **kwargs):
        attempts["count"] += 1
        raise OperationalError("statement", {}, ConnectionError("server is not reachable"))

    monkeypatch.setattr(Base.metadata, "create_all", always_fail)
    with pytest.raises(OperationalError):
        init_db(create_engine_from_url("sqlite+pysqlite:///:memory:"), max_attempts=2, retry_delay_seconds=0)
    assert attempts["count"] == 2


def test_init_db_uses_exponential_backoff_between_attempts(monkeypatch):
    attempts = {"count": 0}
    sleeps: list[float] = []
    real_create_all = Base.metadata.create_all

    def flaky_create_all(bind=None, **kwargs):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise OperationalError("statement", {}, ConnectionError("server is not reachable"))
        return real_create_all(bind=bind, **kwargs)

    monkeypatch.setattr(Base.metadata, "create_all", flaky_create_all)
    monkeypatch.setattr(
        "backend.app.core.database.time.sleep", lambda seconds: sleeps.append(float(seconds))
    )
    init_db(
        create_engine_from_url("sqlite+pysqlite:///:memory:"),
        max_attempts=3,
        retry_delay_seconds=1,
    )
    assert attempts["count"] == 3
    # Delay grows exponentially: base, then base*2.
    assert sleeps == [1.0, 2.0]


def test_init_db_exponential_backoff_is_capped(monkeypatch):
    attempts = {"count": 0}
    sleeps: list[float] = []

    def always_fail(bind=None, **kwargs):
        attempts["count"] += 1
        raise OperationalError("statement", {}, ConnectionError("server is not reachable"))

    monkeypatch.setattr(Base.metadata, "create_all", always_fail)
    monkeypatch.setattr(
        "backend.app.core.database.time.sleep", lambda seconds: sleeps.append(float(seconds))
    )
    with pytest.raises(OperationalError):
        init_db(
            create_engine_from_url("sqlite+pysqlite:///:memory:"),
            max_attempts=4,
            retry_delay_seconds=10,
            max_delay_seconds=15,
        )
    assert attempts["count"] == 4
    # Un-capped would be [10, 20, 40]; the cap turns the growth into [10, 15, 15].
    assert sleeps == [10.0, 15.0, 15.0]


def test_check_db_connected_reports_a_reachable_database(engine):
    assert check_db_connected(engine) is True


def test_check_db_connected_reports_unreachable_database():
    # A fully qualified MySQL URL normalizes to PyMySQL and fails fast against
    # an unroutable host; the probe must return False instead of raising.
    engine = create_engine_from_url(
        "mysql+pymysql://user:password@10.255.255.1:3306/unreachable",
        connect_timeout_seconds=1,
        read_timeout_seconds=1,
        write_timeout_seconds=1,
        pool_timeout_seconds=1,
    )
    try:
        assert check_db_connected(engine) is False
    finally:
        engine.dispose()


def test_basic_crud_and_relationships(db_session):
    now = datetime.now(timezone.utc)
    user = User(email="ada@example.com", password_hash="hashed-password", full_name="Ada Lovelace")
    user.profile = Profile(current_role="Analyst", preferred_roles=["ML Engineer"])
    resume = Resume(user=user, original_filename="ada.pdf", content_hash="a" * 64, parsed_data={"skills": ["Python"]})
    prediction = CareerPrediction(
        user=user, resume=resume, predicted_role="ML Engineer", confidence_score=0.91, generated_at=now
    )
    roadmap = CareerRoadmap(user=user, career_prediction=prediction, target_role="ML Engineer", title="Transition plan")
    roadmap.progress_entries.append(RoadmapProgress(milestone_order=1, milestone_title="Learn SQL"))
    goal = CareerGoal(user=user, title="Build portfolio")
    goal.progress_entries.append(GoalProgress(progress_percent=25, recorded_at=now))
    session = InterviewSession(user=user, target_role="ML Engineer", started_at=now)
    question = InterviewQuestion(session=session, question_order=1, question_text="Explain overfitting.")
    InterviewResult(session=session, question=question, score=0.85, evaluated_at=now)

    db_session.add_all([user, resume, prediction, roadmap, goal, session])
    db_session.commit()

    stored_user = db_session.scalar(select(User).where(User.email == "ada@example.com"))
    assert stored_user is not None
    assert stored_user.profile is not None
    assert stored_user.resumes[0].career_predictions[0].predicted_role == "ML Engineer"
    assert stored_user.roadmaps[0].progress_entries[0].milestone_title == "Learn SQL"
    assert stored_user.goals[0].progress_entries[0].progress_percent == 25
    assert stored_user.interview_sessions[0].questions[0].result is not None

    stored_user.full_name = "Ada Byron"
    db_session.commit()
    assert db_session.get(User, stored_user.id).full_name == "Ada Byron"

    db_session.delete(stored_user)
    db_session.commit()
    assert db_session.scalar(select(User).where(User.email == "ada@example.com")) is None
    assert db_session.scalar(select(CareerRoadmap)) is None
    assert db_session.scalar(select(InterviewSession)) is None


def test_unique_email_constraint(db_session):
    db_session.add(User(email="unique@example.com", password_hash="one", full_name="First User"))
    db_session.commit()
    db_session.add(User(email="unique@example.com", password_hash="two", full_name="Second User"))
    try:
        db_session.commit()
    except IntegrityError:
        db_session.rollback()
    else:
        raise AssertionError("duplicate user email should fail")
