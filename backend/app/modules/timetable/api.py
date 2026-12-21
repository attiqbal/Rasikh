"""HTTP API of the timetable (Rasikh 2031 B1).

Anything the caller may not see answers 404 (invariant 7). Creating calls take an
Idempotency-Key (invariant 6); a rule broken answers 422 with a stable `code`, and a clash 409
with `code` clash_class, clash_teacher or clash_room.
"""

from collections.abc import Callable
from datetime import date, time
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.core import idempotency
from app.modules.identity.service import IdentityService
from app.modules.schools.service import Schools
from app.modules.timetable.service import (
    Clash,
    NotFound,
    PeriodIn,
    Refused,
    TimetableService,
    current_year,
    import_json,
    period_json,
    subject_json,
)

router = APIRouter(prefix="/api/v1/timetable", tags=["timetable"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Idem = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)]
Year = Annotated[str | None, Query(pattern=r"^\d{4}-\d{4}$")]


def get_timetable(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]
                  ) -> TimetableService:
    return TimetableService(db, Schools(db, identity))


Svc = Annotated[TimetableService, Depends(get_timetable)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Clash as exc:
        raise HTTPException(409, {"code": exc.code, "message": str(exc)}) from exc
    except Refused as exc:
        raise HTTPException(422, {"code": exc.code, "message": str(exc)}) from exc


def _once(db: Session, who: Principal, key: str, path: str, body: Any,
          action: Callable[[], dict[str, Any]], response: Response) -> dict[str, Any]:
    try:
        code, payload = idempotency.run_once(db, who.user.id, key, "POST", path, body,
                                             lambda: (201, action()))
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request."
                            ) from exc
    response.status_code = code
    return payload


def _year(year: str | None) -> str:
    return year or current_year(date.today())


# ---- subjects --------------------------------------------------------------------------------

@router.get("/schools/{org_id}/subjects")
def subjects(org_id: UUID, who: Me, svc: Svc, archived: bool = False) -> list[dict[str, Any]]:
    actor = svc.schools.actor(who.user)
    return [subject_json(s) for s in
            _call(lambda: svc.subjects(actor, org_id, include_archived=archived))]


class SubjectIn(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    name_ar: str | None = Field(default=None, max_length=80)
    standards_subject: str | None = Field(default=None, max_length=24)


@router.post("/schools/{org_id}/subjects", status_code=201)
def add_subject(org_id: UUID, body: SubjectIn, who: Me, svc: Svc, db: Db, key: Idem,
                response: Response) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _once(db, who, key, f"/timetable/schools/{org_id}/subjects", body.model_dump(),
                 lambda: subject_json(_call(lambda: svc.add_subject(
                     actor, org_id, code=body.code, name=body.name, name_ar=body.name_ar,
                     standards_subject=body.standards_subject))), response)


@router.post("/schools/{org_id}/subjects/standard")
def add_standard_subjects(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    """Adds Rasikh's standards subjects; repeating it changes nothing (idempotent)."""
    actor = svc.schools.actor(who.user)
    return [subject_json(s) for s in _call(lambda: svc.add_standard_subjects(actor, org_id))]


@router.post("/subjects/{subject_id}/archive")
def archive_subject(subject_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return subject_json(_call(lambda: svc.archive_subject(actor, subject_id)))


# ---- allocations -----------------------------------------------------------------------------

@router.get("/classes/{class_id}/allocations")
def allocations(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.allocations(actor, class_id))


class AllocationIn(BaseModel):
    subject_id: UUID
    teacher_email: str = Field(min_length=3, max_length=254)
    periods_per_week: int = Field(ge=0, le=40)


@router.post("/classes/{class_id}/allocations", status_code=201)
def allocate(class_id: UUID, body: AllocationIn, who: Me, svc: Svc, db: Db, key: Idem,
             response: Response) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)

    def run() -> dict[str, Any]:
        _call(lambda: svc.allocate(actor, class_id, subject_id=body.subject_id,
                                   teacher_email=body.teacher_email,
                                   periods_per_week=body.periods_per_week))
        return {"allocations": svc.allocations(svc.schools.actor(who.user), class_id)}

    return _once(db, who, key, f"/timetable/classes/{class_id}/allocations",
                 body.model_dump(mode="json"), run, response)


@router.post("/allocations/{allocation_id}/end", status_code=204)
def end_allocation(allocation_id: UUID, who: Me, svc: Svc) -> None:
    actor = svc.schools.actor(who.user)
    _call(lambda: svc.end_allocation(actor, allocation_id))


# ---- periods ---------------------------------------------------------------------------------

@router.get("/schools/{org_id}/periods")
def periods(org_id: UUID, who: Me, svc: Svc, year: Year = None) -> list[dict[str, Any]]:
    actor = svc.schools.actor(who.user)
    return [period_json(p) for p in _call(lambda: svc.periods(actor, org_id, _year(year)))]


class PeriodBody(BaseModel):
    weekday: int = Field(ge=1, le=7)
    seq: int = Field(ge=1, le=20)
    label: str = Field(min_length=1, max_length=40)
    starts_at: time
    ends_at: time
    kind: Literal["lesson", "break"] = "lesson"


class PeriodsIn(BaseModel):
    periods: list[PeriodBody] = Field(max_length=140)


@router.put("/schools/{org_id}/periods")
def set_periods(org_id: UUID, body: PeriodsIn, who: Me, svc: Svc,
                year: Year = None) -> list[dict[str, Any]]:
    """Replaces the bell schedule (a PUT of the whole list, so repeating it is idempotent)."""
    actor = svc.schools.actor(who.user)
    items = [PeriodIn(p.weekday, p.seq, p.label, p.starts_at, p.ends_at, p.kind)
             for p in body.periods]
    return [period_json(p) for p in
            _call(lambda: svc.set_periods(actor, org_id, _year(year), items))]


# ---- the timetable ---------------------------------------------------------------------------

@router.get("/schools/{org_id}")
def school_timetable(org_id: UUID, who: Me, svc: Svc, year: Year = None) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.school_timetable(actor, org_id, _year(year)))


class SlotIn(BaseModel):
    allocation_id: UUID
    period_id: UUID
    week: Literal["all", "A", "B"] = "all"
    room: str | None = Field(default=None, max_length=40)


@router.post("/schools/{org_id}/lessons", status_code=201)
def add_lesson(org_id: UUID, body: SlotIn, who: Me, svc: Svc, db: Db, key: Idem,
               response: Response) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)

    def run() -> dict[str, Any]:
        row = _call(lambda: svc.add_slot(actor, org_id, allocation_id=body.allocation_id,
                                         period_id=body.period_id, week=body.week,
                                         room=body.room))
        return {"id": str(row.id)}

    return _once(db, who, key, f"/timetable/schools/{org_id}/lessons",
                 body.model_dump(mode="json"), run, response)


