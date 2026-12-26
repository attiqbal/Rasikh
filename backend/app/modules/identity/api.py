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
    get_google,
    get_identity,
    get_limiter,
    limit,
    network_limit,
)
from app.config import Settings, get_settings
from app.core import idempotency
from app.core.ratelimit import RateLimiter
from app.modules.ai_gateway import tutor
from app.modules.identity.google import GoogleClient
from app.modules.identity.models import User
from app.modules.identity.school_sign_in import is_school_pupil, own_sign_in
from app.modules.identity.security import PasswordPolicyError
from app.modules.identity.service import (
    AskAParent,
    AuthError,
    EmailNotVerified,
    IdentityService,
    InvalidInput,
    InvalidToken,
    IssuedSession,
    NotFound,
    NotRegistered,
    cookie_seconds,
)
from app.modules.identity.sso_api import challenge_out  # b2031/B4
from app.modules.identity.sso_service import PasswordOff, StaffSignIn  # b2031/B4
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1", tags=["identity"], dependencies=[Depends(check_origin)])
Identity = Annotated[IdentityService, Depends(get_identity)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
Me = Annotated[Principal, Depends(current_principal)]
Google = Annotated[GoogleClient | None, Depends(get_google)]
Config = Annotated[Settings, Depends(get_settings)]


class RegisterIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=256)
    accepted_terms: bool
    is_adult: bool
    # "learner": an adult studying for themselves; "parent": adds and follows their children.
    account_type: Literal["parent", "learner"] = "parent"
    nickname: str | None = Field(default=None, max_length=60)  # learner accounts only
    exam: str = Field(default="sat", max_length=16)


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=256)


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class ConsentConfirmIn(TokenIn):
    # The three separate switches on the consent screen; each is off unless ticked.
    ai_tutor: bool = False
    research: bool = False
    marketing: bool = False


class EmailIn(BaseModel):
    email: str = Field(max_length=320)


class ResetIn(TokenIn):
    new_password: str = Field(max_length=256)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=256)
    new_password: str = Field(max_length=256)


class EmailChangeIn(BaseModel):
    new_email: str = Field(max_length=320)
    password: str = Field(max_length=256)


class StudentUpdateIn(BaseModel):
    nickname: str | None = Field(default=None, max_length=60)
    timing_profile: str | None = None
    age_band: str | None = None
    turns_18_month: date | None = None


class StudentIn(BaseModel):
    nickname: str = Field(max_length=40)
    age_band: str
    turns_18_month: date | None = None
    timing_profile: str = "standard"
    exam: str = Field(default="sat", max_length=16)
    for_self: bool = False  # the account holder's own adult study profile
    # Optional for a child: their own email (invited to sign in once consent is confirmed) and
    # their birth date (turned into the age band and the month they turn 18, then dropped).
    email: str | None = Field(default=None, max_length=320)
    birth_date: date | None = None


class ChildLoginIn(BaseModel):
    email: str = Field(max_length=320)


class AcceptInviteIn(TokenIn):
    password: str = Field(max_length=256)
    accepted_terms: bool = False


class GoogleStartIn(BaseModel):
    intent: Literal["sign_in", "sign_up", "accept_invite"]
    account_type: Literal["parent", "learner"] = "parent"
    accepted_terms: bool = False
    is_adult: bool = False
    nickname: str | None = Field(default=None, max_length=60)
    exam: str = Field(default="sat", max_length=16)
    token: str | None = Field(default=None, max_length=200)  # the invite, for accept_invite


class GoogleFinishIn(BaseModel):
    state: str = Field(min_length=10, max_length=200)
    code: str = Field(min_length=1, max_length=2048)


class EnrolIn(BaseModel):
    exam: str = Field(max_length=16)


class ExamDateIn(BaseModel):
    exam_date: date | None = None


class OutcomeIn(BaseModel):
    outcome: Literal["passed", "not_passed", "declined"]


class ConsentIn(BaseModel):
    granted: bool


