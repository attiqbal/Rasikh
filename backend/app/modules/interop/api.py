"""HTTP API of interop (Rasikh 2031, B10): CASE, QTI, LTI 1.3, Open Badges and the agent API.

Anything a caller may not see answers 404 (invariant 7). Refusals by a setting or rule answer
422 with a message for the person. Agent calls and LTI launches are logged even when refused
(the log is committed before the error goes back).
"""

import hashlib
from collections.abc import Callable
from typing import Annotated, Any, NoReturn
from urllib.parse import parse_qs
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, cookie_seconds
from app.modules.identity.sso_service import StaffSignIn
from app.modules.interop import access as acc
from app.modules.interop import case
from app.modules.interop.agents import SCOPES, AgentDenied, AgentService
from app.modules.interop.badges import BadgeService
from app.modules.interop.keys import api_base, keys_for
from app.modules.interop.lti import HttpJwks, JwksSource, LtiService
from app.modules.interop.models import AgentClient, LtiUserLink, QtiItem
from app.modules.interop.service import InteropService
from app.modules.schools import service as schools_service
from app.modules.schools.service import Schools
from app.modules.standards.service import FrameworkExport

router = APIRouter(prefix="/api/v1/interop", tags=["interop"],
                   dependencies=[Depends(check_origin)])
# Server-to-server and cross-site entry points: no browser origin check, their own auth.
public_router = APIRouter(tags=["interop public"])

Db = Annotated[Session, Depends(get_db)]
Me = Annotated[Principal, Depends(current_principal)]
Conf = Annotated[Settings, Depends(get_settings)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_access(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]) -> acc.Access:
    return acc.Access(db, Schools(db, identity))


AccessDep = Annotated[acc.Access, Depends(get_access)]
_JWKS = HttpJwks()


def get_jwks() -> JwksSource:
    return _JWKS


def get_lti(db: Db, a: AccessDep, settings: Conf,
            jwks: Annotated[JwksSource, Depends(get_jwks)]) -> LtiService:
    key = hashlib.sha256(b"lti-subject:" + keys_for(settings).lti_public_jwk["n"].encode())
    return LtiService(db, a, jwks, api_base(settings), key.digest(),
                      web_base=settings.public_base_url.rstrip("/"))


def get_badges(db: Db, a: AccessDep, settings: Conf) -> BadgeService:
    return BadgeService(db, a, keys_for(settings), api_base(settings))


Lti = Annotated[LtiService, Depends(get_lti)]
Badges = Annotated[BadgeService, Depends(get_badges)]


def _fail(exc: Exception) -> NoReturn:
    if isinstance(exc, acc.NotFound):
        raise HTTPException(404, "Not found") from exc
    if isinstance(exc, acc.Refused):
        raise HTTPException(422, str(exc)) from exc
    raise exc


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (acc.NotFound, acc.Refused) as exc:
        _fail(exc)


# ---- CASE (public: the standards are published documents) --------------------------------

_PACKAGES: dict[tuple[str, str, str], dict[str, Any]] = {}


def _cached_package(ex: FrameworkExport, base: str) -> dict[str, Any]:
    """Packages are deterministic per (framework, file hash, base URL), so they are kept."""
    key = (ex.framework.code, ex.content_hash, base)
    if key not in _PACKAGES:
        if len(_PACKAGES) > 32:
            _PACKAGES.clear()
        _PACKAGES[key] = case.build_package(ex, base)
    return _PACKAGES[key]


@public_router.get("/ims/case/v1p0/CFDocuments")
def case_documents(db: Db, a: AccessDep, settings: Conf) -> dict[str, Any]:
    svc = InteropService(db, a)
    return {"CFDocuments": [case.document_summary(ex, api_base(settings))
                            for ex in svc.case_frameworks()]}


@public_router.get("/ims/case/v1p0/CFDocuments/{sourced_id}")
def case_document(sourced_id: str, db: Db, a: AccessDep, settings: Conf) -> dict[str, Any]:
    ex = _call(lambda: InteropService(db, a).case_export(sourced_id))
    return case.document_summary(ex, api_base(settings))


@public_router.get("/ims/case/v1p0/CFPackages/{sourced_id}")
def case_package(sourced_id: str, db: Db, a: AccessDep, settings: Conf) -> dict[str, Any]:
    ex = _call(lambda: InteropService(db, a).case_export(sourced_id))
    return _cached_package(ex, api_base(settings))


