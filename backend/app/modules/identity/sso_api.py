"""HTTP API for staff sign-in (B4): school-account sign-in, the second-factor step, managing
your authenticator, and a school's SSO connections.

    POST /api/v1/auth/sso/{provider}/start      -> {"url"}         (provider: microsoft|google)
    POST /api/v1/auth/sso/{provider}/finish     -> signed in, or {"mfa": ..., "challenge"}
    POST /api/v1/auth/mfa/verify                -> signed in
    POST /api/v1/auth/mfa/enrol/start           -> {"secret", "otpauth_uri"}
    POST /api/v1/auth/mfa/enrol/confirm         -> signed in + {"recovery_codes"} (shown once)
    GET  /api/v1/me/security                    -> authenticator, recovery codes left, links
    ...  /api/v1/me/mfa/*, /api/v1/me/sso-links/*
    ...  /api/v1/schools/orgs/{org}/sso-connections, /api/v1/schools/orgs/{org}/staff-mfa-reset
    Part 2:
    POST /api/v1/auth/passkey/start|finish      -> sign in with a passkey (counts as both steps)
    POST /api/v1/auth/mfa/passkey/start|finish  -> a passkey instead of the six-digit code
    POST /api/v1/auth/mfa/enrol/passkey/start|finish -> set up a passkey instead of an app
    GET/POST/DELETE /api/v1/me/passkeys...      -> list, add, remove your passkeys
    POST /api/v1/auth/national-id/start|finish, POST /api/v1/me/national-id/start

A wrong code, an unknown challenge or an account that may not use SSO all answer alike, so the
step cannot be used to learn about accounts (invariant 7).
"""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.api.deps import (
    Principal,
    check_origin,
    current_principal,
    get_google,
    get_identity,
    get_limiter,
    limit,
    network_limit,
)
from app.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.modules.identity import national_id
from app.modules.identity.google import GoogleClient
from app.modules.identity.mfa import MfaKeyError
from app.modules.identity.passkeys import Ceremony, Passkeys, PasskeysOff
from app.modules.identity.school_sign_in import own_sign_in
from app.modules.identity.service import (
    AuthError,
    IdentityService,
    InvalidInput,
    InvalidToken,
    IssuedSession,
    NotFound,
    now,
)
from app.modules.identity.sso import GoogleWorkspaceClient, HttpMicrosoftClient, SsoClient
from app.modules.identity.sso_service import (
    Challenge,
    NotLinked,
    SignInOutcome,
    StaffSignIn,
)