def _bad(exc: Exception) -> HTTPException:
    if isinstance(exc, AskAParent):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                             {"error": exc.code, "message": str(exc)})
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))


# The web app reads the interface language from this cookie (web/lib/i18n-server.ts). It is not a
# secret and the page script may read it, so it is not httponly.
LOCALE_COOKIE = "rasikh_locale"


def _locale_cookie(response: Response, settings: Settings, locale: str) -> None:
    response.set_cookie(LOCALE_COOKIE, locale, httponly=False, secure=settings.cookie_secure,
                        samesite="lax", max_age=365 * 86400, path="/")


def _signed_in(response: Response, settings: Settings, issued: IssuedSession) -> dict[str, Any]:
    response.set_cookie(
        settings.session_cookie_name, issued.token, httponly=True, secure=settings.cookie_secure,
        samesite="lax", max_age=cookie_seconds(issued, settings), path="/",
    )
    # The account's language, once chosen, follows the person to a new device.
    if issued.user.locale:
        _locale_cookie(response, settings, issued.user.locale)
    user = {"id": str(issued.user.id), "role": issued.user.role, "locale": issued.user.locale}
    return {"csrf_token": issued.csrf, "user": user}


def _google_redirect(settings: Settings) -> str:
    return f"{settings.public_base_url}/auth/google"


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
    except InvalidToken:
        try:
            identity.confirm_email_change(body.token)  # the same page confirms a new email
        except InvalidToken as exc:
            raise HTTPException(400, "This link is invalid or has expired.") from exc
        return {"status": "email_changed"}
    return {"status": "verified"}


@router.post("/auth/verify-email/resend", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(body: EmailIn, request: Request, identity: Identity,
                        limiter: Limiter) -> dict[str, str]:
    """"Send the confirmation email again". The same answer whoever asks, whatever the email."""
    limit(request, limiter, "resend-ip", client_key(request), 10, 3600)
    limit(request, limiter, "resend-email", body.email.strip().lower(), 3, 3600)
    identity.resend_verification(body.email)
    return {"status": "check_your_email"}


@router.post("/auth/login",
             dependencies=[network_limit("login-ip", failures=30)])
def login(body: LoginIn, request: Request, response: Response, identity: Identity,
          limiter: Limiter, settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    email_key = body.email.strip().lower()
    # Per email AND address: a stranger guessing at someone's email from elsewhere cannot lock
    # the real owner out. A looser ceiling per email still stops a spread-out attack.
    limit(request, limiter, "login-email-ip", f"{email_key}|{client_key(request)}", 10, 900)
    limit(request, limiter, "login-email", email_key, 100, 900)
    # b2031/B4: staff may need a second factor; then the answer is a challenge, not a session.
    staff = StaffSignIn(identity.db, identity, settings)
    try:
        outcome = staff.password_sign_in(body.email, body.password)
    except EmailNotVerified as exc:
        raise HTTPException(403, "Confirm your email first. Check your inbox.") from exc
    except AuthError as exc:
        raise HTTPException(401, "Email or password is wrong.") from exc
    except PasswordOff as exc:
        raise HTTPException(403, {"error": "use_school_account", "message":
                                  "Your school asks staff to sign in with their school "
                                  "Microsoft or Google account."}) from exc
    if outcome.challenge is not None or outcome.session is None:
        return challenge_out(outcome.challenge) if outcome.challenge else {}
    return _signed_in(response, settings, outcome.session)


@router.get("/auth/google")
def google_available(google: Google) -> dict[str, bool]:
    """Whether to show the Continue with Google button."""
    return {"enabled": google is not None}


@router.post("/auth/google/start",
             dependencies=[network_limit("google-ip", failures=30)])
def google_start(body: GoogleStartIn, identity: Identity, google: Google,
                 settings: Config) -> dict[str, str]:
    if google is None:
        raise HTTPException(404, "Google sign-in is not set up.")
    try:
        url = identity.google_start(google, body.intent, _google_redirect(settings),
                                    body.model_dump(exclude={"intent"}))
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"url": url}


@router.post("/auth/google/finish",
             dependencies=[network_limit("google-ip", failures=30)])
def google_finish(body: GoogleFinishIn, response: Response,
                  identity: Identity, google: Google,
                  settings: Config) -> dict[str, Any]:
    """Called by the web page Google sends the person back to, with Google's code."""
    if google is None:
        raise HTTPException(404, "Google sign-in is not set up.")
    try:
        issued = identity.google_finish(google, body.state, body.code, _google_redirect(settings))
    except InvalidToken as exc:
        raise HTTPException(400, "That sign-in took too long or was already used. "
                                 "Try again.") from exc
    except NotRegistered as exc:
        raise HTTPException(404, {"error": "no_account", "message":
                                  "No Rasikh account uses this Google account yet. "
                                  "Create one first."}) from exc
    except AuthError as exc:
        raise HTTPException(401, "Google sign-in did not work. Try again.") from exc
    except InvalidInput as exc:
        raise _bad(exc) from exc
    # b2031/B4: a staff member who needs a second factor does not keep this session.
    challenge = StaffSignIn(identity.db, identity, settings).gate(issued, "google")
    if challenge is not None:
        return challenge_out(challenge)
    return _signed_in(response, settings, issued)


@router.post("/invites/peek")
def invite_peek(body: TokenIn, identity: Identity) -> dict[str, Any]:
    """What the child's join page shows. The token holder already has the email."""
    try:
        return identity.invite_info(body.token)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired. Ask your parent to "
                                 "send a new one.") from exc


