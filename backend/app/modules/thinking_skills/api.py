"""HTTP API of thinking skills (Rasikh WS12).

Pupils sign in through WS3 and see only their own reflections, calibration message and recall
warm-up. Staff see their own classes. Parents see their own child's reflection choices, only when
a setting allows it. Anything the caller may not see answers 404 (invariant 7). The clock is the
server's (invariant 5). Creating calls take an Idempotency-Key (invariant 6).
"""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep, get_loop
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService
from app.modules.thinking_skills.models import NOTE_MAX, TEACHER_NOTE_MAX
from app.modules.thinking_skills.service import (
    ThinkingService,
    reflection_json,
    routine_session_json,
)

router = APIRouter(prefix="/api/v1/thinking", tags=["thinking skills"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
LoopDep = Annotated[loop.LearningLoopService, Depends(get_loop)]


def get_thinking(db: Db, schools: SchoolsDep, lp: LoopDep) -> ThinkingService:
    return ThinkingService(db, SchoolsProfileDirectory(schools), lp, SqlStandardsService(db))


Svc = Annotated[ThinkingService, Depends(get_thinking)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (loop.NotFound, loop.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except loop.Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- the framework (anyone signed in) -------------------------------------------------------

@router.get("/framework")
def framework(who: Me, svc: Svc, grade: Annotated[int, Query(ge=0, le=12)]) -> dict[str, Any]:
    return svc.framework_for(grade)


# ---- pupil ----------------------------------------------------------------------------------

@router.get("/classes/{class_id}/me")
def my_thinking(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
                clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    now = clock()
    return _call(lambda: {"prompts": svc.prompts(pupil, class_id, now),
                          **svc.my_thinking(pupil, class_id, now)})


@router.get("/classes/{class_id}/me/reflections")
def my_reflections(class_id: UUID, who: Me, svc: Svc,
                   schools: SchoolsDep) -> list[dict[str, Any]]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.my_reflections(pupil, class_id))


class PlanIn(BaseModel):
    goal: str = Field(min_length=2, max_length=24)
    strategy: str = Field(min_length=2, max_length=24)
    note: str | None = Field(default=None, max_length=NOTE_MAX)


@router.post("/classes/{class_id}/me/plans", status_code=201)
def plan(class_id: UUID, body: PlanIn, who: Me, svc: Svc, schools: SchoolsDep,
         key: IdemKey) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    row = _call(lambda: svc.plan(pupil, class_id, goal=body.goal, strategy=body.strategy,
                                 client_key=key, note=body.note))
    return reflection_json(row, with_note=True)


class ReviewIn(BaseModel):
    outcome: str = Field(min_length=2, max_length=12)
    next: str | None = Field(default=None, max_length=24)
    note: str | None = Field(default=None, max_length=NOTE_MAX)


@router.post("/classes/{class_id}/me/plans/{plan_id}/review", status_code=201)
def review(class_id: UUID, plan_id: UUID, body: ReviewIn, who: Me, svc: Svc,
           schools: SchoolsDep, key: IdemKey) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    row = _call(lambda: svc.review(pupil, class_id, plan_id, outcome=body.outcome,
                                   next_step=body.next, client_key=key, note=body.note))
    return reflection_json(row, with_note=True)


# ---- parent ---------------------------------------------------------------------------------

@router.get("/classes/{class_id}/pupils/{pupil_id}/reflections")
def child_reflections(class_id: UUID, pupil_id: UUID, who: Me,
                      svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.child_reflections(who.user.id, class_id, pupil_id))


# ---- staff ----------------------------------------------------------------------------------

@router.get("/classes/{class_id}/reflections")
def class_reflections(class_id: UUID, who: Me, svc: Svc, clock: Clock,
                      days: Annotated[int, Query(ge=1, le=120)] = 28) -> dict[str, Any]:
    return _call(lambda: svc.class_reflections(who.user.id, class_id, clock(), days))


@router.get("/classes/{class_id}/routines/suggested")
def suggested_routines(class_id: UUID, who: Me, svc: Svc,
                       standard_id: UUID | None = None) -> dict[str, Any]:
    return _call(lambda: svc.suggest_routines(who.user.id, class_id, standard_id))


@router.get("/classes/{class_id}/routines")
def class_routines(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.class_routines(who.user.id, class_id))


class RoutineIn(BaseModel):
    routine: str = Field(min_length=2, max_length=32)
    planned_for: date
    standard_id: UUID | None = None


@router.post("/classes/{class_id}/routines", status_code=201)
def plan_routine(class_id: UUID, body: RoutineIn, who: Me, svc: Svc,
                 key: IdemKey) -> dict[str, Any]:
    row = _call(lambda: svc.plan_routine(who.user.id, class_id, routine=body.routine,
                                         planned_for=body.planned_for, client_key=key,
                                         standard_id=body.standard_id))
    return routine_session_json(row)


class CloseIn(BaseModel):
    status: Literal["done", "skipped"]
    teacher_note: str | None = Field(default=None, max_length=TEACHER_NOTE_MAX)


@router.post("/classes/{class_id}/routines/{session_id}/close")
def close_routine(class_id: UUID, session_id: UUID, body: CloseIn, who: Me, svc: Svc,
                  clock: Clock) -> dict[str, Any]:
    row = _call(lambda: svc.close_routine(who.user.id, class_id, session_id,
                                          status=body.status, now=clock(),
                                          teacher_note=body.teacher_note))
    return routine_session_json(row)
