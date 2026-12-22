"""Privacy endpoints (Rasikh 2031, B0).

Parents and schools:
- GET  /api/v1/privacy/pupils/{id}/view     the privacy view: who saw this child's data and
                                             when, where it is stored, what is held (counts)
- GET  /api/v1/privacy/pupils/{id}/export   a full copy (PDPPL Art. 17), JSON
- GET  /api/v1/privacy/schools/{org}/status  live compliance status for school leaders
Rasikh staff only:
- POST /api/v1/privacy/permits, POST /api/v1/privacy/permits/{id}/revoke, GET .../permits
- POST /api/v1/privacy/breaches, POST .../breaches/{id}/assess, POST .../breaches/{id}/step,
  GET .../breaches

Who may see a pupil: a parent linked to them, or a leader or admin of their school. Anyone
else gets 404 (invariant 7). Staff views are logged in the access log; parents' are not.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_limiter, limit
from app.config import get_settings
from app.core import idempotency
from app.core.ratelimit import RateLimiter
from app.modules.contracts.privacy import log_access
from app.modules.privacy import access, breaches, engine, permits
from app.modules.privacy.models import Breach, PrivacyJob, SpecialNaturePermit
from app.modules.schools import models as schools
from app.modules.schools.access import Actor
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.scopes import Level

router = APIRouter(prefix="/api/v1/privacy", tags=["privacy"],
                   dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)]

# Cloud regions inside Qatar. The operator states where the server runs
# (EXAMUTOR_DATA_REGION); Rasikh never claims Qatar storage on its own.
QATAR_REGIONS = {"me-central1": "Google Cloud me-central1", "qatarcentral": "Azure Qatar Central",
                 "qa-onprem": "on-premises"}


def storage() -> dict[str, str]:
    region = get_settings().data_region.strip().lower()
    if region in QATAR_REGIONS:
        return {"ar": f"قطر ({QATAR_REGIONS[region]})", "en": f"Qatar ({QATAR_REGIONS[region]})"}
    if region:
        return {"ar": f"خارج قطر ({region})", "en": f"Outside Qatar ({region})"}
    return {"ar": "لم يؤكد مشغّل راسخ موقع الخادم بعد",
            "en": "The server's location has not been confirmed by Rasikh's operator yet"}


def stored_in_qatar() -> bool:
    return get_settings().data_region.strip().lower() in QATAR_REGIONS


def _actor(db: Session, who: Principal) -> Actor:
    from app.modules.schools.service import Directory

    return Actor(who.user.id, who.user.role == "admin",
                 Directory(db).memberships_for(who.user.id))


def _pupil_for(db: Session, who: Principal, pupil_id: UUID) -> tuple[schools.Pupil, bool]:
    """The pupil and whether the caller is a linked parent (else a school leader)."""
    pupil = db.get(schools.Pupil, pupil_id)
    if pupil is None:
        raise HTTPException(404, "Not found")
    parent = db.scalar(select(schools.ParentLink.id).where(
        schools.ParentLink.pupil_id == pupil_id,
        schools.ParentLink.parent_user_id == who.user.id,
        schools.ParentLink.revoked_at.is_(None))) is not None
    if parent:
        return pupil, True
    if _actor(db, who).leads_school(pupil.organisation_id):
        return pupil, False
    raise HTTPException(404, "Not found")


def _staff(who: Principal) -> None:
    if who.user.role != "admin":
        raise HTTPException(404, "Not found")


def _role_of(db: Session, viewer_id: UUID, org_id: UUID | None) -> str:
    if org_id is None:
        return "rasikh_staff"
    roles = list(db.scalars(select(schools.MembershipRow.role).where(
        schools.MembershipRow.person_id == viewer_id,
        schools.MembershipRow.organisation_id == org_id)))
    for r in ("school_admin", "school_leader", "welfare_team", "teacher"):
        if r in roles:
            return r
    return "school_staff" if roles else "other"


@router.get("/pupils/{pupil_id}/view")
def privacy_view(pupil_id: UUID, who: Me, db: Db) -> dict[str, Any]:
    pupil, is_parent = _pupil_for(db, who, pupil_id)
    if not is_parent:
        log_access(db, viewer_id=who.user.id, pupil_ids=[pupil.id], what="b0.privacy_view",
                   organisation_id=pupil.organisation_id)
    since = datetime.now(UTC) - timedelta(days=90)
    seen = [{"role": _role_of(db, e.viewer_id, e.organisation_id), "what": e.what,
             "first_at": e.at.isoformat(), "last_at": e.last_at.isoformat(), "times": e.count,
             "you": e.viewer_id == who.user.id}
            for e in access.for_pupil(db, pupil.id, since)]
    data = engine.export_pupil(db, pupil.id)
    jobs = db.scalars(select(PrivacyJob).where(PrivacyJob.subject_id == pupil.id)
                      .order_by(PrivacyJob.at.desc()).limit(20))
    org = db.get(schools.Organisation, pupil.organisation_id)
    return {
        "pupil": {"id": str(pupil.id), "display_name": pupil.display_name,
                  "consent_status": pupil.consent_status},
        "controller": org.controller_name if org else None,
        "processor": get_settings().legal_entity,
        "stored_in": storage(),
        "held": {table: len(rows) for table, rows in data.items() if rows},
        "seen_by": seen,
        "seen_window_days": 90,
        "requests": [{"kind": j.kind, "reason": j.reason, "at": j.at.isoformat()}
                     for j in jobs],
    }


@router.get("/pupils/{pupil_id}/export")
def export(pupil_id: UUID, request: Request, response: Response, who: Me, db: Db,
           limiter: Limiter) -> dict[str, Any]:
    limit(request, limiter, "pupil_export", str(who.user.id), 20, 3600)
    pupil, is_parent = _pupil_for(db, who, pupil_id)
    data = engine.export_pupil(db, pupil.id)
    engine.log_export(db, pupil.id, pupil.organisation_id, who.user.id,
                      "parent_request" if is_parent else "school_request", data)
    if not is_parent:
        log_access(db, viewer_id=who.user.id, pupil_ids=[pupil.id], what="b0.export",
                   organisation_id=pupil.organisation_id)
    response.headers["Content-Disposition"] = 'attachment; filename="rasikh-pupil-data.json"'
    return {"format": "rasikh-pupil-export-v1", "exported_at": datetime.now(UTC).isoformat(),
            "stored_in": storage(), "about": ABOUT, "tables": data}


@router.get("/schools/{org_id}/status")
def school_status(org_id: UUID, who: Me, db: Db) -> dict[str, Any]:
    """Live compliance status for the school's leaders: each line is ok, todo or blocked."""
    if not _actor(db, who).leads_school(org_id):
        raise HTTPException(404, "Not found")
    org = db.get(schools.Organisation, org_id)
    if org is None:
        raise HTTPException(404, "Not found")
    store = DbSettingStore(db)
    chain = chain_for(db, Level.SCHOOL, org_id)
    real_on = store.resolve("pupils.real_pupils_enabled", chain).value is True
    permit = permits.covering(db, org.id, org.nation_id, org.region_id)
    pupils = db.scalar(select(func.count()).select_from(schools.Pupil).where(
        schools.Pupil.organisation_id == org_id, schools.Pupil.generated.is_(False))) or 0
    pending = db.scalar(select(func.count()).select_from(schools.Pupil).where(
        schools.Pupil.organisation_id == org_id,
        schools.Pupil.consent_status == "pending")) or 0
    open_breaches = [b for b in db.scalars(select(Breach).where(Breach.status != "closed"))
                     if str(org_id) in (b.organisations or [])]
    checks = [
        {"key": "ncsa_permit", "status": "ok" if permit else "blocked",
         "detail": {"reference": permit.reference, "expires_on":
                    permit.expires_on.isoformat() if permit.expires_on else None}
         if permit else None},
        {"key": "real_pupils", "status": "ok" if real_on and permit else "todo",
         "detail": {"enabled": real_on, "real_pupils": pupils}},
        {"key": "consents_pending", "status": "ok" if not pending else "todo",
         "detail": {"pending": pending}},
        {"key": "storage_in_qatar", "status": "ok" if stored_in_qatar() else "todo",
         "detail": storage()},
        {"key": "retention_days", "status": "ok", "detail": {
            "days": store.resolve("privacy.pupil_retention_days_after_leaving", chain).value}},
        {"key": "breaches_open", "status": "ok" if not open_breaches else "todo",
         "detail": {"open": len(open_breaches)}},
    ]
    return {"organisation_id": str(org_id), "controller": org.controller_name,
            "checks": checks, "at": datetime.now(UTC).isoformat()}