@public_router.get("/ims/case/v1p0/CFItems/{sourced_id}")
def case_item(sourced_id: str, db: Db, a: AccessDep, settings: Conf) -> dict[str, Any]:
    for ex in InteropService(db, a).case_frameworks():
        for item in _cached_package(ex, api_base(settings))["CFItems"]:
            if item["identifier"] == sourced_id:
                return dict(item)
    raise HTTPException(404, "Not found")


@router.get("/case/{framework_code}/download")
def case_download(framework_code: str, who: Me, db: Db, a: AccessDep, settings: Conf,
                  response: Response) -> dict[str, Any]:
    svc = InteropService(db, a)
    ex = _call(lambda: svc.case_export(case.ident(framework_code)))
    svc.log_case_download(ex, who.user.id)
    response.headers["Content-Disposition"] = f'attachment; filename="{framework_code}.case.json"'
    return _cached_package(ex, api_base(settings))


# ---- QTI -----------------------------------------------------------------------------------

@router.post("/schools/{org_id}/qti/imports", status_code=201)
async def qti_import(org_id: UUID, request: Request, who: Me, db: Db, a: AccessDep,
                     filename: Annotated[str, Query(min_length=1, max_length=200)]
                     ) -> dict[str, Any]:
    data = await request.body()
    svc = InteropService(db, a)

    def run() -> dict[str, Any]:
        r = svc.import_qti(a.actor(who.user), org_id, filename, data)
        return {"id": str(r.id), "items_found": r.items_found, "items_staged": r.items_staged,
                "errors": r.errors}
    return await run_in_threadpool(lambda: _call(run))


@router.get("/schools/{org_id}/qti/items")
def qti_items(org_id: UUID, who: Me, db: Db, a: AccessDep,
              status: Annotated[str, Query(pattern="^(staged|accepted|rejected)$")] = "staged"
              ) -> dict[str, Any]:
    svc = InteropService(db, a)
    rows = _call(lambda: svc.staged(a.actor(who.user), org_id, status))
    return {"items": [svc.item_view(r, with_key=True) for r in rows]}


class ReviewIn(BaseModel):
    accept: bool


@router.post("/qti/items/{item_id}/review")
def qti_review(item_id: UUID, body: ReviewIn, who: Me, db: Db, a: AccessDep,
               _key: IdemKey) -> dict[str, Any]:
    svc = InteropService(db, a)
    row = _call(lambda: svc.review(a.actor(who.user), item_id, body.accept))
    return svc.item_view(row, with_key=True)


class TagsIn(BaseModel):
    framework_code: str = Field(max_length=64)
    standard_codes: list[str] = Field(min_length=1, max_length=40)


@router.put("/qti/items/{item_id}/standards")
def qti_tags(item_id: UUID, body: TagsIn, who: Me, db: Db, a: AccessDep) -> dict[str, Any]:
    svc = InteropService(db, a)
    row = _call(lambda: svc.set_standards(a.actor(who.user), item_id, body.framework_code,
                                          body.standard_codes))
    return svc.item_view(row, with_key=True)


@router.get("/schools/{org_id}/qti/export")
def qti_export_school(org_id: UUID, who: Me, db: Db, a: AccessDep) -> Response:
    data = _call(lambda: InteropService(db, a).export_school_items(a.actor(who.user), org_id))
    return Response(data, media_type="application/zip", headers={
        "Content-Disposition": 'attachment; filename="rasikh-qti.zip"'})


class EngineExportIn(BaseModel):
    version_ids: list[UUID] = Field(min_length=1, max_length=500)


@router.post("/qti/engine-export")
def qti_export_engine(body: EngineExportIn, who: Me, db: Db, a: AccessDep) -> Response:
    data = _call(lambda: InteropService(db, a).export_engine_items(a.actor(who.user),
                                                                    body.version_ids))
    return Response(data, media_type="application/zip", headers={
        "Content-Disposition": 'attachment; filename="rasikh-qti.zip"'})


# ---- LTI 1.3 -------------------------------------------------------------------------------

@public_router.get("/api/v1/interop/lti/jwks")
def lti_jwks(settings: Conf) -> dict[str, Any]:
    return {"keys": [keys_for(settings).lti_public_jwk]}


async def _params(request: Request) -> dict[str, str]:
    if request.method == "GET":
        return dict(request.query_params)
    body = (await request.body())[:20_000].decode("utf-8", "replace")
    return {k: v[0] for k, v in parse_qs(body).items()}


@public_router.api_route("/api/v1/interop/lti/login", methods=["GET", "POST"])
async def lti_login(request: Request, lti: Lti) -> RedirectResponse:
    params = await _params(request)

    def run() -> str:
        url = lti.login(params).url
        lti.db.commit()
        return url
    url = await run_in_threadpool(lambda: _call(run))
    return RedirectResponse(url, status_code=302)


