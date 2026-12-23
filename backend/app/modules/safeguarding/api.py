"""HTTP API of the safeguarding concern queue (Rasikh 2031, B6).

Staff are identity users with WS3 memberships. Anything the caller may not see answers 404, so
case ids cannot be probed (invariant 7); a member of staff who raised a concern sees only that it
was received and whether it is open. The clock is the server's (invariant 5). Creating calls take
an Idempotency-Key, used as the client key (invariant 6). Responses about cases are never cached.
"""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop.api import Clock, SchoolsDep
from app.modules.safeguarding import service as sg
from app.modules.safeguarding.ports import SchoolsSafeguardingDirectory


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/api/v1/safeguarding", tags=["safeguarding"],
                   dependencies=[Depends(check_origin), Depends(_no_store)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]
Category = Literal["self_harm", "abuse", "bullying", "distress", "inappropriate_contact",
                   "attendance", "other", "behaviour"]
Urgency = Literal["routine", "urgent", "immediate"]


def get_service(db: Db, schools: SchoolsDep) -> sg.SafeguardingService:
    return sg.SafeguardingService(db, SchoolsSafeguardingDirectory(schools), schools.store)


Svc = Annotated[sg.SafeguardingService, Depends(get_service)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (sg.NotFound, sg.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except sg.Refused as exc:
        raise HTTPException(422, {"error": exc.code, "message": str(exc)}) from exc


# ---- raising -------------------------------------------------------------------------------

class ConcernIn(BaseModel):
    pupil_ids: list[UUID] = Field(min_length=1, max_length=sg.MAX_SUBJECTS)
    category: Category
    urgency: Urgency = "routine"
    summary: str = Field(min_length=sg.SUMMARY_MIN, max_length=sg.SUMMARY_MAX)


@router.post("/orgs/{org_id}/concerns", status_code=201)
def raise_concern(org_id: UUID, body: ConcernIn, who: Me, svc: Svc, clock: Clock,
                  key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.raise_concern(
        who.user.id, org_id, pupil_ids=body.pupil_ids, category=body.category,
        urgency=body.urgency, summary=body.summary, now=clock(), client_key=key))


@router.get("/orgs/{org_id}/concerns/mine")
def my_concerns(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.my_concerns(who.user.id, org_id))


# ---- queue ---------------------------------------------------------------------------------

@router.get("/orgs/{org_id}/queue")
def queue(org_id: UUID, who: Me, svc: Svc, clock: Clock,
          include_closed: bool = False) -> dict[str, Any]:
    return _call(lambda: svc.queue(who.user.id, org_id, clock(), include_closed=include_closed))


@router.get("/orgs/{org_id}/summary")
def summary(org_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.summary(who.user.id, org_id, clock()))


# ---- one case ------------------------------------------------------------------------------

@router.get("/concerns/{concern_id}")
def case(concern_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.case(who.user.id, concern_id, clock()))


class TriageIn(BaseModel):
    category: Category
    urgency: Urgency
    assign_to: UUID | None = None
    note: str | None = Field(default=None, max_length=sg.NOTE_MAX)


@router.post("/concerns/{concern_id}/triage")
def triage(concern_id: UUID, body: TriageIn, who: Me, svc: Svc, clock: Clock,
           key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.triage(who.user.id, concern_id, clock(), category=body.category,
                                    urgency=body.urgency, assign_to=body.assign_to,
                                    note=body.note, client_key=key))


class NoteIn(BaseModel):
    note: str = Field(min_length=1, max_length=sg.NOTE_MAX)


@router.post("/concerns/{concern_id}/notes")
def add_note(concern_id: UUID, body: NoteIn, who: Me, svc: Svc, clock: Clock,
             key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.add_note(who.user.id, concern_id, clock(), body.note, key))


class EscalateIn(BaseModel):
    to: Literal["welfare_lead", "school_leader", "external_agency"]
    to_person: UUID | None = None
    agency: str | None = Field(default=None, max_length=120)
    reference: str | None = Field(default=None, max_length=80)
    note: str = Field(min_length=1, max_length=sg.NOTE_MAX)


@router.post("/concerns/{concern_id}/escalations")
def escalate(concern_id: UUID, body: EscalateIn, who: Me, svc: Svc, clock: Clock,
             key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.escalate(who.user.id, concern_id, clock(), to=body.to,
                                      to_person=body.to_person, agency=body.agency,
                                      reference=body.reference, note=body.note,
                                      client_key=key))


class CloseIn(BaseModel):
    outcome: Literal["no_further_action", "support_in_school", "monitoring",
                     "referred_external", "noted", "flag_not_a_concern"]
    note: str = Field(min_length=1, max_length=sg.NOTE_MAX)


@router.post("/concerns/{concern_id}/close")
def close(concern_id: UUID, body: CloseIn, who: Me, svc: Svc, clock: Clock,
          key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.close(who.user.id, concern_id, clock(), outcome=body.outcome,
                                   note=body.note, client_key=key))


class ReopenIn(BaseModel):
    reason: str = Field(min_length=1, max_length=sg.NOTE_MAX)


@router.post("/concerns/{concern_id}/reopen")
def reopen(concern_id: UUID, body: ReopenIn, who: Me, svc: Svc, clock: Clock,
           key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.reopen(who.user.id, concern_id, clock(), reason=body.reason,
                                    client_key=key))


class GrantIn(BaseModel):
    person_id: UUID
    reason: str = Field(min_length=5, max_length=300)


@router.post("/concerns/{concern_id}/access", status_code=201)
def grant_access(concern_id: UUID, body: GrantIn, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.grant_access(who.user.id, concern_id, clock(),
                                          person_id=body.person_id, reason=body.reason))


@router.delete("/access/{grant_id}", status_code=204)
def revoke_access(grant_id: UUID, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.revoke_access(who.user.id, grant_id, clock()))


@router.get("/concerns/{concern_id}/access-log")
def access_log(concern_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.access_log(who.user.id, concern_id, clock()))


# ---- individual educational plans ----------------------------------------------------------

NeedArea = Literal["learning", "communication", "sensory", "physical", "social_emotional",
                   "other"]


class PlanIn(BaseModel):
    pupil_id: UUID
    voucher: bool
    need_area: NeedArea
    sections: dict[str, Any] = Field(default_factory=dict)
    review_on: date | None = None
    support_plan_id: UUID | None = None


@router.post("/orgs/{org_id}/plans", status_code=201)
def create_plan(org_id: UUID, body: PlanIn, who: Me, svc: Svc, clock: Clock,
                key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.create_plan(
        who.user.id, org_id, body.pupil_id, voucher=body.voucher, need_area=body.need_area,
        sections=body.sections, review_on=body.review_on, now=clock(), client_key=key,
        support_plan_id=body.support_plan_id))


@router.get("/orgs/{org_id}/pupils")
def pupils_of_school(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, str]]:
    return _call(lambda: svc.pupils_of_school(who.user.id, org_id))


@router.get("/orgs/{org_id}/plans")
def plans_for_school(org_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.plans_for_school(who.user.id, org_id))


@router.get("/classes/{class_id}/plans")
def plans_for_class(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.plans_for_class(who.user.id, class_id))


class PlanEditIn(BaseModel):
    sections: dict[str, Any]
    review_on: date | None = None


@router.put("/plans/{plan_id}")
def edit_plan(plan_id: UUID, body: PlanEditIn, who: Me, svc: Svc, clock: Clock,
              key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.edit_plan(who.user.id, plan_id, sections=body.sections,
                                       review_on=body.review_on, now=clock(), client_key=key))


class PlanStatusIn(BaseModel):
    to: Literal["draft", "ready", "submitted", "approved", "returned", "ended"]
    note: str | None = Field(default=None, max_length=sg.NOTE_MAX)
    reference: str | None = Field(default=None, max_length=80)


@router.post("/plans/{plan_id}/status")
def set_plan_status(plan_id: UUID, body: PlanStatusIn, who: Me, svc: Svc, clock: Clock,
                    key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.set_plan_status(who.user.id, plan_id, body.to, now=clock(),
                                             client_key=key, note=body.note,
                                             reference=body.reference))


@router.get("/plans/{plan_id}")
def plan(plan_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.plan(who.user.id, plan_id))


@router.get("/plans/{plan_id}/export")
def plan_export(plan_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.plan_export(who.user.id, plan_id))


@router.get("/pupils/{pupil_id}/plans")
def plans_for_pupil(pupil_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.plans_for_pupil(who.user.id, pupil_id))
