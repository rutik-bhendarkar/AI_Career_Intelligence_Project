"""Thin API routes: input/dependency handling only; services own application work."""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Annotated, Any, Callable

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.api.deps import CurrentUser, DatabaseSession, bearer_scheme
from backend.app.api.serializers import serialize, user_response
from backend.app.core.config import Settings, get_settings
from backend.app.core.database import check_db_connected
from backend.app.core.errors import APIError
from backend.app.schemas.api import (
    CareerPathRequest, CareerPredictRequest, CourseRecommendRequest, GoalCreateRequest,
    GoalProgressRequest, GoalUpdateRequest, InterviewEvaluateRequest, InterviewQuestionsRequest,
    JDMatchRequest, LoginRequest, MentorChatRequest, ResumeAnalyzeRequest,
    RoadmapGenerateRequest, RoadmapProgressRequest, SalaryPredictRequest, SkillAnalyzeRequest, SnapshotRequest,
)
from backend.app.schemas.user import ProfileUpdate, UserCreate
from backend.app.services.application import CareerApplicationService
from backend.app.services.ai_factory import check_ai_readiness, career_model_status, ai_services
from backend.app.services.auth import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")
_career_inference_lock = threading.Lock()


@router.get('/models/readiness', tags=['system'])
def model_readiness():
    model_state = career_model_status()
    if model_state != 'ready':
        message = 'Model initialization failed; check server logs and deployment resources.' if model_state == 'failed' else 'Career model is preparing.'
        return JSONResponse(status_code=503, content={'status': model_state, 'message': message}, headers={'Retry-After': '5'})
    return {'status': model_state}


def app_service(db: DatabaseSession) -> CareerApplicationService: return CareerApplicationService(db)
Service = Annotated[CareerApplicationService, Depends(app_service)]


