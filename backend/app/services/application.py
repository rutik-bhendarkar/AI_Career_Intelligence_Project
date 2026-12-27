"""Database-backed application use cases and adapters for recovered AI modules."""

from __future__ import annotations

import hashlib
import logging
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, TypeVar
from uuid import uuid4

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai.common.errors import AIServiceError, ArtifactLoadError, ConfigurationError, DependencyUnavailableError, InvalidInputError
from backend.app.core.errors import APIError
from backend.app.models import (
    CareerGoal, CareerHealth, CareerPrediction, CareerRoadmap, CareerSnapshot,
    CourseRecommendation, GoalProgress, InterviewQuestion, InterviewResult,
    InterviewSession, MentorConversation, Profile, Report, Resume, RoadmapProgress,
    SalaryPrediction, SkillGap, SkillHistory, User,
)
from backend.app.schemas import ProfileUpdate
from backend.app.schemas.api import (
    CareerPathRequest, CareerPredictRequest, CourseRecommendRequest, GoalCreateRequest,
    GoalProgressRequest, GoalUpdateRequest, InterviewEvaluateRequest, InterviewQuestionsRequest,
    JDMatchRequest, MentorChatRequest, RoadmapGenerateRequest, RoadmapProgressRequest,
    SalaryPredictRequest, SkillAnalyzeRequest,
)
from .ai_factory import ai_services

