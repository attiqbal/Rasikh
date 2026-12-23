"""HTTP API of the learning loop (Rasikh WS4).

Staff (authority admins, school admins and leaders, teachers) are identity users with WS3
memberships. Pupils sign in through WS3 (`/api/v1/schools/pupil-sign-in`); each request maps
the signed-in user to their pupil row. Anything the caller may not see answers 404, so ids cannot
be probed (invariant 7). The clock is the server's (invariant 5). Creating calls take an
Idempotency-Key, which the service uses as the client key (invariant 6).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.identity.service import IdentityService
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.models import Assignment, Sitting, Window
from app.modules.learning_loop.ports import SchoolsDirectory, StandardsItems
from app.modules.learning_loop.tracks import Track
from app.modules.learning_loop.windows import WindowKind
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService
from app.modules.standards.subjects import LoopSubject
from app.modules.tenancy.scopes import Level

Subject = LoopSubject

router = APIRouter(prefix="/api/v1/loop", tags=["learning loop"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_clock() -> Callable[[], datetime]:
    """Server time. Tests override this dependency; clients never set the clock."""
    return lambda: datetime.now(UTC)


Clock = Annotated[Callable[[], datetime], Depends(get_clock)]


def get_schools(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]) -> Schools:
    return Schools(db, identity)


SchoolsDep = Annotated[Schools, Depends(get_schools)]


def get_loop(db: Db, schools: SchoolsDep) -> loop.LearningLoopService:
    return loop.LearningLoopService(db, SchoolsDirectory(schools), schools.store,
                                    StandardsItems(SqlStandardsService(db)))


Svc = Annotated[loop.LearningLoopService, Depends(get_loop)]


def _http(exc: Exception) -> HTTPException:
    if isinstance(exc, (loop.NotFound, loop.Forbidden)):
        return HTTPException(404, "Not found")
    if isinstance(exc, loop.SessionEnded):
        return HTTPException(409, str(exc))
    if isinstance(exc, loop.NoQuestions):
        return HTTPException(422, {"error": "no_questions", "message": str(exc)})
    if isinstance(exc, loop.Refused):
        return HTTPException(422, str(exc))
    raise exc


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (loop.NotFound, loop.Forbidden, loop.Refused) as exc:
        raise _http(exc) from exc


def _pupil(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


def _window(w: Window) -> dict[str, Any]:
    return {"id": str(w.id), "kind": w.kind, "subject": w.subject, "grade": w.grade,
            "level": Level(w.scope_level).name.lower(), "scope_id": str(w.scope_id),
            "opens_at": w.opens_at.isoformat(), "closes_at": w.closes_at.isoformat(),
            "supervised": w.supervised, "locked": w.locked,
            "measurement_profile": w.measurement_profile}


def _assignment(a: Assignment) -> dict[str, Any]:
    return {"id": str(a.id), "class_id": str(a.class_id), "kind": a.kind,
            "window_id": str(a.window_id) if a.window_id else None,
            "opens_at": a.opens_at.isoformat(), "closes_at": a.closes_at.isoformat(),
            "notify_at": a.notify_at.isoformat(), "detail": a.detail}


def _sitting(s: Sitting) -> dict[str, Any]:
    return {"id": str(s.id), "kind": s.kind, "status": s.status, "tier": s.tier,
            "items": sum(1 for it in s.items if "out" not in it)}


# ---- staff: windows, anchors, assignments --------------------------------------------------

class WindowIn(BaseModel):
    level: Literal["nation", "region", "school"]
    scope_id: UUID
    kind: Literal["diagnostic", "recheck", "check_in"]
    subject: Subject = "arabic"
    grade: int = Field(ge=0, le=12)
    opens_at: datetime
    closes_at: datetime
    supervised: bool = True
    locked: bool = False
    form_set_key: str = Field(min_length=3, max_length=64)


@router.post("/windows", status_code=201)
def create_window(body: WindowIn, who: Me, svc: Svc, key: IdemKey) -> dict[str, Any]:
    w = _call(lambda: svc.create_window(
        who.user.id, level=Level[body.level.upper()], scope_id=body.scope_id,
        kind=WindowKind(body.kind), subject=body.subject, grade=body.grade,
        opens_at=body.opens_at, closes_at=body.closes_at, supervised=body.supervised,
        locked=body.locked, form_set_key=body.form_set_key, client_key=key))
    return _window(w)


@router.delete("/windows/{window_id}", status_code=204)
def delete_window(window_id: UUID, level: Literal["nation", "region", "school"],
                  scope_id: UUID, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.delete_window(who.user.id, window_id, Level[level.upper()], scope_id,
                                    clock()))


@router.get("/start-subject")
def start_subject(who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, str | None]:
    own = schools.pupil_of(who.user.id)
    pupils = [own.id] if own else [p.id for p in schools.children_of(who.user.id)]
    return {"subject": svc.start_subject(who.user.id, pupils)
            or (svc.start_subject(who.user.id, []) if pupils and not own else None)}


@router.get("/classes/{class_id}/windows")
def class_windows(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return [_window(w) for w in _call(lambda: svc.windows_for_class(who.user.id, class_id))]


class CheckIn(BaseModel):
    window_id: UUID
    opens_at: datetime | None = None
    closes_at: datetime | None = None


@router.post("/classes/{class_id}/checks", status_code=201)
def assign_check(class_id: UUID, body: CheckIn, who: Me, svc: Svc, key: IdemKey,
                 clock: Clock) -> dict[str, Any]:
    a = _call(lambda: svc.assign_check(who.user.id, class_id, body.window_id,
                                       opens_at=body.opens_at, closes_at=body.closes_at,
                                       client_key=key, now=clock()))
    return _assignment(a)


class PracticeIn(BaseModel):
    standard_ids: list[UUID] = Field(min_length=1, max_length=5)
    opens_at: datetime
    closes_at: datetime


@router.post("/classes/{class_id}/practice", status_code=201)
def assign_practice(class_id: UUID, body: PracticeIn, who: Me, svc: Svc, key: IdemKey,
                    clock: Clock) -> dict[str, Any]:
    a = _call(lambda: svc.assign_practice(who.user.id, class_id, body.standard_ids,
                                          opens_at=body.opens_at, closes_at=body.closes_at,
                                          client_key=key, now=clock()))
    return _assignment(a)


@router.get("/classes/{class_id}/windows/{window_id}/picture")
def class_picture(class_id: UUID, window_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    pic = _call(lambda: svc.class_picture(who.user.id, class_id, window_id))
    return pic | {"labels": SqlStandardsService(svc.db).labels(
        UUID(k) for k in pic["bands_by_standard"])}


class FocusIn(BaseModel):
    standard_ids: list[UUID] = Field(max_length=5)
    subject: Subject | None = None  # taken from the standards; name it to clear a subject


@router.put("/classes/{class_id}/pupils/{pupil_id}/focus")
def set_focus(class_id: UUID, pupil_id: UUID, body: FocusIn, who: Me, svc: Svc,
              clock: Clock) -> list[dict[str, Any]]:
    rows = _call(lambda: svc.set_focus(who.user.id, class_id, pupil_id, body.standard_ids,
                                       clock(), body.subject))
    return [{"standard_id": str(f.standard_id), "reason": f.reason, "set_by": f.set_by}
            for f in rows]


class TrackIn(BaseModel):
    subject: Literal["arabic"] = "arabic"
    track: Literal["native", "additional"]
    reason: str = Field(min_length=5, max_length=300)


@router.put("/classes/{class_id}/pupils/{pupil_id}/track")
def set_track(class_id: UUID, pupil_id: UUID, body: TrackIn, who: Me, svc: Svc,
              clock: Clock) -> dict[str, Any]:
    t = _call(lambda: svc.set_track(who.user.id, class_id, pupil_id, body.subject,
                                    Track(body.track), body.reason, clock()))
    return {"track": t.track, "method": t.method, "reason": t.reason,
            "set_at": t.set_at.isoformat()}


@router.get("/classes/{class_id}/pupils/{pupil_id}/focus")
def pupil_focus(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc,
                subject: Subject = "arabic") -> list[dict[str, Any]]:
    """This week's focus as staff see it: which standards, and who chose them."""
    rows = _call(lambda: svc.pupil_focus(who.user.id, class_id, pupil_id, subject))
    return [{"standard_id": str(f.standard_id), "reason": f.reason, "set_by": f.set_by}
            for f in rows]