async def _run_ai(operation: Callable[[], Any], *, timeout_seconds: float, operation_name: str) -> Any:
    """Run blocking AI/CPU work off the event loop with a bounded wait.

    Sync `def` routes already run in a worker thread, but concurrent slow AI
    calls can still exhaust the pool and stall Railway; an explicit timeout
    converts a hang into a structured 504 the frontend can surface instead of
    its generic 15s abort message.
    """
    try:
        return await asyncio.wait_for(run_in_threadpool(operation), timeout=timeout_seconds)
    except asyncio.TimeoutError as exc:
        logger.warning("AI operation timed out: %s (%.0fs)", operation_name, timeout_seconds)
        raise APIError(
            504,
            "ai_operation_timeout",
            f"{operation_name} is taking longer than expected. Please try again.",
        ) from exc


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness probe: answers even when MySQL is down.

    The ``database`` field reflects a quick, strictly bounded connectivity
    probe; the endpoint itself never depends on the database being initialized
    or reachable, so Railway can always see the application.
    """
    return {
        "status": "ok",
        "database": "connected" if check_db_connected() else "unavailable",
        "ml_models": "ready" if check_ai_readiness() else "unavailable",
    }


@router.post("/auth/register", status_code=status.HTTP_201_CREATED, tags=["auth"])
def register(payload: UserCreate, db: DatabaseSession, settings: Annotated[Settings, Depends(get_settings)]):
    user = AuthService(db, settings).register(payload)
    return user_response(user)


@router.post("/auth/login", tags=["auth"])
def login(payload: LoginRequest, db: DatabaseSession, settings: Annotated[Settings, Depends(get_settings)]):
    user, token = AuthService(db, settings).login(payload.email, payload.password)
    return {"access_token": token, "token_type": "bearer", "user": user_response(user)}


@router.get("/auth/me", tags=["auth"])
def me(user: CurrentUser): return user_response(user)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
def logout(
    user: CurrentUser,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> None:
    AuthService(db, settings).logout(user, credentials.credentials)


@router.put("/auth/profile", tags=["auth"])
def update_profile(payload: ProfileUpdate, user: CurrentUser, db: DatabaseSession, settings: Annotated[Settings, Depends(get_settings)]):
    return serialize(AuthService(db, settings).update_profile(user, payload))


@router.post("/career/predict", tags=["career"])
async def career_predict(payload: CareerPredictRequest, user: CurrentUser, service: Service):
    if career_model_status() != 'ready':
        return model_readiness()
    def infer():
        if not _career_inference_lock.acquire(blocking=False):
            raise APIError(503, 'model_busy', 'The career model is busy. Please try again shortly.')
        try:
            return service._call_ai(lambda: ai_services()['career'].predict_role_confidence(payload.text, payload.experience_years, payload.salary_lpa, payload.top_n))
        finally:
            _career_inference_lock.release()
    # Only pure inference runs in the timed worker; persistence occurs after it
    # returns, so an abandoned thread never uses the request's DB session.
    result = await _run_ai(infer, timeout_seconds=55, operation_name="Career prediction")
    return service.save_career_prediction(user, payload, result)

@router.get("/career/history", tags=["career"])
def career_history(user: CurrentUser, service: Service): return serialize(service.career_history(user))

@router.post("/career/path", tags=["career"])
def career_path(payload: CareerPathRequest, _: CurrentUser, service: Service): return service.career_path(payload)


@router.post("/skills/analyze", tags=["skills"])
def skills_analyze(payload: SkillAnalyzeRequest, user: CurrentUser, service: Service): return service.analyze_skills(user, payload)

@router.get("/skills/history", tags=["skills"])
def skills_history(user: CurrentUser, service: Service): return serialize(service.skill_history(user))


@router.post("/salary/predict", tags=["salary"])
def salary_predict(payload: SalaryPredictRequest, user: CurrentUser, service: Service): return service.predict_salary(user, payload)


@router.post("/courses/recommend", tags=["learning"])
async def courses_recommend(payload: CourseRecommendRequest, user: CurrentUser, service: Service):
    # SBERT course-ranking; first call also encodes the whole course catalog.
    return await _run_ai(lambda: service.recommend_courses(user, payload), timeout_seconds=55, operation_name="Course recommendation")

@router.get("/courses/recommendations", tags=["learning"])
def courses_history(user: CurrentUser, service: Service): return serialize(service.course_history(user))


@router.post("/roadmap/generate", tags=["roadmap"])
def roadmap_generate(payload: RoadmapGenerateRequest, user: CurrentUser, service: Service): return service.generate_roadmap(user, payload)

@router.get("/roadmap", tags=["roadmap"])
def roadmap_list(user: CurrentUser, service: Service): return service.roadmaps(user)

@router.put("/roadmap/progress", tags=["roadmap"])
def roadmap_progress(payload: RoadmapProgressRequest, user: CurrentUser, service: Service): return serialize(service.update_roadmap_progress(user, payload))


@router.post("/resume/upload", tags=["resume"])
async def resume_upload(user: CurrentUser, service: Service, settings: Annotated[Settings, Depends(get_settings)], file: UploadFile = File(...)):
    content = await file.read(settings.upload_max_bytes + 1)
    return service.upload_resume(user, filename=file.filename or "", content_type=file.content_type, content=content, max_bytes=settings.upload_max_bytes, temp_dir=settings.temp_upload_dir)

@router.post("/resume/analyze", tags=["resume"])
async def resume_analyze(payload: ResumeAnalyzeRequest, user: CurrentUser, service: Service):
    # SBERT semantic similarity between resume text and role keywords.
    return await _run_ai(lambda: service.analyze_resume(user, payload.resume_id, payload.target_role, payload.job_description), timeout_seconds=55, operation_name="Resume analysis")

@router.get("/resume/history", tags=["resume"])
def resume_history(user: CurrentUser, service: Service): return serialize(service.resume_history(user))


@router.post("/jd/match", tags=["job-description"])
async def jd_match(payload: JDMatchRequest, user: CurrentUser, service: Service):
    # SBERT resume-vs-JD semantic match.
    return await _run_ai(lambda: service.match_job_description(user, payload), timeout_seconds=55, operation_name="Job description match")


@router.post("/interview/questions", tags=["interview"])
async def interview_questions(payload: InterviewQuestionsRequest, user: CurrentUser, service: Service):
    # Local question-bank computation; Gemini is used only in auto mode.
    return await _run_ai(lambda: service.interview_questions(user, payload), timeout_seconds=55, operation_name="Interview question generation")


@router.post("/interview/evaluate", tags=["interview"])
async def interview_evaluate(payload: InterviewEvaluateRequest, user: CurrentUser, service: Service):
    # Pure local scoring; must never wait on an external API.
    return await _run_ai(lambda: service.evaluate_interview(user, payload), timeout_seconds=30, operation_name="Interview evaluation")

@router.get("/interview/history", tags=["interview"])
def interview_history(user: CurrentUser, service: Service): return serialize(service.interview_history(user))


@router.get("/career-twin", tags=["career-twin"])
def career_twin(user: CurrentUser, service: Service): return service.career_twin(user)

@router.post("/career-twin/snapshot", tags=["career-twin"])
def career_twin_snapshot(payload: SnapshotRequest, user: CurrentUser, service: Service): return service.create_snapshot(user, payload.note)

@router.get("/career-twin/history", tags=["career-twin"])
def career_twin_history(user: CurrentUser, service: Service): return serialize(service.snapshot_history(user))


@router.post("/goals", status_code=status.HTTP_201_CREATED, tags=["goals"])
def goal_create(payload: GoalCreateRequest, user: CurrentUser, service: Service): return serialize(service.create_goal(user, payload))

@router.get("/goals", tags=["goals"])
def goal_list(user: CurrentUser, service: Service): return serialize(service.goals(user))

@router.put("/goals/{goal_id}", tags=["goals"])
def goal_update(goal_id: int, payload: GoalUpdateRequest, user: CurrentUser, service: Service): return serialize(service.update_goal(user, goal_id, payload))

@router.post("/goals/{goal_id}/progress", status_code=status.HTTP_201_CREATED, tags=["goals"])
def goal_progress(goal_id: int, payload: GoalProgressRequest, user: CurrentUser, service: Service): return serialize(service.add_goal_progress(user, goal_id, payload))


@router.get("/career-health", tags=["career-health"])
def career_health(user: CurrentUser, service: Service): return service.career_health(user)


@router.post("/mentor/chat", tags=["mentor"])
async def mentor_chat(payload: MentorChatRequest, user: CurrentUser, service: Service):
    # External Gemini call; must stay bounded so the client gets a real error.
    return await _run_ai(lambda: service.mentor_chat(user, payload), timeout_seconds=100, operation_name="Mentor reply")

@router.get("/mentor/history", tags=["mentor"])
def mentor_history(user: CurrentUser, service: Service, conversation_id: str | None = Query(default=None, max_length=36)): return serialize(service.mentor_history(user, conversation_id))


@router.get("/reports", tags=["reports"])
def reports(user: CurrentUser, service: Service): return serialize(service.reports(user))
