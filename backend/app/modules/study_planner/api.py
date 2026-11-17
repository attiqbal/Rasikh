"""HTTP API of study_planner: browse plans, enrol, read today's tasks, tick tasks off."""

from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.modules.identity import service as identity_service
from app.modules.identity.service import IdentityService
from app.modules.study_planner import service as sp
from app.modules.study_planner.service import PlannerService

router = APIRouter(prefix="/api/v1", tags=["study plans"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Tz = Annotated[str, Query(max_length=64)]
TaskKey = Annotated[str, Path(pattern=r"^d\d{3}-\d{1,2}$")]
# The course a plan belongs to; the SAT unless the page says otherwise.
Exam = Annotated[str, Query(max_length=16, pattern=r"^[a-z0-9-]+$")]


def get_planner(db: Annotated[Session, Depends(get_db)],
                identity: Annotated[IdentityService, Depends(get_identity)],
                settings: Annotated[Settings, Depends(get_settings)]) -> PlannerService:
    return PlannerService(db, identity, settings)


Planner = Annotated[PlannerService, Depends(get_planner)]


def _today(tz: str) -> date:
    """The student's local date, from server time (invariant 5) and their time zone."""
    try:
        return datetime.now(ZoneInfo(tz)).date()
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(422, "Unknown time zone.") from exc


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, (identity_service.NotFound, sp.NotFound)):
        return HTTPException(404, "Not found")
    if isinstance(exc, sp.ConsentRequired):
        return HTTPException(403, "A guardian must confirm consent before starting a plan.")
    if isinstance(exc, sp.NotEntitled):
        return HTTPException(402, "Study plans are a paid package. The videos, practice and "
                                  "mocks stay free.")
    if isinstance(exc, sp.BadRequest):
        return HTTPException(409, str(exc))
    raise exc


class EnrollIn(BaseModel):
    plan_id: str
    exam: str = Field(default="sat", max_length=16, pattern=r"^[a-z0-9-]+$")
    start_date: date | None = None
    test_date: date | None = None


class MarkIn(BaseModel):
    done: bool


@router.get("/study-plans")
def list_plans(who: Me, planner: Planner, exam: Exam = "sat") -> dict[str, Any]:
    try:
        return planner.catalogue(exam)
    except sp.NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/study-plans/{plan_id}")
def preview_plan(plan_id: str, who: Me, planner: Planner, exam: Exam = "sat") -> dict[str, Any]:
    try:
        return planner.preview(plan_id, exam)
    except sp.NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/students/{student_id}/study-plan")
def plan_state(student_id: UUID, who: Me, planner: Planner, tz: Tz = "UTC",
               exam: Exam = "sat") -> dict[str, Any]:
    try:
        return planner.state(who.user, student_id, _today(tz), exam)
    except (identity_service.NotFound, sp.NotFound) as exc:
        raise _errors(exc) from exc


@router.post("/students/{student_id}/study-plan", status_code=201)
def enroll(student_id: UUID, body: EnrollIn, response: Response, who: Me, planner: Planner,
           tz: Tz = "UTC") -> dict[str, Any]:
    """Starting the plan you are already on returns it unchanged with 200 (invariant 6)."""
    try:
        state, created = planner.enroll(who.user, student_id, body.plan_id, body.start_date,
                                        body.test_date, _today(tz), body.exam)
    except (identity_service.NotFound, sp.NotFound, sp.ConsentRequired, sp.NotEntitled,
            sp.BadRequest) as exc:
        raise _errors(exc) from exc
    if not created:
        response.status_code = 200
    return state


@router.post("/students/{student_id}/study-plan/end")
def end_plan(student_id: UUID, who: Me, planner: Planner, tz: Tz = "UTC",
             exam: Exam = "sat") -> dict[str, Any]:
    try:
        return planner.end(who.user, student_id, _today(tz), exam)
    except (identity_service.NotFound, sp.NotFound) as exc:
        raise _errors(exc) from exc


@router.get("/students/{student_id}/study-plan/weeks/{week}")
def plan_week(student_id: UUID, week: int, who: Me, planner: Planner,
              exam: Exam = "sat") -> dict[str, Any]:
    try:
        return planner.week(who.user, student_id, week, exam)
    except (identity_service.NotFound, sp.NotFound) as exc:
        raise _errors(exc) from exc


@router.put("/students/{student_id}/study-plan/tasks/{task_key}")
def mark_task(student_id: UUID, task_key: TaskKey, body: MarkIn, who: Me,
              planner: Planner, exam: Exam = "sat") -> dict[str, Any]:
    """Set a task's done flag. Sending the same value twice changes nothing (invariant 6)."""
    try:
        return planner.mark(who.user, student_id, task_key, body.done, exam)
    except (identity_service.NotFound, sp.NotFound) as exc:
        raise _errors(exc) from exc