# ---- Rasikh staff: permits ------------------------------------------------------------------

class PermitIn(BaseModel):
    reference: Annotated[str, Field(min_length=3, max_length=80)]
    holder: Annotated[str, Field(min_length=2, max_length=200)]
    categories: Annotated[str, Field(max_length=200)] = "children's personal data"
    granted_on: date
    expires_on: date | None = None
    authority_id: UUID | None = None
    organisation_id: UUID | None = None
    document_file_id: UUID | None = None


class RevokeIn(BaseModel):
    reason: Annotated[str, Field(min_length=3, max_length=500)]


def _permit_out(p: SpecialNaturePermit) -> dict[str, Any]:
    return {"id": str(p.id), "reference": p.reference, "holder": p.holder,
            "categories": p.categories, "granted_on": p.granted_on.isoformat(),
            "expires_on": p.expires_on.isoformat() if p.expires_on else None,
            "authority_id": str(p.authority_id) if p.authority_id else None,
            "organisation_id": str(p.organisation_id) if p.organisation_id else None,
            "revoked": p.revoked_at is not None}


def _once(db: Session, who: Principal, key: str, path: str, body: Any,
          action: Callable[[], tuple[int, dict[str, Any]]], response: Response
          ) -> dict[str, Any]:
    try:
        code, payload = idempotency.run_once(db, who.user.id, key, "POST", path, body, action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") \
            from exc
    except (permits.PermitError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    response.status_code = code
    return payload


@router.post("/permits", status_code=201)
def record_permit(body: PermitIn, who: Me, db: Db, key: IdemKey,
                  response: Response) -> dict[str, Any]:
    _staff(who)

    def act() -> tuple[int, dict[str, Any]]:
        p = permits.record(db, actor_id=who.user.id, **body.model_dump())
        return 201, _permit_out(p)
    return _once(db, who, key, "/privacy/permits", body.model_dump(mode="json"), act, response)


@router.post("/permits/{permit_id}/revoke")
def revoke_permit(permit_id: UUID, body: RevokeIn, who: Me, db: Db) -> dict[str, bool]:
    _staff(who)
    try:
        return {"revoked": permits.revoke(db, permit_id, actor_id=who.user.id,
                                          reason=body.reason)}
    except permits.PermitError as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/permits")
def list_permits(who: Me, db: Db) -> dict[str, Any]:
    _staff(who)
    rows = db.scalars(select(SpecialNaturePermit).order_by(
        SpecialNaturePermit.granted_on.desc()))
    return {"permits": [_permit_out(p) for p in rows]}


# ---- Rasikh staff: breach register ------------------------------------------------------------

class BreachIn(BaseModel):
    discovered_at: datetime
    summary: Annotated[str, Field(min_length=10, max_length=4000)]
    data_categories: Annotated[str, Field(max_length=200)]
    organisations: list[UUID] = []
    severity: Literal["low", "medium", "high"]
    people_affected: Annotated[int, Field(ge=0)] | None = None


class AssessIn(BaseModel):
    serious_harm_likely: bool
    assessment: Annotated[str, Field(min_length=10, max_length=4000)]


class StepIn(BaseModel):
    step: Literal["controllers_told", "ncsa_notified", "people_notified", "contained",
                  "closed"]
    at: datetime | None = None
    reference: Annotated[str, Field(max_length=80)] | None = None


def _breach_out(b: Breach) -> dict[str, Any]:
    def iso(d: datetime | None) -> str | None:
        return d.isoformat() if d else None
    return {"id": str(b.id), "discovered_at": iso(b.discovered_at),
            "deadline": iso(breaches.deadline(b)), "severity": b.severity,
            "status": b.status, "serious_harm_likely": b.serious_harm_likely,
            "controllers_told_at": iso(b.controllers_told_at),
            "ncsa_notified_at": iso(b.ncsa_notified_at),
            "people_notified_at": iso(b.people_notified_at), "summary": b.summary}


@router.post("/breaches", status_code=201)
def open_breach(body: BreachIn, who: Me, db: Db, key: IdemKey,
                response: Response) -> dict[str, Any]:
    _staff(who)

    def act() -> tuple[int, dict[str, Any]]:
        b = breaches.open_breach(db, actor_id=who.user.id, **body.model_dump())
        return 201, _breach_out(b)
    return _once(db, who, key, "/privacy/breaches", body.model_dump(mode="json"), act,
                 response)


@router.post("/breaches/{breach_id}/assess")
def assess_breach(breach_id: UUID, body: AssessIn, who: Me, db: Db) -> dict[str, Any]:
    _staff(who)
    try:
        return _breach_out(breaches.assess(db, breach_id, actor_id=who.user.id,
                                           **body.model_dump()))
    except ValueError as exc:
        raise HTTPException(404, "Not found") from exc


@router.post("/breaches/{breach_id}/step")
def breach_step(breach_id: UUID, body: StepIn, who: Me, db: Db) -> dict[str, Any]:
    _staff(who)
    try:
        return _breach_out(breaches.mark(db, breach_id, actor_id=who.user.id, step=body.step,
                                         at=body.at, reference=body.reference))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/breaches")
def list_breaches(who: Me, db: Db) -> dict[str, Any]:
    _staff(who)
    now = datetime.now(UTC)
    rows = db.scalars(select(Breach).order_by(Breach.discovered_at.desc()).limit(200))
    return {"breaches": [_breach_out(b) for b in rows],
            "needing_action": breaches.overdue(db, now)}


ABOUT = ("This file is a copy of the personal data Rasikh holds about one pupil, for the pupil's "
         "parent or school. Rasikh processes it for the school, which is the data controller. "
         "Each list is one kind of record: schools_* is the pupil's place in the school, "
         "learning_loop_* are check-ins and answers, reports_* are reports and support plans, "
         "files_objects lists uploaded files (ask the school for the files themselves). "
         "Sign-in secrets are not included. The data is stored in Qatar (Doha region).")

