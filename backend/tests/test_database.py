from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from backend.app.core.database import create_engine_from_url, normalize_database_url
from backend.app.models import (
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
