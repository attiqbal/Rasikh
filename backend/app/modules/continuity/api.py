"""HTTP API of continuity (B8): closure mode, the remote timetable, the daily reachability check,
offline lesson packs and the return-to-school summary.

Same conventions as the meetings API: 404 for anything not visible (invariant 7), server time
(invariant 5), Idempotency-Key on creating calls (invariant 6). Parents act for a linked child
with `pupil_id`.
"""

import base64
import binascii
from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.continuity.models import Closure, LessonPack, ReachCheck, RemoteSession
from app.modules.continuity.service import (
    ContinuityService,
    WorkItem,
    local_day,
    sync_work,
    work_for,
)
from app.modules.learning_loop.api import Clock, SchoolsDep
from app.modules.meetings.api import IdemKey, call, get_meetings, pupil_of
from app.modules.meetings.ports import SchoolsB8Directory
from app.modules.meetings.service import MeetingsService

router = APIRouter(prefix="/api/v1/continuity", tags=["continuity"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]


def get_continuity(db: Db, schools: SchoolsDep,
                   meetings: Annotated[MeetingsService, Depends(get_meetings)]
                   ) -> ContinuityService:
    return ContinuityService(db, SchoolsB8Directory(schools), schools.store, meetings)


Svc = Annotated[ContinuityService, Depends(get_continuity)]
Reason = Literal["weather", "health", "security", "building", "other"]
Need = Literal["device", "internet", "printed_pack"]


def _closure(c: Closure) -> dict[str, Any]:
    return {"id": str(c.id), "starts_on": c.starts_on.isoformat(),
            "ends_on": c.ends_on.isoformat(), "reason": c.reason, "class_ids": c.class_ids,
            "status": c.status, "families_notified": c.families_notified}


def _session(s: RemoteSession, *, staff: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": str(s.id), "class_id": str(s.class_id), "day": s.day.isoformat(),
        "subject": s.subject, "title": s.title, "starts_at": s.starts_at.isoformat(),
        "ends_at": s.ends_at.isoformat(), "mode": s.mode, "status": s.status,
        "meeting_id": str(s.meeting_id) if s.meeting_id else None,
        "explanation_url": s.explanation_url, "recap": s.recap}
    if staff:
        out["needs_link"] = s.mode == "live" and s.meeting_id is None and s.status == "planned"
        out["standard_tags"] = list(s.standard_tags)
    return out


def _pack(p: LessonPack) -> dict[str, Any]:
    return {"id": str(p.id), "from_day": p.from_day.isoformat(), "to_day": p.to_day.isoformat(),
            "language": p.language, "lessons": p.lesson_count, "size_bytes": p.size_bytes,
            "method_version": p.method_version}


def _check(r: ReachCheck) -> dict[str, Any]:
    return {"day": r.day.isoformat(), "source": r.source, "outcome": r.outcome, "need": r.need}


def _viewer(who: Principal, schools: SchoolsDep, pupil_id: UUID | None
            ) -> tuple[UUID | None, bool]:
    """(pupil id, acting as parent). Staff: (None, False)."""
    if pupil_id is not None:
        return pupil_id, True
    pupil = schools.pupil_of(who.user.id)
    return (pupil.id, False) if pupil is not None else (None, False)


# ---- closures (leaders) -------------------------------------------------------------------

class ClosureIn(BaseModel):
    starts_on: date
    ends_on: date
    reason: Reason
    class_ids: list[UUID] = Field(default_factory=list, max_length=200)


@router.get("/schools/{org_id}/closures")
def closures(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return [_closure(c) for c in call(lambda: svc.closures(who.user.id, org_id))]


@router.post("/schools/{org_id}/closures", status_code=201)
def declare(org_id: UUID, body: ClosureIn, who: Me, svc: Svc, clock: Clock,
            key: IdemKey) -> dict[str, Any]:
    return _closure(call(lambda: svc.declare(
        who.user.id, org_id, starts_on=body.starts_on, ends_on=body.ends_on, reason=body.reason,
        class_ids=body.class_ids, client_key=key, now=clock())))


@router.post("/closures/{closure_id}/end")
def end(closure_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _closure(call(lambda: svc.end(who.user.id, closure_id, clock())))


@router.post("/closures/{closure_id}/raise-flags")
def raise_flags(closure_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, int]:
    return {"raised": call(lambda: svc.raise_flags_now(who.user.id, closure_id, clock()))}


@router.get("/flags/{flag_ref}")
def flag(flag_ref: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """What the welfare team opens behind a "b8.unreached" concern."""
    return call(lambda: svc.flag_detail(who.user.id, flag_ref))


@router.get("/closures/{closure_id}/classes/{class_id}/return")
def return_summary(closure_id: UUID, class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return call(lambda: svc.return_summary(who.user.id, closure_id, class_id))


# ---- the remote timetable -----------------------------------------------------------------

@router.get("/classes/{class_id}/closure")
def class_closure(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
                  pupil_id: UUID | None = None) -> dict[str, Any]:
    """Whether the class is learning from home today, for its staff, pupils and parents."""
    pupil, parent = _viewer(who, schools, pupil_id)
    call(lambda: svc.view_class(who.user.id, class_id, pupil_id=pupil, parent=parent))
    today = local_day(clock())
    c = svc.active_for(class_id, today)
    out: dict[str, Any] = {"closure": {
        "reason": c.reason, "starts_on": c.starts_on.isoformat(),
        "ends_on": c.ends_on.isoformat()} if c else None}
    if pupil is None:
        last = svc.last_for(class_id, today) if c is None else None
        out["returning_from"] = str(last.id) if last else None
    return out


@router.get("/classes/{class_id}/timetable")
def timetable(class_id: UUID, start: Annotated[date, Query()], end: Annotated[date, Query()],
              who: Me, svc: Svc, schools: SchoolsDep,
              pupil_id: UUID | None = None) -> list[dict[str, Any]]:
    if (end - start).days > 31:
        raise HTTPException(422, "ask for at most a month")
    pupil, parent = _viewer(who, schools, pupil_id)
    call(lambda: svc.view_class(who.user.id, class_id, pupil_id=pupil, parent=parent))
    rows = svc.sessions(class_id, start, end)
    staff = pupil is None
    return [_session(s, staff=staff) for s in rows if staff or s.status == "planned"]


class SessionIn(BaseModel):
    day: date
    starts_at: datetime
    ends_at: datetime
    subject: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=120)
    mode: Literal["live", "self_paced"]


@router.post("/classes/{class_id}/sessions", status_code=201)
def add_session(class_id: UUID, body: SessionIn, who: Me, svc: Svc,
                clock: Clock) -> dict[str, Any]:
    return _session(call(lambda: svc.add_session(
        who.user.id, class_id, day=body.day, starts_at=body.starts_at, ends_at=body.ends_at,
        subject=body.subject, title=body.title, mode=body.mode, now=clock())), staff=True)


class LinkIn(BaseModel):
    provider: Literal["zoom", "teams", "meet", "manual"]
    link: str | None = Field(default=None, max_length=500)


@router.put("/sessions/{session_id}/link")
def set_link(session_id: UUID, body: LinkIn, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _session(call(lambda: svc.set_live_link(who.user.id, session_id,
                                                   provider=body.provider, link=body.link,
                                                   now=clock())), staff=True)


class UrlIn(BaseModel):
    url: str | None = Field(default=None, max_length=500)


@router.put("/sessions/{session_id}/explanation")
def set_explanation(session_id: UUID, body: UrlIn, who: Me, svc: Svc) -> dict[str, Any]:
    return _session(call(lambda: svc.set_explanation(who.user.id, session_id, body.url)),
                    staff=True)


class RecapIn(BaseModel):
    text: str | None = Field(default=None, max_length=1500)


@router.put("/sessions/{session_id}/recap")
def set_recap(session_id: UUID, body: RecapIn, who: Me, svc: Svc) -> dict[str, Any]:
    return _session(call(lambda: svc.set_recap(who.user.id, session_id, body.text)), staff=True)


class ModeIn(BaseModel):
    mode: Literal["live", "self_paced"]


@router.put("/sessions/{session_id}/mode")
def set_mode(session_id: UUID, body: ModeIn, who: Me, svc: Svc,
             clock: Clock) -> dict[str, Any]:
    return _session(call(lambda: svc.set_mode(who.user.id, session_id, body.mode, clock())),
                    staff=True)


# ---- reachability -------------------------------------------------------------------------

class CheckIn(BaseModel):
    need: Need | None = None


@router.post("/check-in")
def check_in(body: CheckIn, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
             pupil_id: UUID | None = None) -> dict[str, Any]:
    """A pupil taps "here today"; a parent taps it for a linked child (`pupil_id`)."""
    if pupil_id is not None:
        return _check(call(lambda: svc.check_in(pupil_id, clock(), need=body.need,
                                                parent_id=who.user.id)))
    me = pupil_of(who, schools)
    return _check(call(lambda: svc.check_in(me, clock(), need=body.need)))


@router.get("/classes/{class_id}/reach")
def reach(class_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return call(lambda: svc.reach_list(who.user.id, class_id, clock()))


class ContactIn(BaseModel):
    outcome: Literal["reached", "no_answer"]
    need: Need | None = None


@router.post("/classes/{class_id}/reach/{pupil_id}")
def contact(class_id: UUID, pupil_id: UUID, body: ContactIn, who: Me, svc: Svc,
            clock: Clock) -> dict[str, Any]:
    return _check(call(lambda: svc.record_contact(who.user.id, class_id, pupil_id,
                                                  outcome=body.outcome, need=body.need,
                                                  now=clock())))


# ---- lesson packs -------------------------------------------------------------------------

class PackIn(BaseModel):
    start: date
    end: date
    language: Literal["ar", "en", "both"] = "ar"


@router.post("/classes/{class_id}/packs", status_code=201)
def build_pack(class_id: UUID, body: PackIn, who: Me, svc: Svc, clock: Clock,
               key: IdemKey) -> dict[str, Any]:
    return _pack(call(lambda: svc.build_pack(who.user.id, class_id, start=body.start,
                                             end=body.end, language=body.language,
                                             client_key=key, now=clock())))


@router.get("/classes/{class_id}/packs")
def packs(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
          pupil_id: UUID | None = None) -> list[dict[str, Any]]:
    pupil, parent = _viewer(who, schools, pupil_id)
    call(lambda: svc.view_class(who.user.id, class_id, pupil_id=pupil, parent=parent))
    return [_pack(p) for p in svc.packs_for(class_id)]


@router.get("/packs/{pack_id}/link")
def pack_link(pack_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
              pupil_id: UUID | None = None) -> dict[str, str]:
    pupil, parent = _viewer(who, schools, pupil_id)
    return {"url": call(lambda: svc.pack_link(who.user.id, pack_id, pupil_id=pupil,
                                              parent=parent))}


# ---- pack work (ink, typed or a photo of paper; synced when back online) ------------------

class WorkIn(BaseModel):
    item_key: str = Field(min_length=1, max_length=80)
    base_version: int = Field(ge=0)
    data_base64: str = Field(min_length=1, max_length=7_000_000)
    work_format: Literal["ink", "typed", "photo"]
    content_type: Literal["application/json", "text/plain", "image/jpeg", "image/png",
                          "image/webp"] = "application/json"
    client_saved_at: datetime


class WorkBatch(BaseModel):
    items: list[WorkIn] = Field(min_length=1, max_length=100)


def _decode(s: str) -> bytes:
    try:
        return base64.b64decode(s, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, "work data is not valid base64") from exc


@router.post("/packs/{pack_id}/work")
def sync_pack_work(pack_id: UUID, body: WorkBatch, who: Me, svc: Svc, schools: SchoolsDep,
                   clock: Clock, pupil_id: UUID | None = None) -> list[dict[str, Any]]:
    """Pages saved offline. Each says the version it was written on; a newer server copy
    comes back as a conflict for the pupil to resolve. Resending identical work is a no-op."""
    items = [WorkItem(i.item_key, i.base_version, _decode(i.data_base64), i.work_format,
                      i.client_saved_at, i.content_type) for i in body.items]
    if pupil_id is not None:
        res = call(lambda: sync_work(svc, pupil_id, pack_id, items, clock(),
                                     parent_id=who.user.id))
    else:
        me = pupil_of(who, schools)
        res = call(lambda: sync_work(svc, me, pack_id, items, clock()))
    return [{"item_key": r.item_key, "status": r.status, "version": r.version} for r in res]


@router.get("/packs/{pack_id}/work/{pupil_id}")
def pack_work(pack_id: UUID, pupil_id: UUID, who: Me, svc: Svc, schools: SchoolsDep
              ) -> list[dict[str, Any]]:
    """A pupil's own work, their parent's view, or the class teacher's (access is logged)."""
    me = schools.pupil_of(who.user.id)
    if me is not None and me.id == pupil_id:
        return call(lambda: work_for(svc, who.user.id, pack_id, pupil_id, as_pupil=True))
    if me is not None:
        raise HTTPException(404, "not found")
    if pupil_id in set(svc.meetings.directory.children_of(who.user.id)):
        return call(lambda: work_for(svc, who.user.id, pack_id, pupil_id, parent=True))
    return call(lambda: work_for(svc, who.user.id, pack_id, pupil_id))