class MoveIn(BaseModel):
    period_id: UUID
    week: Literal["all", "A", "B"] | None = None


@router.post("/lessons/{slot_id}/move")
def move_lesson(slot_id: UUID, body: MoveIn, who: Me, svc: Svc) -> dict[str, Any]:
    """Moves a placed lesson to another period. Repeating the move changes nothing."""
    actor = svc.schools.actor(who.user)
    row = _call(lambda: svc.move_slot(actor, slot_id, period_id=body.period_id, week=body.week))
    return {"id": str(row.id), "period_id": str(row.period_id), "week": row.week}


@router.delete("/lessons/{slot_id}", status_code=204)
def remove_lesson(slot_id: UUID, who: Me, svc: Svc) -> None:
    actor = svc.schools.actor(who.user)
    _call(lambda: svc.remove_slot(actor, slot_id))


class SolveIn(BaseModel):
    apply: bool = False


@router.post("/schools/{org_id}/solve")
def solve(org_id: UUID, body: SolveIn, who: Me, svc: Svc, year: Year = None) -> dict[str, Any]:
    """Preview or apply the solver. Applying twice adds nothing the second time."""
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.solve(actor, org_id, _year(year), apply=body.apply))


@router.get("/schools/{org_id}/minutes")
def minutes_report(org_id: UUID, who: Me, svc: Svc, year: Year = None) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.minutes_report(actor, org_id, _year(year)))


@router.get("/classes/{class_id}")
def class_timetable(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.class_timetable(who.user.id, actor, class_id))


@router.get("/classes/{class_id}/overview")
def class_overview(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.class_overview(actor, class_id))


@router.get("/me")
def my_week(who: Me, svc: Svc, year: Year = None) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _call(lambda: svc.my_week(who.user.id, actor, _year(year)))


@router.get("/children/{pupil_id}")
def child_week(pupil_id: UUID, who: Me, svc: Svc, year: Year = None) -> dict[str, Any]:
    return _call(lambda: svc.child_week(who.user.id, pupil_id, _year(year)))


# ---- staff CSV import ------------------------------------------------------------------------

class ImportIn(BaseModel):
    csv: str = Field(min_length=1, max_length=512_000)
    apply: bool = False


@router.post("/schools/{org_id}/staff-imports", status_code=201)
def import_staff(org_id: UUID, body: ImportIn, who: Me, svc: Svc, db: Db, key: Idem,
                 response: Response) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    return _once(db, who, key, f"/timetable/schools/{org_id}/staff-imports", body.model_dump(),
                 lambda: import_json(_call(lambda: svc.import_staff(
                     actor, org_id, body.csv, apply=body.apply))), response)


@router.get("/schools/{org_id}/staff-imports")
def staff_imports(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    actor = svc.schools.actor(who.user)
    return [import_json(r) for r in _call(lambda: svc.imports(actor, org_id))]