@router.post("/invites/accept",
             dependencies=[network_limit("invite-ip", failures=20)])
def invite_accept(body: AcceptInviteIn, response: Response,
                  identity: Identity, settings: Config) -> dict[str, Any]:
    try:
        issued = identity.accept_invite(body.token, body.password, body.accepted_terms)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired. Ask your parent to "
                                 "send a new one.") from exc
    except AuthError as exc:
        raise HTTPException(401, "That password is wrong for this email.") from exc
    except (InvalidInput, PasswordPolicyError) as exc:
        raise _bad(exc) from exc
    return _signed_in(response, settings, issued)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, me: Me, identity: Identity,
           settings: Annotated[Settings, Depends(get_settings)]) -> None:
    token = request.cookies.get(settings.session_cookie_name, "")
    identity.logout(token)
    response.delete_cookie(settings.session_cookie_name, path="/")


@router.post("/auth/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def reset_request(body: EmailIn, request: Request, identity: Identity,
                  limiter: Limiter) -> dict[str, str]:
    limit(request, limiter, "reset-ip", client_key(request), 100, 3600)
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
        "account_type": who.user.account_type, "locale": who.user.locale,
        "has_password": who.user.password_hash is not None,
        "school_pupil": is_school_pupil(identity.db, who.user.id),
        "students": [_student_for(identity, who.user, p)
                     for p in identity.list_students(who.user)],
    }


class LocaleIn(BaseModel):
    locale: Literal["en", "ar"]


@router.put("/me/locale")
def set_locale(body: LocaleIn, response: Response, who: Me, identity: Identity,
               settings: Config) -> dict[str, str]:
    """Save the interface language on the account. Setting the same value again changes nothing
    (invariant 6). A pupil whose school (or authority) has switched language.pupils_can_switch
    off cannot change it; the school's language.default applies to them."""
    if body.locale != who.user.locale and not Schools(
            identity.db, identity).language_switch_allowed(who.user.id):
        raise HTTPException(403, "Your school sets the language for pupils.")
    locale = identity.set_locale(who.user, body.locale)
    _locale_cookie(response, settings, locale)
    return {"locale": locale}


