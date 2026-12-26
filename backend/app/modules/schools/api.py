"""HTTP API of schools (Rasikh WS3). Every endpoint checks the caller's memberships (invariant 7);
a school, class or pupil the caller may not see answers 404, so ids cannot be probed."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    check_origin,
    current_principal,
    get_db,
    get_identity,
    get_limiter,
    limit,
    network_limit,
)
from app.config import Settings, get_settings
from app.core import idempotency
from app.core.ratelimit import RateLimiter
from app.modules.identity.service import IdentityService
from app.modules.policy.labels import label
from app.modules.policy.registry import REGISTRY
from app.modules.policy.resolve import SettingRecord
from app.modules.schools import calendar, service
from app.modules.schools.access import Actor
from app.modules.schools.service import IssuedSignIn, Schools
from app.modules.schools.store import UnknownScope
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

router = APIRouter(prefix="/api/v1/schools", tags=["schools"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)]


def get_schools(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]) -> Schools:
    return Schools(db, identity)


Svc = Annotated[Schools, Depends(get_schools)]
LevelName = Literal["nation", "region", "school", "class"]
Year = Annotated[str, Field(pattern=r"^\d{4}-\d{4}$")]


def _level(name: str) -> Level:
    return Level[name.upper()]


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, (service.NotFound, UnknownScope)):
        return HTTPException(404, "Not found")
    if isinstance(exc, service.Forbidden):
        return HTTPException(403, str(exc))
    if isinstance(exc, (service.NotYet, service.Locked)):
        return HTTPException(409, str(exc))
    if isinstance(exc, service.Invalid):
        return HTTPException(422, str(exc))
    raise exc


def _sign_in(s: IssuedSignIn) -> dict[str, str]:
    return {"pupil_id": str(s.pupil_id), "display_name": s.display_name,
            "username": s.username, "secret": s.secret}


def _once(db: Session, who: Principal, key: str, path: str, body: Any,
          action: Callable[[], tuple[int, dict[str, Any]]], response: Response) -> dict[str, Any]:
    try:
        code, payload = idempotency.run_once(db, who.user.id, key, "POST", path, body, action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except (service.NotFound, service.Forbidden, service.Invalid, UnknownScope) as exc:
        raise _errors(exc) from exc
    response.status_code = code
    return payload


# ---- me -----------------------------------------------------------------------------------

def _pupil_classes(svc: Schools, pupil_id: UUID) -> list[dict[str, Any]]:
    return [{"id": str(c.id), "name": c.name, "grade": c.grade}
            for c in svc.classes_of_pupil(pupil_id)]


@router.get("/me")
def my_memberships(who: Me, svc: Svc) -> dict[str, Any]:
    """The caller's schools, classes, authorities and children, for the home screen, and the
    display settings the web app honours (`experience`)."""
    actor = svc.actor(who.user)
    out: dict[str, Any] = {"rasikh_staff": actor.is_staff, "memberships": [
        {"role": m.role.value, "organisation_id": str(m.organisation_id),
         "scope_level": m.scope_level.name.lower(), "scope_id": str(m.scope_id)}
        for m in actor.memberships]}
    if (name := svc.own_name(who.user.id)) is not None:
        out["name"] = name  # for the account badge: never the sign-in email or username
    pupil = svc.pupil_of(who.user.id)
    if pupil is not None:
        out["pupil"] = {"id": str(pupil.id), "display_name": pupil.display_name,
                        "grade": pupil.grade, "organisation_id": str(pupil.organisation_id),
                        "ai_help": svc.ai_help_allowed(who.user.id),
                        "classes": _pupil_classes(svc, pupil.id)}
    out["children"] = [{"id": str(p.id), "display_name": p.display_name, "grade": p.grade,
                        "organisation_id": str(p.organisation_id),
                        "consent_status": p.consent_status,
                        "classes": _pupil_classes(svc, p.id)}
                       for p in svc.children_of(who.user.id)]
    out["experience"] = svc.experience_for(who.user.id, datetime.now(UTC))
    return out


# ---- Rasikh staff -------------------------------------------------------------------------

class AuthorityIn(BaseModel):
    level: Literal["nation", "region"]
    kind: Literal["nation", "region", "group"]
    name: str = Field(max_length=120)
    name_ar: str | None = Field(default=None, max_length=120)
    parent_id: UUID | None = None


class OrganisationIn(BaseModel):
    name: str = Field(max_length=160)
    name_ar: str | None = Field(default=None, max_length=160)
    nation_id: UUID
    region_id: UUID | None = None
    curriculum_type: str = Field(max_length=16)
    voucher: bool = False
    controller_name: str = Field(max_length=200)


class ReferenceIn(BaseModel):
    region_id: UUID | None = None
    clear_region: bool = False
    curriculum_type: str | None = Field(default=None, max_length=16)
    voucher: bool | None = None


class GrantIn(BaseModel):
    email: str = Field(max_length=320)


class StaffIn(GrantIn):
    role: Literal["school_admin", "school_leader", "teacher", "welfare_team"]
    name: str | None = Field(default=None, max_length=80)


def _org_out(o: service.Organisation) -> dict[str, Any]:
    return {"id": str(o.id), "name": o.name, "name_ar": o.name_ar,
            "nation_id": str(o.nation_id) if o.nation_id else None,
            "region_id": str(o.region_id) if o.region_id else None,
            "curriculum_type": o.curriculum_type, "school_type": o.school_type.value,
            "voucher": o.voucher, "data_controller": o.controller_name}


@router.get("/admin/directory")
def directory(who: Me, svc: Svc) -> dict[str, Any]:
    """Every authority and school Rasikh serves, for Rasikh staff: names, reference data and
    who runs each one. No pupil or class details."""
    try:
        return svc.staff_directory(svc.actor(who.user))
    except service.Forbidden as exc:
        raise _errors(exc) from exc


@router.post("/admin/authorities")
def create_authority(body: AuthorityIn, who: Me, svc: Svc, db: Db, key: IdemKey,
                     response: Response) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        a = svc.create_authority(svc.actor(who.user), level=_level(body.level), kind=body.kind,
                                 name=body.name, name_ar=body.name_ar, parent_id=body.parent_id)
        return 201, {"id": str(a.id), "level": body.level, "kind": a.kind, "name": a.name}
    return _once(db, who, key, "/schools/admin/authorities", body.model_dump(mode="json"),
                 action, response)


@router.post("/admin/organisations")
def create_organisation(body: OrganisationIn, who: Me, svc: Svc, db: Db, key: IdemKey,
                        response: Response) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        o = svc.create_organisation(svc.actor(who.user), **body.model_dump())
        return 201, _org_out(o)
    return _once(db, who, key, "/schools/admin/organisations", body.model_dump(mode="json"),
                 action, response)


@router.put("/admin/organisations/{org_id}/reference")
def update_reference(org_id: UUID, body: ReferenceIn, who: Me, svc: Svc) -> dict[str, Any]:
    region: UUID | None | str = None if body.clear_region else body.region_id or "keep"
    try:
        o = svc.update_reference_data(svc.actor(who.user), org_id, region_id=region,
                                      curriculum_type=body.curriculum_type, voucher=body.voucher)
    except (service.NotFound, service.Forbidden, service.Invalid) as exc:
        raise _errors(exc) from exc
    return _org_out(o)


@router.put("/admin/authorities/{authority_id}/admins")
def grant_authority_admin(authority_id: UUID, body: GrantIn, who: Me, svc: Svc
                          ) -> dict[str, str]:
    try:
        m = svc.grant_authority_admin(svc.actor(who.user), body.email, authority_id)
    except (service.NotFound, service.Forbidden, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"membership_id": str(m.id), "role": m.role}


# ---- authorities (aggregates only) --------------------------------------------------------

@router.get("/authorities/{authority_id}/schools")
def authority_schools(authority_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    try:
        return {"schools": svc.authority_overview(svc.actor(who.user), authority_id)}
    except service.NotFound as exc:
        raise _errors(exc) from exc


# ---- a school -----------------------------------------------------------------------------

@router.get("/orgs/{org_id}")
def school(org_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.actor(who.user)
    try:
        o = svc.school_view(actor, org_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    roles = sorted({m.role.value for m in actor.memberships if m.organisation_id == org_id})
    return {**_org_out(o), "my_roles": roles}


@router.put("/orgs/{org_id}/staff")
def grant_staff(org_id: UUID, body: StaffIn, who: Me, svc: Svc) -> dict[str, str]:
    """Idempotent: granting a role someone already holds returns the same membership."""
    try:
        m = svc.grant_staff(svc.actor(who.user), org_id, body.email, Role(body.role), body.name)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"membership_id": str(m.id), "role": m.role}


@router.get("/orgs/{org_id}/staff")
def list_staff(org_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    try:
        rows = svc.staff(svc.actor(who.user), org_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {"staff": [{"membership_id": str(m.id), "email": e, "name": m.display_name,
                       "role": m.role,
                       "scope_level": Level(m.scope_level).name.lower()} for m, e in rows]}


@router.delete("/orgs/{org_id}/staff/{membership_id}")
def revoke_staff(org_id: UUID, membership_id: UUID, who: Me, svc: Svc) -> dict[str, str]:
    try:
        svc.revoke_membership(svc.actor(who.user), org_id, membership_id)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"status": "revoked"}


class ClassIn(BaseModel):
    name: str = Field(max_length=80)
    grade: int = Field(ge=0, le=12)
    academic_year: Year


def _class_out(c: service.SchoolClass) -> dict[str, Any]:
    return {"id": str(c.id), "organisation_id": str(c.organisation_id), "name": c.name,
            "grade": c.grade, "academic_year": c.academic_year}


@router.post("/orgs/{org_id}/classes")
def create_class(org_id: UUID, body: ClassIn, who: Me, svc: Svc, db: Db, key: IdemKey,
                 response: Response) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        c = svc.create_class(svc.actor(who.user), org_id, body.name, body.grade,
                             body.academic_year)
        return 201, _class_out(c)
    return _once(db, who, key, f"/schools/orgs/{org_id}/classes", body.model_dump(), action,
                 response)


@router.get("/orgs/{org_id}/classes")
def list_classes(org_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """School admins and leaders see every class; a teacher sees only their own."""
    try:
        return {"classes": [_class_out(c)
                            for c in svc.visible_classes(svc.actor(who.user), org_id)]}
    except service.NotFound as exc:
        raise _errors(exc) from exc


class ParentLinkIn(GrantIn):
    pupil_id: UUID


@router.put("/orgs/{org_id}/parent-links")
def link_parent(org_id: UUID, body: ParentLinkIn, who: Me, svc: Svc) -> dict[str, str]:
    try:
        link = svc.link_parent(svc.actor(who.user), org_id, body.email, body.pupil_id)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"link_id": str(link.id)}


@router.delete("/orgs/{org_id}/parent-links/{link_id}")
def unlink_parent(org_id: UUID, link_id: UUID, who: Me, svc: Svc) -> dict[str, str]:
    try:
        svc.unlink_parent(svc.actor(who.user), org_id, link_id)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"status": "removed"}


@router.get("/classes/{class_id}/parent-links")
def class_parent_links(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """Which families of this class are linked, for the class's staff."""
    try:
        rows = svc.parent_links(svc.actor(who.user), class_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {"links": [{"id": str(link.id), "pupil_id": str(link.pupil_id),
                       "parent_id": str(link.parent_user_id), "email": email}
                      for link, email in rows]}


# ---- a class ------------------------------------------------------------------------------

@router.get("/classes/{class_id}")
def class_detail(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.actor(who.user)
    try:
        klass = svc.class_for(actor, class_id)
        pupils = svc.roster(actor, class_id)
        teachers = svc.class_teachers(actor, class_id)
        requests = svc.join_requests(actor, class_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {
        "id": str(klass.id), "organisation_id": str(klass.organisation_id), "name": klass.name,
        "grade": klass.grade, "academic_year": klass.academic_year,
        "can_manage": actor.manages_school(klass.organisation_id),
        "teachers": [{"membership_id": str(i), "email": e, "name": n} for i, e, n in teachers],
        "pupils": [{"id": str(p.id), "display_name": p.display_name, "username": p.username,
                    "generated": p.generated, "consent_status": p.consent_status}
                   for p in pupils],
        "join_requests": [{"id": str(r.id), "display_name": r.display_name,
                           "created_at": r.created_at.isoformat()} for r in requests],
    }


@router.put("/classes/{class_id}/teachers")
def assign_teacher(class_id: UUID, body: GrantIn, who: Me, svc: Svc) -> dict[str, str]:
    try:
        m = svc.assign_teacher(svc.actor(who.user), class_id, body.email)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"membership_id": str(m.id)}


@router.delete("/classes/{class_id}/teachers/{membership_id}")
def unassign_teacher(class_id: UUID, membership_id: UUID, who: Me, svc: Svc) -> dict[str, str]:
    try:
        svc.unassign_teacher(svc.actor(who.user), class_id, membership_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {"status": "removed"}


class GeneratedIn(BaseModel):
    count: int = Field(ge=1, le=service.MAX_GENERATED)


@router.post("/classes/{class_id}/generated-pupils")
def add_generated(class_id: UUID, body: GeneratedIn, who: Me, svc: Svc, db: Db, key: IdemKey,
                  response: Response) -> dict[str, Any]:
    """Demo pupils, clearly marked. Their sign-ins are shown once, here."""
    def action() -> tuple[int, dict[str, Any]]:
        issued = svc.add_generated_pupils(svc.actor(who.user), class_id, body.count)
        return 201, {"sign_ins": [_sign_in(s) for s in issued]}
    return _once(db, who, key, f"/schools/classes/{class_id}/generated-pupils",
                 body.model_dump(), action, response)


class PupilsIn(BaseModel):
    names: list[str] = Field(min_length=1, max_length=service.MAX_GENERATED)


@router.post("/classes/{class_id}/pupils")
def add_pupils(class_id: UUID, body: PupilsIn, who: Me, svc: Svc, db: Db, key: IdemKey,
               response: Response) -> dict[str, Any]:
    """Real pupils, where the school's authority permits them. Sign-ins are shown once; each
    works only after a parent's consent is recorded."""
    def action() -> tuple[int, dict[str, Any]]:
        issued = svc.add_pupils(svc.actor(who.user), class_id, body.names)
        return 201, {"sign_ins": [_sign_in(s) for s in issued]}
    return _once(db, who, key, f"/schools/classes/{class_id}/pupils", body.model_dump(),
                 action, response)


@router.post("/classes/{class_id}/join-codes")
def new_join_code(class_id: UUID, who: Me, svc: Svc, db: Db, key: IdemKey,
                  response: Response) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        code, expires = svc.create_join_code(svc.actor(who.user), class_id)
        return 201, {"code": code, "expires_at": expires.isoformat()}
    return _once(db, who, key, f"/schools/classes/{class_id}/join-codes", None, action, response)


@router.delete("/classes/{class_id}/join-codes")
def revoke_join_codes(class_id: UUID, who: Me, svc: Svc) -> dict[str, int]:
    try:
        return {"revoked": svc.revoke_join_codes(svc.actor(who.user), class_id)}
    except service.NotFound as exc:
        raise _errors(exc) from exc


class ExpectedIn(BaseModel):
    names: list[str] = Field(min_length=1, max_length=60)


@router.post("/classes/{class_id}/expected-pupils")
def add_expected(class_id: UUID, body: ExpectedIn, who: Me, svc: Svc, db: Db, key: IdemKey,
                 response: Response) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        return 201, {"added": svc.add_expected(svc.actor(who.user), class_id, body.names)}
    return _once(db, who, key, f"/schools/classes/{class_id}/expected-pupils",
                 body.model_dump(), action, response)


class DecisionIn(BaseModel):
    approve: bool


@router.put("/classes/{class_id}/join-requests/{request_id}")
def decide_join(class_id: UUID, request_id: UUID, body: DecisionIn, who: Me, svc: Svc
                ) -> dict[str, str]:
    try:
        status = svc.decide_join(svc.actor(who.user), class_id, request_id, body.approve)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"status": status}


@router.post("/pupils/{pupil_id}/reset-sign-in")
def reset_sign_in(pupil_id: UUID, who: Me, svc: Svc, db: Db, key: IdemKey,
                  response: Response) -> dict[str, Any]:
    """A new secret for a pupil, shown once. Signs the pupil out everywhere; audited."""
    def action() -> tuple[int, dict[str, Any]]:
        return 200, _sign_in(svc.reset_sign_in(svc.actor(who.user), pupil_id))
    return _once(db, who, key, f"/schools/pupils/{pupil_id}/reset-sign-in", None, action,
                 response)


@router.post("/pupils/{pupil_id}/leave")
def pupil_leaves(pupil_id: UUID, who: Me, svc: Svc) -> dict[str, str]:
    """The pupil left the school: sign-in stops now; data is erased after the retention period."""
    try:
        svc.leave(svc.actor(who.user), pupil_id)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {"status": "left"}


class SchoolConsentIn(BaseModel):
    give: bool
    reference: str | None = Field(default=None, max_length=80)


@router.put("/pupils/{pupil_id}/consent")
def school_consent(pupil_id: UUID, body: SchoolConsentIn, who: Me, svc: Svc) -> dict[str, str]:
    """A school admin records a signed consent form (where forms are allowed) or a withdrawal."""
    try:
        status = svc.school_consent(svc.actor(who.user), pupil_id, body.give, body.reference)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"consent_status": status}


class ParentConsentIn(BaseModel):
    give: bool


@router.put("/children/{pupil_id}/consent")
def parent_consent(pupil_id: UUID, body: ParentConsentIn, who: Me, svc: Svc) -> dict[str, str]:
    """A parent the school linked to this pupil gives or withdraws consent. Withdrawing stops
    the pupil's sign-in at once and erases their data at the next nightly run."""
    try:
        status = svc.parent_consent(who.user.id, pupil_id, body.give)
    except (service.NotFound, service.Invalid) as exc:
        raise _errors(exc) from exc
    return {"consent_status": status}


# ---- pupils joining and signing in (no account yet) ---------------------------------------

class JoinIn(BaseModel):
    code: str = Field(min_length=4, max_length=16)
    display_name: str = Field(max_length=60)


class TicketIn(BaseModel):
    ticket: str = Field(min_length=16, max_length=128)


class PupilSignInIn(BaseModel):
    username: str = Field(min_length=3, max_length=24)
    secret: str = Field(min_length=4, max_length=32)


@router.post("/join",
             dependencies=[network_limit("class-join", failures=30, seconds=3600)])
def request_join(body: JoinIn, svc: Svc) -> dict[str, str]:
    try:
        ticket, status = svc.request_join(body.code, body.display_name)
    except (service.Forbidden, service.Invalid, service.NotYet) as exc:
        raise _errors(exc) from exc
    return {"ticket": ticket, "status": status}


@router.post("/join/collect",
             dependencies=[network_limit("class-join-collect", failures=60, seconds=3600,
                                         total=20_000)])
def collect_join(body: TicketIn, svc: Svc
                 ) -> dict[str, Any]:
    try:
        status, issued = svc.collect_join(body.ticket)
    except service.NotFound as exc:
        raise _errors(exc) from exc
    return {"status": status, "sign_in": _sign_in(issued) if issued else None}


@router.post("/pupil-sign-in",
             dependencies=[network_limit("pupil-sign-in", failures=120)])
def pupil_sign_in(body: PupilSignInIn, request: Request, response: Response, svc: Svc,
                  limiter: Limiter, settings: Annotated[Settings, Depends(get_settings)]
                  ) -> dict[str, Any]:
    limit(request, limiter, "pupil-sign-in-user", body.username.lower(), 10, 900)
    try:
        user = svc.pupil_sign_in(body.username, body.secret)
    except service.Forbidden as exc:
        raise _errors(exc) from exc
    issued = svc.identity.start_session(user)
    response.set_cookie(settings.session_cookie_name, issued.token, httponly=True,
                        secure=settings.cookie_secure, samesite="lax",
                        max_age=settings.session_ttl_days * 86400, path="/")
    return {"csrf_token": issued.csrf,
            "user": {"id": str(user.id), "role": user.role, "locale": user.locale}}


# ---- policy settings ----------------------------------------------------------------------

def _rec(r: SettingRecord | None) -> dict[str, Any] | None:
    if r is None:
        return None
    return {"value": r.value, "locked": r.locked, "minimum": r.minimum, "maximum": r.maximum,
            "choices": None if r.choices is None else list(r.choices)}


@router.get("/settings/{level}/{scope_id}")
def settings_view(level: LevelName, scope_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """Every registered setting as it applies here: value, where it comes from, locks and the
    range left for this level, and what this level itself has set."""
    lvl = _level(level)
    try:
        _, resolved, own = svc.settings_view(svc.actor(who.user), lvl, scope_id)
    except (service.NotFound, UnknownScope) as exc:
        raise _errors(exc) from exc
    out = []
    for r in resolved:
        d = REGISTRY.get(r.key)
        mine = own.get(r.key)
        out.append({
            "key": r.key, **label(r.key), "description": d.description,
            "class": d.setting_class.value,
            "type": d.type.__name__, "value": r.value, "source": r.source.name.lower(),
            "locked_at": r.locked_at.name.lower() if r.locked_at else None,
            "minimum": r.minimum, "maximum": r.maximum,
            "choices": None if r.choices is None else list(r.choices),
            "locally_configured": r.locally_configured,
            "this_level_may_set": lvl in d.levels and (r.locked_at is None or r.locked_at >= lvl),
            "set_here": None if mine is None else {
                "value": None if mine.value is None else mine.value["v"], "locked": mine.locked,
                "minimum": mine.minimum, "maximum": mine.maximum, "choices": mine.choices},
        })
    return {"level": level, "scope_id": str(scope_id), "settings": out}


class SettingIn(BaseModel):
    value: bool | int | str | None = None
    locked: bool = False
    minimum: int | None = None
    maximum: int | None = None
    choices: list[bool | int | str] | None = None
    reason: str | None = Field(default=None, max_length=300)


@router.put("/settings/{level}/{scope_id}/{key}")
def set_setting(level: LevelName, scope_id: UUID, key: str, body: SettingIn, who: Me,
                svc: Svc) -> dict[str, Any]:
    """Set, lock, narrow or clear (all empty) one setting at one level. Idempotent."""
    try:
        change = svc.set_setting(
            svc.actor(who.user), key, _level(level), scope_id, body.value, locked=body.locked,
            minimum=body.minimum, maximum=body.maximum,
            choices=None if body.choices is None else tuple(body.choices), reason=body.reason)
    except (service.NotFound, service.Invalid, UnknownScope) as exc:
        raise _errors(exc) from exc
    return {"key": key, "old": _rec(change.old), "new": _rec(change.new),
            "changed": change.old != change.new}


@router.get("/settings/{level}/{scope_id}/{key}/history")
def setting_history(level: LevelName, scope_id: UUID, key: str, who: Me, svc: Svc
                    ) -> dict[str, Any]:
    try:
        rows = svc.setting_history(svc.actor(who.user), key, _level(level), scope_id)
    except (service.NotFound, UnknownScope) as exc:
        raise _errors(exc) from exc
    names = svc.emails_of({c.actor_id for c in rows})
    return {"history": [{"old": _rec(c.old), "new": _rec(c.new), "actor_id": str(c.actor_id),
                         "by": names.get(c.actor_id), "at": c.at.isoformat(),
                         "reason": c.reason} for c in rows]}


# ---- calendars ----------------------------------------------------------------------------

class TermBody(BaseModel):
    name: str = Field(max_length=60)
    name_ar: str | None = Field(default=None, max_length=60)
    starts_on: date
    ends_on: date


class CalendarIn(BaseModel):
    structure: Literal["two_semesters", "three_terms", "custom"]
    locked: bool = False
    terms: list[TermBody] = Field(min_length=1, max_length=6)


CalLevel = Literal["nation", "region", "school"]


def _cal_out(c: calendar.EffectiveCalendar | None, year: str) -> dict[str, Any]:
    if c is None:
        return {"academic_year": year, "calendar": None}
    return {"academic_year": year, "calendar": {
        "structure": c.structure, "source": c.source.name.lower(),
        "locked_at": c.locked_at.name.lower() if c.locked_at else None,
        "terms": [{"seq": t.seq, "name": t.name, "name_ar": t.name_ar,
                   "starts_on": t.starts_on.isoformat(), "ends_on": t.ends_on.isoformat()}
                  for t in c.terms]}}


@router.get("/calendars/{level}/{scope_id}/{year}")
def get_calendar(level: CalLevel, scope_id: UUID, year: str, who: Me, svc: Svc
                 ) -> dict[str, Any]:
    """The calendar that applies here for a school year, and which level it comes from."""
    try:
        cal = svc.calendar_for(svc.actor(who.user), _level(level), scope_id, year)
    except (service.NotFound, service.Invalid, UnknownScope) as exc:
        raise _errors(exc) from exc
    return _cal_out(cal, year)


@router.put("/calendars/{level}/{scope_id}/{year}")
def put_calendar(level: CalLevel, scope_id: UUID, year: str, body: CalendarIn, who: Me,
                 svc: Svc) -> dict[str, Any]:
    terms = [calendar.TermIn(t.name, t.starts_on, t.ends_on, t.name_ar) for t in body.terms]
    actor: Actor = svc.actor(who.user)
    try:
        changed = svc.set_calendar(actor, _level(level), scope_id, year, body.structure, terms,
                                   locked=body.locked)
        cal = svc.calendar_for(actor, _level(level), scope_id, year)
    except (service.NotFound, service.Invalid, UnknownScope) as exc:
        raise _errors(exc) from exc
    return {**_cal_out(cal, year), "changed": changed}


@router.delete("/calendars/{level}/{scope_id}/{year}")
def delete_calendar(level: CalLevel, scope_id: UUID, year: str, who: Me, svc: Svc
                    ) -> dict[str, bool]:
    try:
        return {"removed": svc.remove_calendar(svc.actor(who.user), _level(level), scope_id,
                                               year)}
    except (service.NotFound, UnknownScope) as exc:
        raise _errors(exc) from exc
