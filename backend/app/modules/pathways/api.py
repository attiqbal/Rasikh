"""HTTP API of the learner pathways: each pupil's route through their class's standards, moving
on by mastery, with live progress, next steps and the materials for each step; the teacher's live
progress board, route changes and one-click individualised practice; and the skills record.

Staff see their classes; pupils their own; parents their own child, behind a setting. Anything
the caller may not see answers 404 (invariant 7). The clock is the server's (invariant 5).
Changes take an Idempotency-Key (invariant 6).
"""

from collections.abc import Callable
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep, get_loop
from app.modules.lessons.api import get_lessons
from app.modules.lessons.service import LessonsService
from app.modules.meetings.api import get_meetings
from app.modules.pathways.models import REASON_MAX
from app.modules.pathways.ports import (
    LessonMaterials,
    MeetingLiveLessons,
    SchoolsB3Directory,
    SinkEvidenceRecord,
    SqlRouteStandards,
)
from app.modules.pathways.service import PathwayService, adjustment_json
from app.modules.standards.service import SqlStandardsService

router = APIRouter(prefix="/api/v1/pathways", tags=["learner pathways"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
LoopDep = Annotated[loop.LearningLoopService, Depends(get_loop)]
LessonsDep = Annotated[LessonsService, Depends(get_lessons)]
SubjectQ = Annotated[str, Query(min_length=2, max_length=24, pattern="^[a-z_]+$")]


def get_pathways(db: Db, schools: SchoolsDep, lp: LoopDep,
                 lessons: LessonsDep) -> PathwayService:
    return PathwayService(db, SchoolsB3Directory(schools), lp,
                          SqlRouteStandards(SqlStandardsService(db)), SinkEvidenceRecord(),
                          LessonMaterials(lessons), MeetingLiveLessons(get_meetings(db, schools)))


Svc = Annotated[PathwayService, Depends(get_pathways)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (loop.NotFound, loop.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except loop.Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: SchoolsDep) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- pupils and parents ----------------------------------------------------------------------

@router.get("/classes/{class_id}/mine")
def my_pathway(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
               subject: SubjectQ = "arabic") -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.my_pathway(pupil, class_id, subject, clock()))


@router.get("/classes/{class_id}/mine/skills")
def my_skills(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.my_skills(pupil, class_id))


@router.get("/children/{pupil_id}/classes/{class_id}")
def child_pathway(pupil_id: UUID, class_id: UUID, who: Me, svc: Svc, clock: Clock,
                  subject: SubjectQ = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.child_pathway(who.user.id, pupil_id, class_id, subject, clock()))


@router.get("/children/{pupil_id}/classes/{class_id}/skills")
def child_skills(pupil_id: UUID, class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.child_skills(who.user.id, pupil_id, class_id))


# ---- teachers --------------------------------------------------------------------------------

@router.get("/classes/{class_id}")
def class_board(class_id: UUID, who: Me, svc: Svc, clock: Clock,
                subject: SubjectQ = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.class_view(who.user.id, class_id, subject, clock()))


@router.get("/classes/{class_id}/pupils/{pupil_id}")
def pupil_pathway(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc, clock: Clock,
                  subject: SubjectQ = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.pupil_pathway(who.user.id, class_id, pupil_id, subject, clock()))


@router.get("/classes/{class_id}/pupils/{pupil_id}/skills")
def pupil_skills(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.pupil_skills(who.user.id, class_id, pupil_id))


@router.get("/classes/{class_id}/pupils/{pupil_id}/changes")
def changes(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.history(who.user.id, class_id, pupil_id))


class AdjustIn(BaseModel):
    action: Literal["pin", "skip", "confirm", "clear"]
    reason: str | None = Field(default=None, max_length=REASON_MAX)


@router.put("/classes/{class_id}/pupils/{pupil_id}/steps/{standard_id}")
def adjust(class_id: UUID, pupil_id: UUID, standard_id: UUID, body: AdjustIn, who: Me,
           svc: Svc, clock: Clock, key: IdemKey) -> dict[str, Any]:
    return adjustment_json(_call(lambda: svc.adjust(
        who.user.id, class_id, pupil_id, standard_id, action=body.action, reason=body.reason,
        client_key=key, now=clock())))


@router.post("/classes/{class_id}/practice", status_code=201)
def send_practice(class_id: UUID, who: Me, svc: Svc, clock: Clock, key: IdemKey,
                  subject: SubjectQ = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.send_practice(who.user.id, class_id, subject, client_key=key,
                                           now=clock()))