@router.get("/classes/{class_id}/pupils/{pupil_id}/track")
def pupil_track(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """The pupil's Arabic track as staff see it: which one, why, and which tracks are offered."""
    current, offered = _call(lambda: svc.pupil_track(who.user.id, class_id, pupil_id, "arabic"))
    return {"offered": offered, "track": current.track if current else None,
            "reason": current.reason if current else None,
            "set_at": current.set_at.isoformat() if current else None}


# ---- pupils -------------------------------------------------------------------------------

@router.get("/classes/{class_id}/mine")
def my_work(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
            clock: Clock, subject: Subject = "arabic") -> dict[str, Any]:
    pupil = _pupil(who, schools)
    work = _call(lambda: svc.assignments_for_pupil(pupil, class_id, clock()))
    focus = _call(lambda: svc.my_focus(pupil, class_id, subject))
    return {"assignments": work, "subject": subject,
            "focus": [{"standard_id": str(f.standard_id), "reason": f.reason} for f in focus],
            "labels": SqlStandardsService(svc.db).labels(f.standard_id for f in focus)}


@router.post("/assignments/{assignment_id}/sittings", status_code=201)
def start(assignment_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, key: IdemKey,
          clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _sitting(_call(lambda: svc.start(pupil, assignment_id, clock(), client_key=key)))


@router.get("/sittings/{sitting_id}")
def view(sitting_id: UUID, who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.view(pupil, sitting_id))


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=64)
    revision: int = Field(ge=1, le=10_000)
    time_ms: int | None = Field(default=None, ge=0, le=3_600_000)
    confidence: Literal["sure", "think", "guess"] | None = None


@router.put("/sittings/{sitting_id}/answers/{question_version_id}")
def answer(sitting_id: UUID, question_version_id: UUID, body: AnswerIn, who: Me, svc: Svc,
           schools: SchoolsDep, clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    saved = _call(lambda: svc.answer(pupil, sitting_id, question_version_id, body.answer,
                                     revision=body.revision, now=clock(), time_ms=body.time_ms,
                                     confidence=body.confidence))
    return {"question_version_id": str(saved.question_version_id), "revision": saved.revision,
            "is_correct": saved.is_correct, "feedback": saved.feedback,
            "suggest_break": saved.suggest_break}


@router.post("/sittings/{sitting_id}/questions/{question_version_id}/hint")
def hint(sitting_id: UUID, question_version_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
         clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.hint(pupil, sitting_id, question_version_id, clock()))


@router.post("/sittings/{sitting_id}/submit")
def submit(sitting_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
           clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _sitting(_call(lambda: svc.submit(pupil, sitting_id, clock())))


@router.get("/sittings/{sitting_id}/results")
def results(sitting_id: UUID, who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    res = _call(lambda: svc.results(pupil, sitting_id))
    return res | {"labels": SqlStandardsService(svc.db).labels(
        UUID(r["standard_id"]) for r in res["standards"])}