@public_router.post("/api/v1/interop/lti/launch")
async def lti_launch(request: Request, lti: Lti, settings: Conf) -> RedirectResponse:
    params = await _params(request)

    def run() -> str:
        try:
            result = lti.launch(params.get("state", ""), params.get("id_token", ""))
        except acc.Refused:
            lti.db.commit()  # keep the audit row and the used state
            raise
        lti.db.commit()
        return result.handoff
    code = await run_in_threadpool(lambda: _call(run))
    # The code travels in the fragment: never sent to a server, never in access logs.
    return RedirectResponse(f"{settings.public_base_url.rstrip('/')}/lti/continue#code={code}",
                            status_code=303)


class HandoffIn(BaseModel):
    code: str = Field(min_length=20, max_length=100)


def _signed_in(response: Response, settings: Settings, identity: IdentityService,
               user: User, path: str) -> dict[str, Any]:
    # Staff arriving from the school's LMS get the same sign-in length as at the front door.
    issued = StaffSignIn(identity.db, identity, settings).start(user)
    response.set_cookie(settings.session_cookie_name, issued.token, httponly=True,
                        secure=settings.cookie_secure, samesite="lax",
                        max_age=cookie_seconds(issued, settings), path="/")
    return {"status": "signed_in", "csrf_token": issued.csrf, "path": path,
            "user": {"id": str(user.id), "role": user.role, "locale": user.locale}}


@public_router.post("/api/v1/interop/lti/session", dependencies=[Depends(check_origin)])
def lti_session(body: HandoffIn, response: Response, lti: Lti, settings: Conf,
                identity: Annotated[IdentityService, Depends(get_identity)]) -> dict[str, Any]:
    user, path = _call(lambda: lti.open_session(body.code))
    if user is None:
        return {"status": "sign_in_to_link", "path": path}
    return _signed_in(response, settings, identity, user, path)


@router.post("/lti/link")
def lti_link(body: HandoffIn, who: Me, lti: Lti) -> dict[str, Any]:
    path = _call(lambda: lti.link_after_sign_in(body.code, who.user))
    return {"status": "linked", "path": path}


class PlatformIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    issuer: str = Field(max_length=255)
    client_id: str = Field(min_length=1, max_length=255)
    deployment_ids: list[str] = Field(min_length=1, max_length=20)
    auth_login_url: str = Field(max_length=500)
    jwks_url: str = Field(max_length=500)


def _platform(p: Any) -> dict[str, Any]:
    return {"id": str(p.id), "name": p.name, "issuer": p.issuer, "client_id": p.client_id,
            "deployment_ids": p.deployment_ids, "status": p.status}


@router.post("/schools/{org_id}/lti/platforms", status_code=201)
def lti_register(org_id: UUID, body: PlatformIn, who: Me, lti: Lti, a: AccessDep,
                 _key: IdemKey) -> dict[str, Any]:
    p = _call(lambda: lti.register_platform(a.actor(who.user), org_id, **body.model_dump()))
    return {**_platform(p), "tool": lti.tool_configuration()}


@router.get("/schools/{org_id}/lti/platforms")
def lti_platforms(org_id: UUID, who: Me, lti: Lti, a: AccessDep) -> dict[str, Any]:
    rows = _call(lambda: lti.platforms(a.actor(who.user), org_id))
    return {"enabled": a.setting(org_id, "interop.lti_enabled") is True,
            "platforms": [_platform(p) for p in rows], "tool": lti.tool_configuration()}


@router.post("/lti/platforms/{platform_id}/disable")
def lti_disable(platform_id: UUID, who: Me, lti: Lti, a: AccessDep) -> dict[str, str]:
    _call(lambda: lti.disable_platform(a.actor(who.user), platform_id))
    return {"status": "disabled"}


class LinkIn(BaseModel):
    subject: str = Field(min_length=1, max_length=255)
    person_id: UUID


@router.post("/lti/platforms/{platform_id}/links", status_code=201)
def lti_admin_link(platform_id: UUID, body: LinkIn, who: Me, lti: Lti, a: AccessDep, db: Db,
                   _key: IdemKey) -> dict[str, str]:
    user = db.get(User, body.person_id)
    if user is None:
        raise HTTPException(404, "Not found")
    row = _call(lambda: lti.link_user(a.actor(who.user), platform_id, body.subject, user))
    return {"id": str(row.id)}


@router.delete("/lti/links/{link_id}", status_code=204)
def lti_unlink(link_id: UUID, who: Me, lti: Lti, a: AccessDep) -> Response:
    _call(lambda: lti.unlink(a.actor(who.user), link_id))
    return Response(status_code=204)