@router.post("/me/password", dependencies=[Depends(own_sign_in)])
def change_password(body: PasswordChangeIn, request: Request, who: Me, identity: Identity,
                    limiter: Limiter) -> dict[str, str]:
    limit(request, limiter, "change-password", str(who.user.id), 10, 3600)
    try:
        identity.change_password(who.user, body.current_password, body.new_password,
                                 who.session.id)
    except AuthError as exc:
        raise HTTPException(403, "Your current password is not right.") from exc
    except (InvalidInput, PasswordPolicyError) as exc:
        raise _bad(exc) from exc
    return {"status": "password_changed"}


@router.post("/me/email", status_code=status.HTTP_202_ACCEPTED,
             dependencies=[Depends(own_sign_in)])
def change_email(body: EmailChangeIn, request: Request, who: Me, identity: Identity,
                 limiter: Limiter) -> dict[str, str]:
    """Ask to sign in with another email. A confirmation link goes to the new address."""
    limit(request, limiter, "change-email", str(who.user.id), 5, 3600)
    try:
        identity.request_email_change(who.user, body.new_email, body.password)
    except AuthError as exc:
        raise HTTPException(403, "Your password is not right.") from exc
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"status": "check_your_email"}


def _student(identity: IdentityService, p: Any) -> dict[str, Any]:
    return {"id": str(p.id), "nickname": p.nickname, "age_band": p.age_band,
            "timing_profile": p.timing_profile, "consents": identity.consent_state(p.id),
            "is_self": p.login_user_id is not None and p.login_user_id == p.guardian_user_id,
            "exams": identity.enrolments(p.id), "exam_dates": identity.exam_dates(p.id)}


def _student_for(identity: IdentityService, who: User, p: Any) -> dict[str, Any]:
    """A student as this user sees it: the guardian also sees and manages the child's sign-in;
    a child signed in to their own profile sees that a parent manages it."""
    out = _student(identity, p)
    out["managed_by_me"] = p.guardian_user_id == who.id
    out["signs_in_here"] = p.login_user_id == who.id
    # Who decides about this student's data: the guardian, or the student from the age of 18.
    out["controlled_by_me"] = out["managed_by_me"] or (
        out["signs_in_here"] and p.age_band == "18+")
    if out["signs_in_here"] and not out["managed_by_me"]:
        out["keep_guardian_linked"] = p.keep_guardian_linked
    if out["managed_by_me"] and not out["is_self"]:
        out["sign_in"] = identity.login_state(p)
    return out


@router.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(
    body: StudentIn, request: Request, response: Response, who: Me, identity: Identity,
    db: Annotated[Session, Depends(get_db)], limiter: Limiter,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    limit(request, limiter, "consent-mail", str(who.user.id), 20, 86400)
    if body.age_band == "18+" and not body.for_self and body.birth_date is None:
        # A parent cannot be the guardian of an adult: adults sign up for themselves.
        raise HTTPException(422, "Children must be 13 to 17. Adults sign up for themselves.")

    def action() -> tuple[int, dict[str, Any]]:
        profile = identity.create_student(who.user, body.nickname, body.age_band,
                                          body.turns_18_month, body.timing_profile, body.exam,
                                          body.for_self, body.email, body.birth_date)
        return 201, _student_for(identity, who.user, profile)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             "/students", body.model_dump(mode="json"), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except (InvalidInput, NotFound) as exc:
        raise _bad(exc) from exc
    response.status_code = code
    return payload


@router.post("/students/consent/peek")
def peek_consent(body: TokenIn, identity: Identity) -> dict[str, Any]:
    """What the consent page shows before the button: who the student is. Uses up nothing."""
    try:
        return identity.consent_info(body.token)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc


@router.post("/students/consent/confirm")
def confirm_consent(body: ConsentConfirmIn, identity: Identity) -> dict[str, Any]:
    """Opened from the guardian's email link; the one-time token is the proof."""
    chosen = tuple(k for k in ("ai_tutor", "research", "marketing") if getattr(body, k))
    try:
        profile = identity.confirm_guardian_consent(body.token, chosen)
    except InvalidToken as exc:
        raise HTTPException(400, "This link is invalid or has expired.") from exc
    return {"status": "consent_recorded", "student": profile.nickname}


@router.patch("/students/{student_id}")
def update_student(student_id: UUID, body: StudentUpdateIn, who: Me,
                   identity: Identity) -> dict[str, Any]:
    """Correct a nickname, practice timing or age group. Repeating it changes nothing."""
    _owned(identity, who, student_id)
    try:
        profile = identity.update_student(who.user, student_id, body.nickname,
                                          body.timing_profile, body.age_band, body.turns_18_month)
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return _student_for(identity, who.user, profile)


@router.post("/students/{student_id}/consent/resend", status_code=status.HTTP_202_ACCEPTED)
def resend_consent(student_id: UUID, request: Request, who: Me, identity: Identity,
                   limiter: Limiter) -> dict[str, str]:
    """A fresh consent email for a student still waiting. The old link stops working."""
    _guardian(identity, who, student_id)
    limit(request, limiter, "consent-mail", str(who.user.id), 20, 86400)
    try:
        identity.resend_guardian_consent(who.user, student_id)
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"status": "check_your_email"}


