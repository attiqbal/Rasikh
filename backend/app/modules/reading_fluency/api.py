"""HTTP API of the early reading checks (P5): a teacher listens to one pupil read for a minute,
taps what was misread and gets the next step; reading weeks; and a parent's say on recordings.

Staff see their own classes; anything else answers 404 (invariant 7). The minute is the server's
(invariant 5). Starting takes an Idempotency-Key and saving the same marking twice changes
nothing (invariant 6). Pupils have no screen here: they never see a timer or a score.
"""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.contracts.files import FileError
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep
from app.modules.reading_fluency import probes
from app.modules.reading_fluency.benchmarks import Kind
from app.modules.reading_fluency.models import Window
from app.modules.reading_fluency.ports import (
    FileAudio,
    SchoolsDirectory,
    SchoolsGuardians,
    SchoolsPupilConsent,
)
from app.modules.reading_fluency.service import (
    Forbidden,
    NotFound,
    ReadingFluencyService,
    Refused,
)
from app.modules.tenancy.scopes import Level

router = APIRouter(prefix="/api/v1/fluency", tags=["reading checks"],
                   dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
MAX_AUDIO = 5 * 1024 * 1024  # two minutes of speech is well under 1 MB
AUDIO_TYPES = frozenset({"audio/webm", "audio/mp4", "audio/ogg"})
LevelName = Literal["nation", "region", "school"]


def get_fluency(db: Db, schools: SchoolsDep) -> ReadingFluencyService:
    return ReadingFluencyService(db, SchoolsDirectory(schools), schools.store,
                                 SchoolsGuardians(schools), SchoolsPupilConsent(db),
                                 FileAudio(db))


Svc = Annotated[ReadingFluencyService, Depends(get_fluency)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except (Refused, FileError) as exc:
        raise HTTPException(422, str(exc)) from exc


def _week(w: Window) -> dict[str, Any]:
    return {"id": str(w.id), "grade": w.grade, "level": Level(w.scope_level).name.lower(),
            "opens_at": w.opens_at.isoformat(), "closes_at": w.closes_at.isoformat(),
            "supervised": w.supervised, "locked": w.locked}


# ---- the class ---------------------------------------------------------------------------------

@router.get("/classes/{class_id}")
def class_overview(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
                   clock: Clock) -> dict[str, Any]:
    """Every pupil in roster order, their latest readings, and who is due a listen."""
    now = clock()
    rows = _call(lambda: svc.class_overview(who.user.id, class_id, now))
    c = svc.directory.school_class(class_id)
    if c is None:
        raise HTTPException(404, "Not found")
    names = schools.pupil_names(c.organisation_id, [r["pupil_id"] for r in rows])
    return {"grade": c.grade, "for_this_grade": c.grade in probes.GRADES,
            "kinds": [k.value for k in svc.kinds_for(c.grade)],
            "weeks": [_week(w) for w in _call(
                lambda: svc.open_weeks(who.user.id, class_id, now))],
            "pupils": [{**r, "name": names.get(r["pupil_id"], ""),
                        "may_record": svc.audio_allowed(class_id, r["pupil_id"])}
                       for r in rows]}


@router.get("/classes/{class_id}/pupils/{pupil_id}")
def pupil_history(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.pupil_history(who.user.id, class_id, pupil_id))


class StartIn(BaseModel):
    kind: Kind
    week_id: UUID | None = None


@router.post("/classes/{class_id}/pupils/{pupil_id}/readings", status_code=201)
def start(class_id: UUID, pupil_id: UUID, body: StartIn, who: Me, svc: Svc, clock: Clock,
          key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.start(who.user.id, class_id, pupil_id, body.kind, clock(),
                                   client_key=key, window_id=body.week_id))


@router.post("/readings/{reading_id}/finish")
def finish(reading_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    r = _call(lambda: svc.finish(who.user.id, reading_id, clock()))
    return {"reading_id": str(r.id),
            "finished_at": r.finished_at.isoformat() if r.finished_at else None}


class MarkingIn(BaseModel):
    attempted: int = Field(ge=0, le=400)
    errors: list[int] = Field(default=[], max_length=400)
    questions_right: list[int] = Field(default=[], max_length=20)
    stopped: bool = False


@router.put("/readings/{reading_id}/marking")
def save_marking(reading_id: UUID, body: MarkingIn, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.submit(who.user.id, reading_id, clock(), attempted=body.attempted,
                                    errors=body.errors, questions_right=body.questions_right,
                                    stopped=body.stopped))


# ---- recordings (off unless the authority, the school and the parent all say yes) --------------

@router.post("/readings/{reading_id}/recording", status_code=201)
async def add_recording(reading_id: UUID, who: Me, svc: Svc, clock: Clock,
                        request: Request) -> dict[str, Any]:
    """The audio as the raw body. Checked before a byte is stored."""
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_AUDIO:
            raise HTTPException(413, "File too large")
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype not in AUDIO_TYPES:
        raise HTTPException(422, "a recording is an audio file")
    rec = _call(lambda: svc.record(who.user.id, reading_id, clock(), content_type=ctype,
                                   data=bytes(data)))
    return {"reading_id": str(reading_id), "delete_after": rec.delete_after.isoformat()}


@router.get("/readings/{reading_id}/recording")
def play_recording(reading_id: UUID, who: Me, svc: Svc, db: Db) -> dict[str, Any]:
    ref = _call(lambda: svc.recording_ref(who.user.id, reading_id))
    if ref is None:
        raise HTTPException(404, "Not found")
    return {"url": FileAudio(db).link(ref)}


@router.get("/children/{pupil_id}/recording-consent")
def recording_consent(pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.audio_choice(who.user.id, pupil_id))


class ConsentIn(BaseModel):
    granted: bool


@router.put("/children/{pupil_id}/recording-consent")
def set_recording_consent(pupil_id: UUID, body: ConsentIn, who: Me, svc: Svc, clock: Clock,
                          schools: SchoolsDep) -> dict[str, Any]:
    org = next((p.organisation_id for p in schools.children_of(who.user.id)
                if p.id == pupil_id), None)
    if org is None:
        raise HTTPException(404, "Not found")
    _call(lambda: svc.set_audio_consent(who.user.id, pupil_id, org, body.granted, clock()))
    return _call(lambda: svc.audio_choice(who.user.id, pupil_id))


# ---- reading weeks -----------------------------------------------------------------------------

class WeekIn(BaseModel):
    grade: int = Field(ge=0, le=3)
    opens_at: datetime
    closes_at: datetime
    supervised: bool = True
    locked: bool = False


@router.get("/{level}/{scope_id}/weeks")
def weeks(level: LevelName, scope_id: UUID, who: Me, svc: Svc,
          clock: Clock) -> list[dict[str, Any]]:
    return [_week(w) for w in _call(
        lambda: svc.weeks_at(who.user.id, Level[level.upper()], scope_id, clock()))]


@router.post("/{level}/{scope_id}/weeks", status_code=201)
def add_week(level: LevelName, scope_id: UUID, body: WeekIn, who: Me, svc: Svc,
             key: IdemKey) -> dict[str, Any]:
    return _week(_call(lambda: svc.create_window(
        who.user.id, level=Level[level.upper()], scope_id=scope_id, grade=body.grade,
        opens_at=body.opens_at, closes_at=body.closes_at, supervised=body.supervised,
        locked=body.locked, client_key=key)))


@router.delete("/weeks/{week_id}", status_code=204)
def remove_week(week_id: UUID, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.remove_week(who.user.id, week_id, clock()))
