"""Privacy endpoints (application layer): a full copy of a student's or an account's data,
closing the account, and what changes at 18. They sit here because the copy and the erasure
reach into every module's data. Ownership is checked on every call (invariant 7): a student's
data is reachable only by the guardian or, from 18, by the student.
"""

from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import (
    Principal,
    check_origin,
    current_principal,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.modules.ai_gateway import tutor
from app.modules.billing.models import Grant
from app.modules.identity.retention import AccountRetention, day
from app.modules.identity.school_sign_in import is_school_pupil, own_sign_in
from app.modules.identity.service import AuthError, IdentityService, InvalidInput, NotFound
from app.privacy import export

router = APIRouter(prefix="/api/v1", tags=["privacy"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Identity = Annotated[IdentityService, Depends(get_identity)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]


class CloseIn(BaseModel):
    password: Annotated[str, Field(max_length=256)] = ""
    confirm: Annotated[str, Field(pattern="^CLOSE$")]


class KeepIn(BaseModel):
    keep: bool


def _download(response: Response, name: str) -> None:
    response.headers["Content-Disposition"] = f'attachment; filename="{name}"'
    response.headers["Cache-Control"] = "no-store"


@router.get("/students/{student_id}/export")
def export_student(student_id: UUID, request: Request, response: Response, who: Me,
                   identity: Identity, limiter: Limiter) -> dict[str, Any]:
    """Everything held about one student. Reading changes nothing, so it is safe to repeat."""
    limit(request, limiter, "export", str(who.user.id), 30, 3600)
    try:
        summary = identity.export_student(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    _download(response, "rasikh-student-data.json")
    return {**summary, **export.student_export(identity.db, student_id)}


@router.get("/account/export")
def export_account(request: Request, response: Response, who: Me, identity: Identity,
                   limiter: Limiter) -> dict[str, Any]:
    """The account holder's own record and every student whose data they decide about."""
    limit(request, limiter, "export", str(who.user.id), 30, 3600)
    mine = [p.id for p in identity.list_students(who.user)
            if p.guardian_user_id == who.user.id
            or (p.age_band == "18+" and p.login_user_id == who.user.id)]
    _download(response, "rasikh-account-data.json")
    return export.account_export(identity.db, who.user.id, mine)


@router.get("/account/close-check")
def close_check(who: Me, identity: Identity) -> dict[str, Any]:
    """What closing would do besides deleting data: paid access that would end, and whether
    this person can close the account at all (staff, children and school pupils cannot)."""
    accounts = AccountRetention(identity)
    now = datetime.now(UTC)
    ids = [p.id for p in identity.list_students(who.user)
           if p.guardian_user_id == who.user.id]
    grants = list(identity.db.scalars(select(Grant).where(
        Grant.student_profile_id.in_(ids), Grant.revoked_at.is_(None),
        (Grant.ends_at.is_(None)) | (Grant.ends_at > now)))) if ids else []
    pupil = is_school_pupil(identity.db, who.user.id)
    can = (who.user.role in ("guardian", "student") and not pupil
           and not accounts.is_child_login(who.user))
    reason = None
    if who.user.role not in ("guardian", "student"):
        reason = "staff"
    elif pupil:
        reason = "school"
    elif not can:
        reason = "child"
    return {"can_close": can, "reason": reason,
            "active_packages": [{"name": g.package_name, "source": g.source,
                                 "paid": g.paid_cents > 0,
                                 "ends_at": g.ends_at.isoformat() if g.ends_at else None}
                                for g in grants],
            "has_paid": any(g.paid_cents > 0 for g in grants)}


@router.post("/account/close", dependencies=[Depends(own_sign_in)])
def close_account(body: CloseIn, request: Request, response: Response, who: Me,
                  identity: Identity, limiter: Limiter,
                  settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    """Close the account now and erase its data 14 days later. The password is asked again, so
    a phone left unlocked cannot close an account. Closing signs every device out, so a second
    call cannot arrive: the first one is the only one."""
    limit(request, limiter, "close-account", str(who.user.id), 10, 3600)
    accounts = AccountRetention(identity, tutor.erase_student)
    try:
        delete_on = accounts.request_close(who.user, body.password)
    except AuthError as exc:
        raise HTTPException(403, "That password is not right.") from exc
    except InvalidInput as exc:
        raise HTTPException(409, str(exc)) from exc
    response.delete_cookie(settings.session_cookie_name, path="/")
    return {"status": "closed", "data_deleted_on": delete_on.date().isoformat(),
            "data_deleted_on_text": day(delete_on)}


@router.put("/students/{student_id}/guardian-link")
def keep_guardian(student_id: UUID, body: KeepIn, who: Me, identity: Identity) -> dict[str, Any]:
    """The student's own choice: does the guardian stay linked after 18? PUT, so repeating the
    same answer changes nothing."""
    try:
        p = AccountRetention(identity).keep_guardian(who.user, student_id, body.keep)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    return {"keep_guardian_linked": p.keep_guardian_linked}


@router.delete("/students/{student_id}/guardian-link", status_code=204)
def end_guardian_link(student_id: UUID, who: Me, identity: Identity) -> Response:
    """An adult student takes their account over from the guardian. Deleting twice is fine."""
    try:
        AccountRetention(identity).end_guardian_link(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except InvalidInput as exc:
        raise HTTPException(409, str(exc)) from exc
    return Response(status_code=204)