def _owned(identity: IdentityService, who: Principal, student_id: UUID) -> None:
    try:
        identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


def _guardian(identity: IdentityService, who: Principal, student_id: UUID) -> None:
    """Consents, sign-in, export and delete are the guardian's; a child gets a 404."""
    try:
        identity.guardian_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


def _controls(identity: IdentityService, who: Principal, student_id: UUID) -> None:
    """Consents, export and delete: the guardian's, or the student's own from the age of 18."""
    try:
        identity.controlled_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.put("/students/{student_id}/sign-in")
def invite_child(student_id: UUID, body: ChildLoginIn, request: Request, who: Me,
                 identity: Identity, limiter: Limiter) -> dict[str, Any]:
    """Invite the child to their own sign-in (or send a fresh invite). PUT: the result is the
    same open invite however often it is repeated."""
    _guardian(identity, who, student_id)
    limit(request, limiter, "consent-mail", str(who.user.id), 20, 86400)
    try:
        profile = identity.set_child_login(who.user, student_id, body.email)
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"sign_in": identity.login_state(profile)}


@router.delete("/students/{student_id}/sign-in")
def remove_child_sign_in(student_id: UUID, who: Me, identity: Identity) -> dict[str, Any]:
    _guardian(identity, who, student_id)
    try:
        profile = identity.remove_child_login(who.user, student_id)
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"sign_in": identity.login_state(profile)}


@router.put("/students/{student_id}/consents/{kind}")
def set_consent(student_id: UUID, kind: str, body: ConsentIn, who: Me,
                identity: Identity) -> dict[str, Any]:
    _controls(identity, who, student_id)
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


@router.put("/students/{student_id}/enrolments/{exam}/date")
def set_exam_date(student_id: UUID, exam: str, body: ExamDateIn, who: Me,
                  identity: Identity) -> dict[str, Any]:
    """The day the learner sits the real exam (optional). Only times a feedback email."""
    _owned(identity, who, student_id)
    try:
        identity.set_exam_date(who.user, student_id, exam, body.exam_date)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found.") from exc
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"exam": exam, "exam_date": body.exam_date}


@router.put("/students/{student_id}/enrolments/{exam}/outcome")
def report_outcome(student_id: UUID, exam: str, body: OutcomeIn, who: Me,
                   identity: Identity) -> dict[str, Any]:
    """How the real exam went. PUT because repeating the same answer changes nothing."""
    _owned(identity, who, student_id)
    try:
        row = identity.report_outcome(who.user, student_id, exam, body.outcome)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found.") from exc
    except InvalidInput as exc:
        raise _bad(exc) from exc
    return {"exam": exam, "outcome": row.outcome}


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: UUID, who: Me, identity: Identity) -> None:
    _controls(identity, who, student_id)
    tutor.erase_student(identity.db, student_id)  # no foreign key there, so no cascade
    identity.delete_student(who.user, student_id)
