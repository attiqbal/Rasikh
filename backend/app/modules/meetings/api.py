"""HTTP API of meetings (B8): provider connections, live lessons, joining and attendance.

Staff are identity users with WS3 memberships; pupils sign in through WS3 and are mapped to
their pupil row; parents act for a linked child with `pupil_id`. Anything the caller may not see
answers 404 (invariant 7). The clock is the server's (invariant 5). Creating calls take an
Idempotency-Key, used as the client key (invariant 6). A provider failure answers 502 with a
message that holds no token and no names.
"""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop.api import Clock, SchoolsDep
from app.modules.meetings import service as ms
from app.modules.meetings.models import AttendanceLine, Meeting
from app.modules.meetings.ports import SchoolsB8Directory
from app.modules.meetings.provider import JoinInfo
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1/meetings", tags=["meetings"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]
Provider = Literal["zoom", "teams", "meet", "manual"]


def get_meetings(db: Db, schools: SchoolsDep) -> ms.MeetingsService:
    return ms.MeetingsService(db, SchoolsB8Directory(schools), schools.store)


Svc = Annotated[ms.MeetingsService, Depends(get_meetings)]


def call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (ms.NotFound, ms.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except ms.Refused as exc:
        raise HTTPException(422, str(exc)) from exc
    except ms.ProviderUnavailable as exc:
        raise HTTPException(502, str(exc)) from exc


def pupil_of(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


def meeting_json(m: Meeting, *, staff: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": str(m.id), "class_id": str(m.class_id), "provider": m.provider,
        "title": m.title, "starts_at": m.starts_at.isoformat(),
        "ends_at": m.ends_at.isoformat(), "status": m.status}
    if staff:
        out["record_to_cloud"] = m.record_to_cloud
    return out


def _join(j: JoinInfo) -> dict[str, Any]:
    return {"url": j.url, "passcode": j.passcode, "dial_in": j.dial_in}


def _line(ln: AttendanceLine) -> dict[str, Any]:
    return {"pupil_id": str(ln.pupil_id) if ln.pupil_id else None,
            "unmatched_label": ln.unmatched_label, "minutes": ln.minutes,
            "sources": list(ln.sources), "present": ln.present, "status": ln.status,
            "method_version": ln.method_version}


# ---- connections (school admins; staff read) ----------------------------------------------

class ConnectionIn(BaseModel):
    credential_ref: str | None = Field(default=None, max_length=48)
    processor_terms: str = Field(min_length=5, max_length=300)
    data_region: str = Field(min_length=2, max_length=60)


@router.get("/schools/{org_id}/connections")
def connections(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return call(lambda: svc.connections(who.user.id, org_id))


@router.put("/schools/{org_id}/connections/{provider}")
def connect(org_id: UUID, provider: Provider, body: ConnectionIn, who: Me, svc: Svc,
            clock: Clock) -> dict[str, Any]:
    row = call(lambda: svc.connect(who.user.id, org_id, provider,
                                   credential_ref=body.credential_ref,
                                   processor_terms=body.processor_terms,
                                   data_region=body.data_region, now=clock()))
    return {"provider": row.provider, "connected": row.status == "active"}


@router.delete("/schools/{org_id}/connections/{provider}", status_code=204)
def revoke(org_id: UUID, provider: Provider, who: Me, svc: Svc, clock: Clock) -> None:
    call(lambda: svc.revoke(who.user.id, org_id, provider, clock()))


class HostIn(BaseModel):
    host_account: str = Field(min_length=3, max_length=200)


@router.put("/schools/{org_id}/host-accounts/{provider}", status_code=204)
def host_account(org_id: UUID, provider: Provider, body: HostIn, who: Me, svc: Svc) -> None:
    call(lambda: svc.set_host_account(who.user.id, org_id, provider, body.host_account))


# ---- live lessons (staff) -----------------------------------------------------------------

class MeetingIn(BaseModel):
    provider: Provider
    starts_at: datetime
    ends_at: datetime
    title: str | None = Field(default=None, max_length=120)
    link: str | None = Field(default=None, max_length=500)


@router.post("/classes/{class_id}/meetings", status_code=201)
def schedule(class_id: UUID, body: MeetingIn, who: Me, svc: Svc, clock: Clock,
             key: IdemKey) -> dict[str, Any]:
    m = call(lambda: svc.schedule(who.user.id, class_id, provider=body.provider,
                                  starts_at=body.starts_at, ends_at=body.ends_at,
                                  client_key=key, now=clock(), title=body.title,
                                  link=body.link))
    return meeting_json(m, staff=True)


@router.get("/classes/{class_id}/meetings")
def class_meetings(class_id: UUID, start: Annotated[datetime, Query()],
                   end: Annotated[datetime, Query()], who: Me, svc: Svc,
                   schools: SchoolsDep, pupil_id: UUID | None = None) -> list[dict[str, Any]]:
    """Staff see every lesson; a pupil (or a parent with `pupil_id`) sees scheduled ones."""
    if pupil_id is not None:
        call(lambda: svc.parent_child(who.user.id, pupil_id))
        rows = call(lambda: svc.pupil_meetings(pupil_id, class_id, start, end))
        return [meeting_json(m, staff=False) for m in rows]
    pupil = schools.pupil_of(who.user.id)
    if pupil is not None:
        rows = call(lambda: svc.pupil_meetings(pupil.id, class_id, start, end))
        return [meeting_json(m, staff=False) for m in rows]
    return [meeting_json(m, staff=True)
            for m in call(lambda: svc.class_meetings(who.user.id, class_id, start, end))]


class RescheduleIn(BaseModel):
    starts_at: datetime
    ends_at: datetime
    link: str | None = Field(default=None, max_length=500)


@router.patch("/meetings/{meeting_id}")
def reschedule(meeting_id: UUID, body: RescheduleIn, who: Me, svc: Svc,
               clock: Clock) -> dict[str, Any]:
    m = call(lambda: svc.reschedule(who.user.id, meeting_id, starts_at=body.starts_at,
                                    ends_at=body.ends_at, now=clock(), link=body.link))
    return meeting_json(m, staff=True)


@router.delete("/meetings/{meeting_id}")
def cancel(meeting_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return meeting_json(call(lambda: svc.cancel(who.user.id, meeting_id, clock())), staff=True)


@router.get("/meetings/{meeting_id}/host-join")
def host_join(meeting_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _join(call(lambda: svc.host_join(who.user.id, meeting_id)))


@router.post("/meetings/{meeting_id}/join")
def join(meeting_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
         pupil_id: UUID | None = None) -> dict[str, Any]:
    """A pupil opens their lesson; a parent opens it for a linked child (`pupil_id`)."""
    if pupil_id is not None:
        return _join(call(lambda: svc.join(pupil_id, meeting_id, clock(),
                                           parent_id=who.user.id)))
    me = pupil_of(who, schools)
    return _join(call(lambda: svc.join(me, meeting_id, clock())))


@router.get("/meetings/{meeting_id}/artifacts")
def artifacts(meeting_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return [{"kind": a.kind, "external_id": a.external_id,
             "available_until": a.available_until.isoformat() if a.available_until else None}
            for a in call(lambda: svc.artifacts(who.user.id, meeting_id))]


# ---- attendance (staff) -------------------------------------------------------------------

@router.post("/meetings/{meeting_id}/attendance/propose")
def propose(meeting_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return [_line(ln) for ln in call(lambda: svc.reconcile(who.user.id, meeting_id, clock()))]


@router.get("/meetings/{meeting_id}/attendance")
def attendance(meeting_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return [_line(ln) for ln in call(lambda: svc.attendance(who.user.id, meeting_id))]


class ConfirmIn(BaseModel):
    present: dict[UUID, bool] = Field(default_factory=dict)


@router.post("/meetings/{meeting_id}/attendance/confirm")
def confirm(meeting_id: UUID, body: ConfirmIn, who: Me, svc: Svc,
            clock: Clock) -> list[dict[str, Any]]:
    return [_line(ln) for ln in call(lambda: svc.confirm(who.user.id, meeting_id, body.present,
                                                         clock()))]
