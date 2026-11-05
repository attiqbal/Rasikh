"""HTTP API of identity: /api/v1/auth, /api/v1/me, /api/v1/students.

Errors are deliberately uniform: wrong credentials, unknown users and other people's resources
all look the same (invariant 7, no account enumeration).
"""

from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    check_origin,
    client_key,
    current_principal,
    get_db,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core import idempotency
from app.core.ratelimit import RateLimiter
from app.modules.ai_gateway import tutor
from app.modules.identity.security import PasswordPolicyError
from app.modules.identity.service import (
    AuthError,
    EmailNotVerified,
    IdentityService,
    InvalidInput,
    InvalidToken,
    NotFound,
)

router = APIRouter(prefix="/api/v1", tags=["identity"], dependencies=[Depends(check_origin)])
Identity = Annotated[IdentityService, Depends(get_identity)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
Me = Annotated[Principal, Depends(current_principal)]


class RegisterIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=512)
    accepted_terms: bool
    is_adult: bool
    # "learner": an adult studying for themselves; "parent": adds and follows their children.
    account_type: Literal["parent", "learner"] = "parent"
    nickname: str | None = Field(default=None, max_length=60)  # learner accounts only
    exam: str = Field(default="sat", max_length=16)


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=512)


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class EmailIn(BaseModel):
    email: str = Field(max_length=320)


class ResetIn(TokenIn):
    new_password: str = Field(max_length=512)


class StudentIn(BaseModel):
    nickname: str = Field(max_length=60)
    age_band: str
    turns_18_month: date | None = None
    timing_profile: str = "standard"
    exam: str = Field(default="sat", max_length=16)
    for_self: bool = False  # the account holder's own adult study profile


class EnrolIn(BaseModel):
    exam: str = Field(max_length=16)


class ConsentIn(BaseModel):
    granted: bool


def _bad(exc: Exception) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))


@router.post("/auth/register", status_code=status.HTTP_202_ACCEPTED)
def register(
    body: RegisterIn, request: Request, identity: Identity, limiter: Limiter
) -> dict[str, str]:
    limit(request, limiter, "register-ip", client_key(request), 10, 3600)
    try:
        identity.register_guardian(body.email, body.password, body.accepted_terms, body.is_adult,
                                   body.account_type, body.nickname, body.exam)
    except (InvalidInput, PasswordPolicyError) as exc:
        raise _bad(exc) from exc
    return {"status": "check_your_email"}


@router.post("/auth/verify-email")
def verify_email(body: TokenIn, identity: Identity) -> dict[str, str]:
    try:
        identity.verify_email(body.token)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc
    return {"status": "verified"}


@router.post("/auth/login")
def login(body: LoginIn, request: Request, response: Response, identity: Identity,
          limiter: Limiter, settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    limit(request, limiter, "login-ip", client_key(request), 30, 900)
    limit(request, limiter, "login-email", body.email.strip().lower(), 10, 900)
    try:
        issued = identity.login(body.email, body.password)
    except EmailNotVerified as exc:
        raise HTTPException(403, "Confirm your email first. Check your inbox.") from exc
    except AuthError as exc:
        raise HTTPException(401, "Email or password is wrong.") from exc
    response.set_cookie(
        settings.session_cookie_name, issued.token, httponly=True, secure=settings.cookie_secure,
        samesite="lax", max_age=settings.session_ttl_days * 86400, path="/",
    )
    user = {"id": str(issued.user.id), "role": issued.user.role}
    return {"csrf_token": issued.csrf, "user": user}


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, me: Me, identity: Identity,
           settings: Annotated[Settings, Depends(get_settings)]) -> None:
    token = request.cookies.get(settings.session_cookie_name, "")
    identity.logout(token)
    response.delete_cookie(settings.session_cookie_name, path="/")


@router.post("/auth/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def reset_request(body: EmailIn, request: Request, identity: Identity,
                  limiter: Limiter) -> dict[str, str]:
    limit(request, limiter, "reset-ip", client_key(request), 10, 3600)
    limit(request, limiter, "reset-email", body.email.strip().lower(), 5, 3600)
    identity.request_password_reset(body.email)
    return {"status": "check_your_email"}  # same answer whether or not the account exists


@router.post("/auth/password-reset/confirm")
def reset_confirm(body: ResetIn, identity: Identity) -> dict[str, str]:
    try:
        identity.reset_password(body.token, body.new_password)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc
    except PasswordPolicyError as exc:
        raise _bad(exc) from exc
    return {"status": "password_changed"}


@router.get("/me")
def me(who: Me, identity: Identity) -> dict[str, Any]:
    return {
        "id": str(who.user.id), "email": who.user.email, "role": who.user.role,
        "account_type": who.user.account_type,
        "students": [_student(identity, p) for p in identity.list_students(who.user)],
    }


def _student(identity: IdentityService, p: Any) -> dict[str, Any]:
    return {"id": str(p.id), "nickname": p.nickname, "age_band": p.age_band,
            "timing_profile": p.timing_profile, "consents": identity.consent_state(p.id),
            "is_self": p.login_user_id is not None and p.login_user_id == p.guardian_user_id,
            "exams": identity.enrolments(p.id)}


@router.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(
    body: StudentIn, request: Request, response: Response, who: Me, identity: Identity,
    db: Annotated[Session, Depends(get_db)], limiter: Limiter,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    limit(request, limiter, "consent-mail", str(who.user.id), 20, 86400)

    def action() -> tuple[int, dict[str, Any]]:
        profile = identity.create_student(who.user, body.nickname, body.age_band,
                                          body.turns_18_month, body.timing_profile, body.exam,
                                          body.for_self)
        return 201, _student(identity, profile)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             "/students", body.model_dump(mode="json"), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except (InvalidInput, NotFound) as exc:
        raise _bad(exc) from exc
    response.status_code = code
    return payload


@router.post("/students/consent/confirm")
def confirm_consent(body: TokenIn, identity: Identity) -> dict[str, Any]:
    """Opened from the guardian's email link; the one-time token is the proof."""
    try:
        profile = identity.confirm_guardian_consent(body.token)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc
    return {"status": "consent_recorded", "student": profile.nickname}


def _owned(identity: IdentityService, who: Principal, student_id: UUID) -> None:
    try:
        identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.put("/students/{student_id}/consents/{kind}")
def set_consent(student_id: UUID, kind: str, body: ConsentIn, who: Me,
                identity: Identity) -> dict[str, Any]:
    _owned(identity, who, student_id)
    try:
        identity.set_optional_consent(who.user, student_id, kind, body.granted)
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"consents": identity.consent_state(student_id)}


@router.put("/students/{student_id}/enrolments")
def enrol(student_id: UUID, body: EnrolIn, who: Me, identity: Identity) -> dict[str, Any]:
    """Open another course for a student. PUT because repeating it changes nothing."""
    _owned(identity, who, student_id)
    try:
        return {"exams": identity.enrol(who.user, student_id, body.exam)}
    except InvalidInput as exc:
        raise _bad(exc) from exc


@router.get("/students/{student_id}/export")
def export_student(student_id: UUID, who: Me, identity: Identity) -> dict[str, Any]:
    _owned(identity, who, student_id)
    return identity.export_student(who.user, student_id)


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: UUID, who: Me, identity: Identity) -> None:
    _owned(identity, who, student_id)
    tutor.erase_student(identity.db, student_id)  # no foreign key there, so no cascade
    identity.delete_student(who.user, student_id)
