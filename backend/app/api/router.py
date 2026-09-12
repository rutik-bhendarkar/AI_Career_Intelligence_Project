"""Thin API routes: input/dependency handling only; services own application work."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import text

from backend.app.api.deps import CurrentUser, DatabaseSession, bearer_scheme
from backend.app.api.serializers import serialize, user_response
from backend.app.core.config import Settings, get_settings
from backend.app.schemas.api import (
    CareerPathRequest, CareerPredictRequest, CourseRecommendRequest, GoalCreateRequest,
    GoalProgressRequest, GoalUpdateRequest, InterviewEvaluateRequest, InterviewQuestionsRequest,
    JDMatchRequest, LoginRequest, MentorChatRequest, ResumeAnalyzeRequest,
    RoadmapGenerateRequest, RoadmapProgressRequest, SalaryPredictRequest, SkillAnalyzeRequest, SnapshotRequest,
)
from backend.app.schemas.user import ProfileUpdate, UserCreate
from backend.app.services.application import CareerApplicationService
from backend.app.services.auth import AuthService

router = APIRouter(prefix="/api")


def app_service(db: DatabaseSession) -> CareerApplicationService: return CareerApplicationService(db)
Service = Annotated[CareerApplicationService, Depends(app_service)]


@router.get("/health", tags=["system"])
def health(db: DatabaseSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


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
def career_predict(payload: CareerPredictRequest, user: CurrentUser, service: Service): return service.predict_career(user, payload)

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
def courses_recommend(payload: CourseRecommendRequest, user: CurrentUser, service: Service): return service.recommend_courses(user, payload)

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
def resume_analyze(payload: ResumeAnalyzeRequest, user: CurrentUser, service: Service):
    return service.analyze_resume(user, payload.resume_id, payload.target_role, payload.job_description)

@router.get("/resume/history", tags=["resume"])
def resume_history(user: CurrentUser, service: Service): return serialize(service.resume_history(user))


@router.post("/jd/match", tags=["job-description"])
def jd_match(payload: JDMatchRequest, user: CurrentUser, service: Service): return service.match_job_description(user, payload)


@router.post("/interview/questions", tags=["interview"])
def interview_questions(payload: InterviewQuestionsRequest, user: CurrentUser, service: Service): return service.interview_questions(user, payload)

@router.post("/interview/evaluate", tags=["interview"])
def interview_evaluate(payload: InterviewEvaluateRequest, user: CurrentUser, service: Service): return service.evaluate_interview(user, payload)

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
def mentor_chat(payload: MentorChatRequest, user: CurrentUser, service: Service): return service.mentor_chat(user, payload)

@router.get("/mentor/history", tags=["mentor"])
def mentor_history(user: CurrentUser, service: Service, conversation_id: str | None = Query(default=None, max_length=36)): return serialize(service.mentor_history(user, conversation_id))


@router.get("/reports", tags=["reports"])
def reports(user: CurrentUser, service: Service): return serialize(service.reports(user))