@router.get("/lti/platforms/{platform_id}/links")
def lti_links(platform_id: UUID, who: Me, lti: Lti, a: AccessDep, db: Db) -> dict[str, Any]:
    _call(lambda: lti.platforms(a.actor(who.user), _platform_org(db, platform_id)))
    rows = db.scalars(select(LtiUserLink).where(LtiUserLink.platform_id == platform_id))
    return {"links": [{"id": str(r.id), "subject": r.subject, "person_id": str(r.person_id)}
                      for r in rows]}


def _platform_org(db: Session, platform_id: UUID) -> UUID:
    from app.modules.interop.models import LtiPlatform

    p = db.get(LtiPlatform, platform_id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.organisation_id


# ---- Open Badges 3.0 and the learner passport ----------------------------------------------

class AchievementIn(BaseModel):
    framework_code: str = Field(max_length=64)
    standard_code: str = Field(max_length=32)
    name_ar: str | None = Field(default=None, max_length=200)
    name_en: str | None = Field(default=None, max_length=200)
    criteria_ar: str | None = Field(default=None, max_length=1000)
    criteria_en: str | None = Field(default=None, max_length=1000)


@router.post("/schools/{org_id}/badges/achievements", status_code=201)
def badge_define(org_id: UUID, body: AchievementIn, who: Me, b: Badges, a: AccessDep,
                 _key: IdemKey) -> dict[str, Any]:
    row = _call(lambda: b.define(a.actor(who.user), org_id, **body.model_dump()))
    return {"id": str(row.id), **b.achievement_json(row)}


@router.get("/schools/{org_id}/badges/achievements")
def badge_list(org_id: UUID, who: Me, b: Badges, a: AccessDep) -> dict[str, Any]:
    rows = _call(lambda: b.achievements(a.actor(who.user), org_id))
    return {"enabled": a.setting(org_id, "interop.badges_enabled") is True,
            "achievements": [{"id": str(r.id), "standard_code": r.standard_code,
                              "name_ar": r.name_ar, "name_en": r.name_en} for r in rows]}


class AwardIn(BaseModel):
    pupil_id: UUID
    evidence_source: str = Field(max_length=12)
    evidence_ref: str | None = Field(default=None, max_length=100)


@router.get("/classes/{class_id}/badges")
def badge_class(class_id: UUID, who: Me, b: Badges, a: AccessDep) -> dict[str, Any]:
    try:
        return b.class_awards(a.actor(who.user), class_id)
    except schools_service.NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.post("/badges/achievements/{achievement_id}/awards", status_code=201)
def badge_award(achievement_id: UUID, body: AwardIn, who: Me, b: Badges, a: AccessDep,
                _key: IdemKey) -> dict[str, Any]:
    row = _call(lambda: b.award(a.actor(who.user), achievement_id, body.pupil_id,
                                evidence_source=body.evidence_source,
                                evidence_ref=body.evidence_ref))
    return {"id": str(row.id), "awarded_at": row.awarded_at.isoformat()}


class RevokeIn(BaseModel):
    reason: str = Field(min_length=1, max_length=200)


@router.post("/badges/awards/{award_id}/revoke")
def badge_revoke(award_id: UUID, body: RevokeIn, who: Me, b: Badges, a: AccessDep
                 ) -> dict[str, Any]:
    row = _call(lambda: b.revoke(a.actor(who.user), award_id, body.reason))
    return b.status(row.id)


@router.get("/passport/{pupil_id}")
def passport(pupil_id: UUID, who: Me, b: Badges) -> dict[str, Any]:
    return {"badges": _call(lambda: b.passport(who.user, pupil_id))}


@router.get("/badges/awards/{award_id}/credential")
def badge_credential(award_id: UUID, who: Me, b: Badges) -> Response:
    token = _call(lambda: b.credential(who.user, award_id))
    return Response(token, media_type="application/vc+jwt", headers={
        "Content-Disposition": f'attachment; filename="badge-{award_id}.jwt"'})


@public_router.get("/api/v1/interop/badges/issuers/{org_id}")
def badge_issuer(org_id: UUID, b: Badges) -> dict[str, Any]:
    return _call(lambda: b.issuer_json(org_id))


@public_router.get("/api/v1/interop/badges/achievements/{achievement_id}")
def badge_achievement(achievement_id: UUID, b: Badges) -> dict[str, Any]:
    return _call(lambda: b.public_achievement(achievement_id))


@public_router.get("/api/v1/interop/badges/credentials/{award_id}/status")
def badge_status(award_id: UUID, b: Badges) -> dict[str, Any]:
    return _call(lambda: b.status(award_id))


# ---- agent API: registration (school admin) ------------------------------------------------

class AgentIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    purpose: str = Field(min_length=1, max_length=300)
    scopes: list[str] = Field(min_length=1, max_length=10)


def _agent(c: AgentClient) -> dict[str, Any]:
    return {"id": str(c.id), "name": c.name, "purpose": c.purpose, "scopes": c.scopes,
            "expires_at": c.expires_at.isoformat(),
            "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None}


@router.get("/agents/scopes")
def agent_scopes() -> dict[str, Any]:
    return {"scopes": SCOPES}


@router.post("/schools/{org_id}/agents", status_code=201)
def agent_register(org_id: UUID, body: AgentIn, who: Me, db: Db, a: AccessDep,
                   _key: IdemKey) -> dict[str, Any]:
    svc = AgentService(db, a)
    actor = a.actor(who.user)
    live = _call(lambda: svc.clients(actor, org_id))
    if any(c.name == body.name.strip() and c.revoked_at is None for c in live):
        raise HTTPException(409, "An agent with this name is already registered")
    issued = _call(lambda: svc.register(actor, org_id, name=body.name, purpose=body.purpose,
                                        scopes=body.scopes))
    return {**_agent(issued.client), "token": issued.token,
            "note": "Copy the token now: Rasikh shows it once and keeps only a hash."}


@router.get("/schools/{org_id}/agents")
def agent_list(org_id: UUID, who: Me, db: Db, a: AccessDep) -> dict[str, Any]:
    rows = _call(lambda: AgentService(db, a).clients(a.actor(who.user), org_id))
    return {"enabled": a.setting(org_id, "interop.agent_api_enabled") is True,
            "agents": [_agent(c) for c in rows]}


@router.post("/agents/{client_id}/revoke")
def agent_revoke(client_id: UUID, who: Me, db: Db, a: AccessDep) -> dict[str, Any]:
    return _agent(_call(lambda: AgentService(db, a).revoke(a.actor(who.user), client_id)))


@router.get("/agents/{client_id}/calls")
def agent_calls(client_id: UUID, who: Me, db: Db, a: AccessDep) -> dict[str, Any]:
    rows = _call(lambda: AgentService(db, a).calls(a.actor(who.user), client_id))
    return {"calls": [{"scope": r.scope, "route": r.route, "status": r.status_code,
                       "at": r.at.isoformat()} for r in rows]}


# ---- agent API: the calls agents make (bearer token, read-only) ---------------------------

agent_router = APIRouter(prefix="/api/v1/agent", tags=["agent api"])


def _agent_for(scope: str, route: str) -> Callable[..., AgentClient]:
    def dep(db: Db, a: AccessDep,
            authorization: Annotated[str | None, Header()] = None) -> AgentClient:
        svc = AgentService(db, a)
        try:
            return svc.authenticate(authorization, scope, route)
        except AgentDenied as exc:
            db.commit()  # keep the log of the refused call
            raise HTTPException(exc.status, "Not allowed",
                                headers={"WWW-Authenticate": "Bearer"}) from exc
    return dep


@agent_router.get("/standards")
def agent_standards(client: Annotated[AgentClient, Depends(_agent_for(
        "standards:read", "GET /api/v1/agent/standards"))], db: Db, a: AccessDep,
        settings: Conf) -> dict[str, Any]:
    return {"CFDocuments": [case.document_summary(ex, api_base(settings))
                            for ex in InteropService(db, a).case_frameworks()]}


@agent_router.get("/classes")
def agent_classes(client: Annotated[AgentClient, Depends(_agent_for(
        "classes:read", "GET /api/v1/agent/classes"))], a: AccessDep) -> dict[str, Any]:
    out = []
    for c in a.schools.classes(client.organisation_id):
        out.append({"id": str(c.id), "name": c.name, "grade": c.grade,
                    "academic_year": c.academic_year,
                    "pupils": len(a.schools.pupils_in(c.id))})
    return {"classes": out}


@agent_router.get("/items")
def agent_items(client: Annotated[AgentClient, Depends(_agent_for(
        "items:read", "GET /api/v1/agent/items"))], db: Db) -> dict[str, Any]:
    rows = db.scalars(select(QtiItem).where(QtiItem.organisation_id == client.organisation_id,
                                            QtiItem.status == "accepted")
                      .order_by(QtiItem.identifier))
    return {"items": [InteropService.item_view(r, with_key=False) for r in rows]}
