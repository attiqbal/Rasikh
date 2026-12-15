"""HTTP API of attendance (Rasikh 2031 B1). Refused with 422 `attendance_off` unless the school
switched attendance on; anything the caller may not see is 404 (invariant 7). The register is a
PUT of the day's marks, so repeating it is idempotent (invariant 6)."""

from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.attendance.service import (
    AttendanceService,
    MarkIn,
    NotFound,
    Refused,
    notice_json,
)
from app.modules.identity.service import IdentityService
from app.modules.learning_loop.api import Clock
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1/attendance", tags=["attendance"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]


def get_attendance(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]
                   ) -> AttendanceService:
    return AttendanceService(db, Schools(db, identity))


Svc = Annotated[AttendanceService, Depends(get_attendance)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, {"code": exc.code, "message": str(exc)}) from exc


@router.get("/schools/{org_id}/enabled")
def enabled(org_id: UUID, who: Me, svc: Svc) -> dict[str, bool]:
    actor = svc.schools.actor(who.user)
    if not actor.is_staff_of(org_id):
        raise HTTPException(404, "Not found")
    return {"enabled": svc.enabled(org_id)}


@router.get("/classes/{class_id}/days/{day}")
def register(class_id: UUID, day: date, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.register(actor, class_id, day))


class MarkBody(BaseModel):
    pupil_id: UUID
    status: Literal["present", "late", "absent", "excused"]
    reason: Literal["illness", "appointment", "family", "travel", "other"] | None = None


class RegisterIn(BaseModel):
    marks: list[MarkBody] = Field(max_length=200)


@router.put("/classes/{class_id}/days/{day}")
def take_register(class_id: UUID, day: date, body: RegisterIn, who: Me, svc: Svc,
                  clock: Clock) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    marks = [MarkIn(m.pupil_id, m.status, m.reason) for m in body.marks]
    now: datetime = clock()
    return _call(lambda: svc.take_register(actor, class_id, day, marks, now))


@router.get("/schools/{org_id}/notices")
def notices(org_id: UUID, who: Me, svc: Svc, all: bool = False) -> list[dict[str, Any]]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.notices(actor, org_id, open_only=not all))


class SentIn(BaseModel):
    channel: Literal["letter", "sms", "ministry_system", "app"]
    reference: str | None = Field(default=None, max_length=80)


@router.post("/notices/{notice_id}/sent")
def record_sent(notice_id: UUID, body: SentIn, who: Me, svc: Svc, clock: Clock
                ) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return notice_json(_call(lambda: svc.record_sent(actor, notice_id, channel=body.channel,
                                                     reference=body.reference, now=clock())))


@router.get("/children/{pupil_id}")
def child_days(pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.child_days(who.user.id, pupil_id))