logger = logging.getLogger(__name__)
T = TypeVar("T")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class CareerApplicationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _ai(name: str) -> Any:
        return ai_services()[name]

    @staticmethod
    def _call_ai(operation: Callable[[], T]) -> T:
        try:
            return operation()
        except InvalidInputError as exc:
            raise APIError(422, "invalid_ai_input", str(exc)) from exc
        except (ArtifactLoadError, DependencyUnavailableError, ConfigurationError) as exc:
            logger.info("AI capability unavailable: %s", exc)
            raise APIError(503, "ai_capability_unavailable", str(exc)) from exc
        except NotImplementedError as exc:
            raise APIError(501, "feature_not_available", str(exc)) from exc
        except AIServiceError as exc:
            raise APIError(503, "ai_service_error", str(exc)) from exc

    @staticmethod
    def _raise_if_error(result: dict[str, Any]) -> dict[str, Any]:
        if "error" in result:
            raise APIError(422, "invalid_ai_input", str(result["error"]))
        return result

    def predict_career(self, user: User, payload: CareerPredictRequest) -> dict[str, Any]:
        result = self._call_ai(lambda: self._ai("career").predict_role_confidence(payload.text, payload.experience_years, payload.salary_lpa, payload.top_n))
        return self.save_career_prediction(user, payload, result)

    def save_career_prediction(self, user: User, payload: CareerPredictRequest, result: dict[str, Any]) -> dict[str, Any]:
        prediction = CareerPrediction(
            user=user, predicted_role=result["top_role"], confidence_score=result["top_score"] / 100,
            model_version="recovered-career-dnn", input_data=payload.model_dump(), prediction_data=result, generated_at=_now(),
        )
        self.db.add(prediction)
        self.db.flush()
        return {"prediction_id": prediction.id, **result}

    def career_history(self, user: User) -> list[CareerPrediction]:
        return list(self.db.scalars(select(CareerPrediction).where(CareerPrediction.user_id == user.id).order_by(desc(CareerPrediction.generated_at))))

    def analyze_skills(self, user: User, payload: SkillAnalyzeRequest) -> dict[str, Any]:
        result = self._raise_if_error(self._call_ai(lambda: self._ai("skills").analyze(payload.target_role, payload.skills)))
        recorded_at = _now()
        for skill in result["user_skills"]:
            self.db.add(SkillHistory(user=user, skill_name=skill, source="skill_analysis", recorded_at=recorded_at))
        priority_map = {3: "high", 2: "medium", 1: "low"}
        for gap in result["priority_missing_skills"]:
            self.db.add(SkillGap(user=user, skill_name=gap["missing_skill"], gap_score=float(gap["importance_weight"]), priority=priority_map.get(int(gap["importance_weight"]), "medium")))
        self.db.flush()
        return result

    def skill_history(self, user: User) -> list[SkillHistory]:
        return list(self.db.scalars(select(SkillHistory).where(SkillHistory.user_id == user.id).order_by(desc(SkillHistory.recorded_at))))

    def predict_salary(self, user: User, payload: SalaryPredictRequest) -> dict[str, Any]:
        result = self._call_ai(lambda: self._ai("salary").predict_salary(**payload.model_dump()))
        prediction = SalaryPrediction(user=user, target_role=payload.job_title, location=payload.company_location, predicted_median=result["predicted_salary_usd"], confidence_score=None, model_version=str(result.get("model_version") or "salary-historical-v1"), generated_at=_now())
        self.db.add(prediction)
        self.db.flush()
        return {"prediction_id": prediction.id, **result}

    def recommend_courses(self, user: User, payload: CourseRecommendRequest) -> list[dict[str, Any]]:
        rows = self._call_ai(lambda: self._ai("courses").recommend_courses(payload.target_role, payload.skills, payload.missing_skills, payload.desired_difficulty, payload.top_n))
        now = _now()
        for row in rows:
            self.db.add(CourseRecommendation(user=user, course_name=str(row["course_title"]), provider=str(row.get("course_organization") or "") or None, course_url=None, target_skill=(payload.missing_skills[0] if isinstance(payload.missing_skills, list) and payload.missing_skills else None), relevance_score=float(row.get("final_score", 0)), recommended_at=now))
        self.db.flush()
        return rows

    def course_history(self, user: User) -> list[CourseRecommendation]:
        return list(self.db.scalars(select(CourseRecommendation).where(CourseRecommendation.user_id == user.id).order_by(desc(CourseRecommendation.recommended_at))))

    def generate_roadmap(self, user: User, payload: RoadmapGenerateRequest) -> dict[str, Any]:
        milestones = self._call_ai(lambda: self._ai("roadmap").generate_roadmap(payload.target_role, payload.skills))
        if not milestones or "error" in milestones[0]:
            raise APIError(422, "invalid_ai_input", milestones[0].get("error", "Roadmap generation failed.") if milestones else "Roadmap generation failed.")
        roadmap = CareerRoadmap(user=user, target_role=payload.target_role, title=payload.title or f"{payload.target_role} roadmap", roadmap_data={"milestones": milestones})
        self.db.add(roadmap)
        self.db.flush()
        for milestone in milestones:
            self.db.add(RoadmapProgress(roadmap=roadmap, milestone_order=int(milestone["week"]), milestone_title=str(milestone["topic"]), notes=str(milestone.get("practice_task", ""))))
        self.db.flush()
        return {"roadmap_id": roadmap.id, "target_role": payload.target_role, "milestones": milestones}

    def roadmaps(self, user: User) -> list[dict[str, Any]]:
        roadmaps = list(self.db.scalars(select(CareerRoadmap).where(CareerRoadmap.user_id == user.id).order_by(desc(CareerRoadmap.created_at))))
        results: list[dict[str, Any]] = []
        for roadmap in roadmaps:
            progress_by_order = {entry.milestone_order: entry for entry in roadmap.progress_entries}
            roadmap_data = dict(roadmap.roadmap_data or {})
            milestones = []
            for milestone in roadmap_data.get("milestones", []):
                item = dict(milestone)
                entry = progress_by_order.get(int(item.get("week", 0)))
                if entry is not None:
                    item["status"] = "upcoming" if entry.status == "not_started" else entry.status
                    item["completion_percent"] = entry.completion_percent
                    item["completed_at"] = entry.completed_at
                else:
                    item["status"] = "upcoming"
                    item["completion_percent"] = 0
                milestones.append(item)
            roadmap_data["milestones"] = milestones
            results.append({
                "id": roadmap.id,
                "user_id": roadmap.user_id,
                "target_role": roadmap.target_role,
                "title": roadmap.title,
                "summary": roadmap.summary,
                "status": roadmap.status,
                "target_date": roadmap.target_date,
                "roadmap_data": roadmap_data,
                "created_at": roadmap.created_at,
                "updated_at": roadmap.updated_at,
            })
        return results

    def update_roadmap_progress(self, user: User, payload: RoadmapProgressRequest) -> RoadmapProgress:
        roadmap = self.db.scalar(select(CareerRoadmap).where(CareerRoadmap.id == payload.roadmap_id, CareerRoadmap.user_id == user.id))
        if roadmap is None:
            raise APIError(404, "roadmap_not_found", "Roadmap not found.")
        entry = self.db.scalar(select(RoadmapProgress).where(RoadmapProgress.roadmap_id == roadmap.id, RoadmapProgress.milestone_order == payload.milestone_order))
        if entry is None:
            raise APIError(404, "milestone_not_found", "Roadmap milestone not found.")
        entry.status, entry.completion_percent, entry.notes = payload.status, payload.completion_percent, payload.notes
        entry.completed_at = _now() if payload.completion_percent == 100 else None
        self.db.flush()
        return entry

    def career_path(self, payload: CareerPathRequest) -> dict[str, Any]:
        return self._raise_if_error(self._call_ai(lambda: self._ai("path").find_path(payload.start_role, payload.target_role)))

    def upload_resume(self, user: User, *, filename: str, content_type: str | None, content: bytes, max_bytes: int, temp_dir: str | None) -> dict[str, Any]:
        allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"}
        suffix = Path(filename).suffix.lower()
        allowed_suffixes = {".pdf", ".docx", ".txt"}
        if not filename or suffix not in allowed_suffixes or (content_type and content_type not in allowed_types):
            raise APIError(415, "unsupported_file", "Upload a PDF, DOCX, or TXT resume.")
        if not content:
            raise APIError(422, "empty_file", "The uploaded file is empty.")
        if len(content) > max_bytes:
            raise APIError(413, "file_too_large", f"Resume must not exceed {max_bytes} bytes.")
        content_hash = hashlib.sha256(content).hexdigest()
        existing = self.db.scalar(select(Resume).where(Resume.user_id == user.id, Resume.content_hash == content_hash))
        if existing is not None:
            return {"resume_id": existing.id, "parsed": existing.parsed_data or {}, "duplicate": True}
        directory = Path(temp_dir) if temp_dir else None
        if directory:
            directory.mkdir(parents=True, exist_ok=True)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", suffix=suffix, prefix="career_resume_", dir=directory, delete=False) as handle:
                handle.write(content)
                temp_path = Path(handle.name)
            parsed = self._call_ai(lambda: self._ai("resume_parser").parse(temp_path))
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    logger.warning("Could not remove temporary upload %s", temp_path)
        resume = Resume(user_id=user.id, original_filename=Path(filename).name, content_hash=content_hash, mime_type=content_type, parsed_text=parsed["raw_text"], parsed_data=parsed, processed_at=_now())
        try:
            with self.db.begin_nested():
                self.db.add(resume)
                self.db.flush()
        except IntegrityError:
            existing = self.db.scalar(select(Resume).where(Resume.user_id == user.id, Resume.content_hash == content_hash))
            if existing is None:
                raise
            return {"resume_id": existing.id, "parsed": existing.parsed_data or {}, "duplicate": True}
        return {"resume_id": resume.id, "parsed": parsed, "duplicate": False}

    def resume_history(self, user: User) -> list[Resume]:
        return list(self.db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(desc(Resume.created_at))))

    def _user_resume(self, user: User, resume_id: int) -> Resume:
        resume = self.db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
        if resume is None:
            raise APIError(404, "resume_not_found", "Resume not found.")
        return resume

    def analyze_resume(self, user: User, resume_id: int, target_role: str, job_description: str | None) -> dict[str, Any]:
        resume = self._user_resume(user, resume_id)
        return self._call_ai(lambda: self._ai("resume_analysis").ats_analyzer(resume.parsed_data or resume.parsed_text or "", target_role, job_description))

    def match_job_description(self, user: User, payload: JDMatchRequest) -> dict[str, Any]:
        resume = self._user_resume(user, payload.resume_id)
        return self._call_ai(lambda: self._ai("resume_analysis").job_description_matcher(resume.parsed_data or resume.parsed_text or "", payload.job_description, payload.target_role))

    def interview_questions(self, user: User, payload: InterviewQuestionsRequest) -> dict[str, Any]:
        pack = self._call_ai(lambda: self._ai("interview").build_interview_pack(payload.target_role, payload.skills))
        session = InterviewSession(user=user, target_role=payload.target_role, started_at=_now(), session_data=pack["bank"])
        self.db.add(session)
        self.db.flush()
        for order, item in enumerate(pack["questions"], start=1):
            self.db.add(InterviewQuestion(session=session, question_order=order, question_text=item["question"], category=item["category"], difficulty=item["difficulty"], expected_skills=[item["topic"]], reference_answer=item["expected_answer_hint"]))
        self.db.flush()
        question_rows = list(self.db.scalars(select(InterviewQuestion).where(InterviewQuestion.session_id == session.id).order_by(InterviewQuestion.question_order)))
        questions = [{"id": row.id, **item} for row, item in zip(question_rows, pack["questions"], strict=True)]
        return {"session_id": session.id, "bank": pack["bank"], "questions": questions}

    def evaluate_interview(self, user: User, payload: InterviewEvaluateRequest) -> dict[str, Any]:
        session = self.db.scalar(select(InterviewSession).where(InterviewSession.id == payload.session_id, InterviewSession.user_id == user.id))
        question = self.db.scalar(select(InterviewQuestion).where(InterviewQuestion.id == payload.question_id, InterviewQuestion.session_id == payload.session_id))
        if session is None or question is None:
            raise APIError(404, "interview_item_not_found", "Interview session or question not found.")
        evaluation = self._call_ai(lambda: self._ai("interview").evaluate_answer(question=question, answer=payload.answer_text))
        result = self.db.scalar(select(InterviewResult).where(InterviewResult.question_id == question.id))
        if result is None:
            result = InterviewResult(session=session, question=question)
            self.db.add(result)
        result.answer_text = payload.answer_text
        result.score = evaluation["score"]
        result.feedback = evaluation["feedback"]
        result.strengths = evaluation["strengths"]
        result.improvements = evaluation["improvements"]
        result.evaluated_at = _now()
        self.db.flush()
        scores = list(self.db.scalars(select(InterviewResult.score).where(InterviewResult.session_id == session.id)))
        evaluated_scores = [float(score) for score in scores if score is not None]
        question_count = self.db.scalar(select(InterviewQuestion.id).where(InterviewQuestion.session_id == session.id).order_by(InterviewQuestion.id.desc()).limit(1))
        session.overall_score = round(sum(evaluated_scores) / len(evaluated_scores), 2) if evaluated_scores else None
        if question_count is not None and len(evaluated_scores) >= self.db.query(InterviewQuestion).filter(InterviewQuestion.session_id == session.id).count():
            session.status = "completed"
            session.completed_at = _now()
        return {"result_id": result.id, "session_id": session.id, "question_id": question.id, **evaluation}

    def interview_history(self, user: User) -> list[InterviewSession]:
        return list(self.db.scalars(select(InterviewSession).where(InterviewSession.user_id == user.id).order_by(desc(InterviewSession.started_at))))

    def _snapshot_data(self, user: User, note: str | None = None) -> dict[str, Any]:
        latest_gap = self.db.scalar(select(SkillGap).where(SkillGap.user_id == user.id).order_by(desc(SkillGap.created_at)))
        latest_prediction = self.db.scalar(select(CareerPrediction).where(CareerPrediction.user_id == user.id).order_by(desc(CareerPrediction.generated_at)))
        readiness = max(0.0, min(100.0, 100.0 - (float(latest_gap.gap_score or 0) * 20))) if latest_gap else 0.0
        profile = user.profile
        fields = [profile.headline, profile.location, profile.current_role, profile.education_level] if profile else []
        completeness = round(sum(bool(value) for value in fields) / 4 * 100, 2)
        return {"readiness_score": readiness, "profile_completeness_score": completeness, "note": note, "latest_predicted_role": latest_prediction.predicted_role if latest_prediction else None}

    def create_snapshot(self, user: User, note: str | None) -> dict[str, Any]:
        data = self._snapshot_data(user, note)
        snapshot = CareerSnapshot(user=user, readiness_score=data["readiness_score"], profile_completeness_score=data["profile_completeness_score"], snapshot_data=data, captured_at=_now())
        self.db.add(snapshot)
        self.db.flush()
        health = CareerHealth(user=user, snapshot=snapshot, overall_score=round((data["readiness_score"] + data["profile_completeness_score"]) / 2, 2), skill_score=data["readiness_score"], readiness_score=data["readiness_score"], health_data=data, measured_at=_now())
        self.db.add(health)
        self.db.flush()
        return {"snapshot_id": snapshot.id, "health_id": health.id, **data}

    def snapshot_history(self, user: User) -> list[CareerSnapshot]:
        return list(self.db.scalars(select(CareerSnapshot).where(CareerSnapshot.user_id == user.id).order_by(desc(CareerSnapshot.captured_at))))

    def career_twin(self, user: User) -> dict[str, Any]:
        latest = self.db.scalar(select(CareerSnapshot).where(CareerSnapshot.user_id == user.id).order_by(desc(CareerSnapshot.captured_at)))
        return latest.snapshot_data if latest else self._snapshot_data(user)

    def create_goal(self, user: User, payload: GoalCreateRequest) -> CareerGoal:
        goal = CareerGoal(user=user, **payload.model_dump())
        self.db.add(goal); self.db.flush()
        return goal

    def goals(self, user: User) -> list[CareerGoal]:
        return list(self.db.scalars(select(CareerGoal).where(CareerGoal.user_id == user.id).order_by(desc(CareerGoal.created_at))))

    def update_goal(self, user: User, goal_id: int, payload: GoalUpdateRequest) -> CareerGoal:
        goal = self.db.scalar(select(CareerGoal).where(CareerGoal.id == goal_id, CareerGoal.user_id == user.id))
        if goal is None:
            raise APIError(404, "goal_not_found", "Goal not found.")
        for field, value in payload.model_dump(exclude_unset=True).items(): setattr(goal, field, value)
        self.db.flush(); return goal

    def add_goal_progress(self, user: User, goal_id: int, payload: GoalProgressRequest) -> GoalProgress:
        goal = self.db.scalar(select(CareerGoal).where(CareerGoal.id == goal_id, CareerGoal.user_id == user.id))
        if goal is None: raise APIError(404, "goal_not_found", "Goal not found.")
        progress = GoalProgress(goal=goal, **payload.model_dump(), recorded_at=_now())
        if payload.value is not None: goal.current_value = payload.value
        self.db.add(progress); self.db.flush(); return progress

    def career_health(self, user: User) -> dict[str, Any]:
        health = self.db.scalar(select(CareerHealth).where(CareerHealth.user_id == user.id).order_by(desc(CareerHealth.measured_at)))
        if health:
            return {"overall_score": health.overall_score, "skill_score": health.skill_score, "readiness_score": health.readiness_score, "measured_at": health.measured_at, "details": health.health_data}
        data = self._snapshot_data(user)
        return {"overall_score": round((data["readiness_score"] + data["profile_completeness_score"]) / 2, 2), "skill_score": data["readiness_score"], "readiness_score": data["readiness_score"], "details": data}

    def mentor_chat(self, user: User, payload: MentorChatRequest) -> dict[str, Any]:
        conversation_id = payload.conversation_id or str(uuid4())
        history = list(self.db.scalars(select(MentorConversation).where(MentorConversation.user_id == user.id, MentorConversation.conversation_id == conversation_id).order_by(MentorConversation.message_order)))
        reply = self._call_ai(lambda: self._ai("mentor").career_reply(payload.message, conversation_history=[{"role": row.role, "content": row.content} for row in history], target_role=payload.target_role or ""))
        next_order = len(history) + 1
        self.db.add_all([MentorConversation(user=user, conversation_id=conversation_id, message_order=next_order, role="user", content=payload.message, sent_at=_now()), MentorConversation(user=user, conversation_id=conversation_id, message_order=next_order + 1, role="assistant", content=reply, sent_at=_now())])
        self.db.flush()
        return {"conversation_id": conversation_id, "reply": reply}

    def mentor_history(self, user: User, conversation_id: str | None = None) -> list[MentorConversation]:
        query = select(MentorConversation).where(MentorConversation.user_id == user.id)
        if conversation_id: query = query.where(MentorConversation.conversation_id == conversation_id)
        return list(self.db.scalars(query.order_by(desc(MentorConversation.sent_at))))

    def reports(self, user: User) -> list[Report]:
        return list(self.db.scalars(select(Report).where(Report.user_id == user.id).order_by(desc(Report.generated_at))))