router = APIRouter(prefix="/api/v1", tags=["identity-sso"], dependencies=[Depends(check_origin)])
Config = Annotated[Settings, Depends(get_settings)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
Me = Annotated[Principal, Depends(current_principal)]
Provider = Literal["microsoft", "google"]


def get_staff_sign_in(identity: Annotated[IdentityService, Depends(get_identity)],
                      settings: Config) -> StaffSignIn:
    return StaffSignIn(identity.db, identity, settings)


def get_sso_clients(settings: Config,
                    google: Annotated[GoogleClient | None, Depends(get_google)]
                    ) -> dict[str, SsoClient]:
    """The providers that are set up. Tests override this with fakes."""
    out: dict[str, SsoClient] = {}
    if settings.microsoft_client_id:
        out["microsoft"] = HttpMicrosoftClient(settings.microsoft_client_id,
                                               settings.microsoft_client_secret)
    if google is not None:
        out["google"] = GoogleWorkspaceClient(google)
    return out


Svc = Annotated[StaffSignIn, Depends(get_staff_sign_in)]
Clients = Annotated[dict[str, SsoClient], Depends(get_sso_clients)]


def set_session_cookie(response: Response, settings: Settings, issued: IssuedSession
                       ) -> dict[str, Any]:
    # The cookie lasts as long as the session: a shared classroom device gets a short one.
    seconds = int((issued.expires_at - now()).total_seconds())
    response.set_cookie(settings.session_cookie_name, issued.token, httponly=True,
                        secure=settings.cookie_secure, samesite="lax",
                        max_age=max(60, min(seconds, settings.session_ttl_days * 86400)),
                        path="/")
    if issued.user.locale:
        response.set_cookie("rasikh_locale", issued.user.locale, httponly=False,
                            secure=settings.cookie_secure, samesite="lax",
                            max_age=365 * 86400, path="/")
    return {"csrf_token": issued.csrf, "user": {"id": str(issued.user.id),
                                                "role": issued.user.role,
                                                "locale": issued.user.locale}}


def challenge_out(c: Challenge) -> dict[str, Any]:
    """No cookie: the browser holds only this ticket until the second step is done."""
    return {"mfa": c.purpose, "challenge": c.token, "expires_at": c.expires_at.isoformat(),
            "passkey": c.passkey}


def outcome_out(response: Response, settings: Settings, o: SignInOutcome) -> dict[str, Any]:
    if o.challenge is not None:
        return challenge_out(o.challenge)
    if o.session is None:  # pragma: no cover - a sign-in outcome always has one or the other
        raise HTTPException(500, "Sign-in did not finish.")
    return set_session_cookie(response, settings, o.session)


def _redirect(settings: Settings, provider: str) -> str:
    return f"{settings.public_base_url}/auth/sso/{provider}"


def _client(clients: dict[str, SsoClient], provider: str) -> SsoClient:
    client = clients.get(provider)
    if client is None:
        raise HTTPException(404, "This sign-in is not set up.")
    return client


# ---- school-account sign-in -------------------------------------------------------------

@router.get("/auth/sso")
def sso_available(clients: Clients) -> dict[str, bool]:
    """Which "Sign in with your school account" buttons to show (and national digital ID)."""
    return {p: p in clients for p in ("microsoft", "google")} | {
        "national_id": national_id.CLIENT.is_bound()}


@router.post("/auth/sso/{provider}/start",
             dependencies=[network_limit("sso-ip", failures=60)])
def sso_start(provider: Provider, svc: Svc, clients: Clients, settings: Config) -> dict[str, str]:
    return {"url": svc.sso_start(_client(clients, provider), _redirect(settings, provider))}


@router.post("/me/sso-links/{provider}/start",
             dependencies=[network_limit("sso-ip", failures=60)])
def sso_link_start(provider: Provider, who: Me, svc: Svc, clients: Clients,
                   settings: Config) -> dict[str, str]:
    return {"url": svc.sso_start(_client(clients, provider), _redirect(settings, provider),
                                 linking=who.user)}


class FinishIn(BaseModel):
    state: str = Field(min_length=10, max_length=200)
    code: str = Field(min_length=1, max_length=4096)


NOT_LINKED = ("This school account is not linked to a Rasikh staff account. Ask your school "
              "admin to add you, or sign in with your password and link it under Security.")


@router.post("/auth/sso/{provider}/finish",
             dependencies=[network_limit("sso-ip", failures=60)])
def sso_finish(provider: Provider, body: FinishIn, response: Response,
               svc: Svc, clients: Clients, settings: Config) -> dict[str, Any]:
    """Called by the page the provider sends the person back to. For a link round trip the
    answer is {"linked": true} and the existing session is kept."""
    try:
        o = svc.sso_finish(_client(clients, provider), body.state, body.code,
                           _redirect(settings, provider))
    except InvalidToken as exc:
        raise HTTPException(400, "That sign-in took too long or was already used. "
                                 "Try again.") from exc
    except NotLinked as exc:
        raise HTTPException(403, {"error": "not_linked", "message": NOT_LINKED}) from exc
    except AuthError as exc:
        raise HTTPException(401, "School sign-in did not work. Try again.") from exc
    if o.session is None and o.challenge is None:
        return {"linked": True}
    return outcome_out(response, settings, o)


# ---- second factor -----------------------------------------------------------------------

class CodeIn(BaseModel):
    challenge: str = Field(min_length=10, max_length=200)
    code: str = Field(min_length=6, max_length=20)  # 6 digits, or a recovery code


class ChallengeIn(BaseModel):
    challenge: str = Field(min_length=10, max_length=200)


WRONG = "That code did not work. Check the time on your phone, or use a recovery code."


def _mfa_limit(request: Request, limiter: RateLimiter, challenge: str) -> None:
    limit(request, limiter, "mfa-challenge", challenge[:32], 10, 900)


@router.post("/auth/mfa/verify",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_verify(body: CodeIn, request: Request, response: Response, svc: Svc,
               limiter: Limiter, settings: Config) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    try:
        issued = svc.verify(body.challenge, body.code)
    except InvalidToken as exc:
        raise HTTPException(400, "Sign in again: this step expired.") from exc
    except AuthError as exc:
        raise HTTPException(401, WRONG) from exc
    return set_session_cookie(response, settings, issued)


@router.post("/auth/mfa/enrol/start",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_enrol_start(body: ChallengeIn, request: Request, svc: Svc,
                    limiter: Limiter) -> dict[str, str]:
    _mfa_limit(request, limiter, body.challenge)
    try:
        e = svc.enrol_start(body.challenge)
    except InvalidToken as exc:
        raise HTTPException(400, "Sign in again: this step expired.") from exc
    except MfaKeyError as exc:
        raise HTTPException(503, "Authenticator set-up is not available yet. Tell Rasikh "
                                 "support.") from exc
    return {"secret": e.secret, "otpauth_uri": e.otpauth_uri}


class ConfirmIn(BaseModel):
    challenge: str = Field(min_length=10, max_length=200)
    code: str = Field(min_length=6, max_length=8)


@router.post("/auth/mfa/enrol/confirm",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_enrol_confirm(body: ConfirmIn, request: Request, response: Response, svc: Svc,
                      limiter: Limiter, settings: Config) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    try:
        done = svc.enrol_confirm(body.challenge, body.code)
    except InvalidToken as exc:
        raise HTTPException(400, "Sign in again: this step expired.") from exc
    except InvalidInput as exc:
        raise HTTPException(422, str(exc)) from exc
    except AuthError as exc:
        raise HTTPException(401, WRONG) from exc
    if done.session is None:  # pragma: no cover
        raise HTTPException(500, "Sign-in did not finish.")
    return set_session_cookie(response, settings, done.session) | {
        "recovery_codes": done.recovery_codes}


# ---- signed in: your security settings ------------------------------------------------------

@router.get("/me/security")
def my_security(who: Me, svc: Svc) -> dict[str, object]:
    return svc.status(who.user)


class OptionalCodeIn(BaseModel):
    code: str | None = Field(default=None, min_length=6, max_length=20)


class OwnCodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=20)


def _own(fn: Any) -> Any:
    try:
        return fn()
    except AuthError as exc:
        raise HTTPException(401, WRONG) from exc
    except InvalidInput as exc:
        raise HTTPException(422, str(exc)) from exc
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except MfaKeyError as exc:
        raise HTTPException(503, "Authenticator set-up is not available yet.") from exc


@router.post("/me/mfa/start", dependencies=[Depends(own_sign_in)])
def my_mfa_start(body: OptionalCodeIn, request: Request, who: Me, svc: Svc,
                 limiter: Limiter) -> dict[str, str]:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    e = _own(lambda: svc.start_own_enrolment(who.user, body.code))
    return {"secret": e.secret, "otpauth_uri": e.otpauth_uri}


@router.post("/me/mfa/confirm", dependencies=[Depends(own_sign_in)])
def my_mfa_confirm(body: OwnCodeIn, request: Request, who: Me, svc: Svc,
                   limiter: Limiter) -> dict[str, list[str]]:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    return {"recovery_codes": _own(lambda: svc.confirm_own_enrolment(who.user, body.code))}


@router.post("/me/mfa/recovery-codes")
def my_recovery_codes(body: OwnCodeIn, request: Request, who: Me, svc: Svc,
                      limiter: Limiter) -> dict[str, list[str]]:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    return {"recovery_codes": _own(lambda: svc.regenerate_recovery_codes(who.user, body.code))}


@router.post("/me/mfa/remove", status_code=204)
def my_mfa_remove(body: OwnCodeIn, request: Request, who: Me, svc: Svc,
                  limiter: Limiter) -> None:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    _own(lambda: svc.remove_own_factor(who.user, body.code))


@router.delete("/me/sso-links/{link_id}", status_code=204)
def my_sso_unlink(link_id: UUID, who: Me, svc: Svc) -> None:
    _own(lambda: svc.unlink(who.user, link_id))


# ---- school admin: SSO connections and authenticator resets ------------------------------------

class ConnectionIn(BaseModel):
    provider: Provider
    tenant: str = Field(min_length=3, max_length=255)


def _conn(c: Any) -> dict[str, Any]:
    return {"id": str(c.id), "provider": c.provider, "tenant": c.tenant,
            "created_at": c.created_at.isoformat()}


@router.get("/schools/orgs/{org_id}/sso-connections")
def list_connections(org_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return {"connections": [_conn(c) for c in _own(lambda: svc.connections(who.user, org_id))]}


@router.put("/schools/orgs/{org_id}/sso-connections")
def add_connection(org_id: UUID, body: ConnectionIn, who: Me, svc: Svc) -> dict[str, Any]:
    """Idempotent: the same provider and tenant twice give the same connection."""
    return _conn(_own(lambda: svc.add_connection(who.user, org_id, body.provider, body.tenant)))


@router.delete("/schools/orgs/{org_id}/sso-connections/{connection_id}", status_code=204)
def disable_connection(org_id: UUID, connection_id: UUID, who: Me, svc: Svc) -> None:
    _own(lambda: svc.disable_connection(who.user, org_id, connection_id))


class ResetIn(BaseModel):
    email: str = Field(max_length=320)


@router.post("/schools/orgs/{org_id}/staff-mfa-reset", status_code=204)
def reset_staff_mfa(org_id: UUID, body: ResetIn, who: Me, svc: Svc) -> None:
    """Clear a colleague's authenticator (lost phone). Idempotent."""
    _own(lambda: svc.admin_reset(who.user, org_id, body.email))


# ---- part 2: passkeys ---------------------------------------------------------------------------

def get_passkeys(svc: Svc) -> Passkeys:
    return Passkeys(svc)


Keys = Annotated[Passkeys, Depends(get_passkeys)]
PASSKEY_FAILED = "That passkey did not work. Try again, or use your code."


def _ceremony(c: Ceremony) -> dict[str, Any]:
    return {"ceremony": c.token, "options": c.options}


def _pk(fn: Any) -> Any:
    try:
        return fn()
    except InvalidToken as exc:
        raise HTTPException(400, "This step expired. Start again.") from exc
    except PasskeysOff as exc:
        raise HTTPException(403, "Passkeys are not available for this account.") from exc
    except AuthError as exc:
        raise HTTPException(401, PASSKEY_FAILED) from exc
    except InvalidInput as exc:
        raise HTTPException(422, str(exc)) from exc
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


class PasskeyIn(BaseModel):
    ceremony: str = Field(min_length=10, max_length=200)
    credential: dict[str, Any]


class NewPasskeyIn(PasskeyIn):
    name: str = Field(default="", max_length=60)


class StepPasskeyIn(PasskeyIn):
    challenge: str = Field(min_length=10, max_length=200)


class NewStepPasskeyIn(StepPasskeyIn):
    name: str = Field(default="", max_length=60)



@router.post("/auth/passkey/start",
             dependencies=[network_limit("passkey-ip", failures=60)])
def passkey_start(keys: Keys) -> dict[str, Any]:
    return _ceremony(keys.start_sign_in())


@router.post("/auth/passkey/finish",
             dependencies=[network_limit("passkey-ip", failures=60)])
def passkey_finish(body: PasskeyIn, response: Response, keys: Keys,
                   settings: Config) -> dict[str, Any]:
    issued = _pk(lambda: keys.finish_sign_in(body.ceremony, body.credential))
    return set_session_cookie(response, settings, issued)


@router.post("/auth/mfa/passkey/start",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_passkey_start(body: ChallengeIn, request: Request, keys: Keys,
                      limiter: Limiter) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    return _ceremony(_pk(lambda: keys.start_verify(body.challenge)))


@router.post("/auth/mfa/passkey/finish",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_passkey_finish(body: StepPasskeyIn, request: Request, response: Response, keys: Keys,
                       limiter: Limiter, settings: Config) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    issued = _pk(lambda: keys.finish_verify(body.challenge, body.ceremony, body.credential))
    return set_session_cookie(response, settings, issued)


@router.post("/auth/mfa/enrol/passkey/start",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_enrol_passkey_start(body: ChallengeIn, request: Request, keys: Keys,
                            limiter: Limiter) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    return _ceremony(_pk(lambda: keys.start_enrolment(body.challenge)))


@router.post("/auth/mfa/enrol/passkey/finish",
             dependencies=[network_limit("mfa-ip", failures=60)])
def mfa_enrol_passkey_finish(body: NewStepPasskeyIn, request: Request, response: Response,
                             keys: Keys, limiter: Limiter, settings: Config) -> dict[str, Any]:
    _mfa_limit(request, limiter, body.challenge)
    done = _pk(lambda: keys.finish_enrolment(body.challenge, body.ceremony, body.credential,
                                             body.name))
    return set_session_cookie(response, settings, done.session) | {
        "recovery_codes": done.recovery_codes}


@router.get("/me/passkeys")
def my_passkeys(who: Me, keys: Keys) -> dict[str, Any]:
    return {"available": keys.allowed(who.user), "passkeys": keys.listing(who.user)}


@router.post("/me/passkeys/start", dependencies=[Depends(own_sign_in)])
def my_passkey_start(body: OptionalCodeIn, request: Request, who: Me, keys: Keys,
                     limiter: Limiter) -> dict[str, Any]:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    return _ceremony(_pk(lambda: keys.start_registration(who.user, who.session, body.code)))


@router.post("/me/passkeys/finish", dependencies=[Depends(own_sign_in)])
def my_passkey_finish(body: NewPasskeyIn, request: Request, who: Me, keys: Keys,
                      limiter: Limiter) -> dict[str, Any]:
    limit(request, limiter, "mfa-user", str(who.user.id), 10, 900)
    pk = _pk(lambda: keys.finish_registration(who.user, body.ceremony, body.credential,
                                              body.name))
    return {"id": str(pk.id), "name": pk.name}


@router.delete("/me/passkeys/{passkey_id}", status_code=204)
def my_passkey_remove(passkey_id: UUID, who: Me, keys: Keys) -> None:
    _pk(lambda: keys.remove(who.user, passkey_id))


# ---- part 2: national digital ID ------------------------------------------------------------

def _national() -> SsoClient:
    if not national_id.CLIENT.is_bound():
        raise HTTPException(404, "This sign-in is not set up.")
    return national_id.CLIENT.get()


@router.post("/auth/national-id/start",
             dependencies=[network_limit("sso-ip", failures=60)])
def national_id_start(svc: Svc,
                      settings: Config) -> dict[str, str]:
    return {"url": svc.sso_start(_national(), _redirect(settings, "national-id"))}


@router.post("/me/national-id/start",
             dependencies=[network_limit("sso-ip", failures=60)])
def national_id_link_start(who: Me, svc: Svc,
                           settings: Config) -> dict[str, str]:
    client = _national()
    if not svc.national_id_allowed(who.user):
        raise HTTPException(403, "Your school has not switched on national ID sign-in.")
    return {"url": svc.sso_start(client, _redirect(settings, "national-id"), linking=who.user)}


@router.post("/auth/national-id/finish",
             dependencies=[network_limit("sso-ip", failures=60)])
def national_id_finish(body: FinishIn, response: Response, svc: Svc,
                       settings: Config) -> dict[str, Any]:
    try:
        o = svc.sso_finish(_national(), body.state, body.code,
                           _redirect(settings, "national-id"))
    except InvalidToken as exc:
        raise HTTPException(400, "That sign-in took too long or was already used. "
                                 "Try again.") from exc
    except NotLinked as exc:
        raise HTTPException(403, {"error": "not_linked", "message": NATIONAL_NOT_LINKED}) from exc
    except (AuthError, national_id.NationalIdKeyError) as exc:
        raise HTTPException(401, "National ID sign-in did not work. Try again.") from exc
    if o.session is None and o.challenge is None:
        return {"linked": True}
    return outcome_out(response, settings, o)


NATIONAL_NOT_LINKED = ("This national ID is not linked to a Rasikh staff account. Sign in another "
                       "way, then link it under Security.")
