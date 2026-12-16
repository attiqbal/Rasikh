"""Staff sign-in with Microsoft Entra ID or Google Workspace (OpenID Connect, authorisation code
flow with PKCE). Rasikh 2031, stream B4.

Most Qatar schools run Microsoft 365 (the ministry's own platform is on Teams), some Google
Workspace. Only work or school accounts are accepted: Microsoft through the `organizations`
endpoint (no personal Microsoft accounts), Google only with a Workspace domain (`hd`). Which
tenant may sign in to which school is decided by the school's SSO connections, never by the
provider (sso_service).

Token checks follow OpenID Connect Core 3.1.3.7: the ID token comes straight from the provider's
token endpoint over TLS, which stands in for the signature check; issuer, audience, expiry and
nonce are still checked here.
"""

import base64
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from app.modules.identity.google import GoogleClient, GoogleError, code_challenge

MS_BASE = "https://login.microsoftonline.com/organizations/oauth2/v2.0"
MS_AUTH_URL = f"{MS_BASE}/authorize"
MS_TOKEN_URL = f"{MS_BASE}/token"  # noqa: S105 - a public URL, not a secret
# The consumer tenant (personal Microsoft accounts). Never accepted for staff.
MS_CONSUMER_TENANT = "9188040d-6c67-4c5b-b112-36a304b66dad"
GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


class SsoError(Exception):
    """The provider step failed or its answer did not check out. Never carries tokens."""


@dataclass(frozen=True)
class SsoIdentity:
    provider: str  # "microsoft" | "google"
    tenant: str  # Entra tenant id, or Google Workspace domain
    subject: str  # Entra object id, or Google sub
    email: str  # as the provider reports it; used only to find a first link (sso_service)


class SsoClient(Protocol):
    provider: str

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str: ...

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity: ...


def _claims(id_token: str) -> dict[str, Any]:
    try:
        payload = id_token.split(".")[1]
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        claims: dict[str, Any] = json.loads(raw)
    except (IndexError, ValueError) as exc:
        raise SsoError("unreadable id token") from exc
    return claims


def read_microsoft_id_token(id_token: str, client_id: str, nonce: str,
                            at: datetime) -> SsoIdentity:
    c = _claims(id_token)
    tid, oid = str(c.get("tid") or "").lower(), str(c.get("oid") or "").lower()
    if not (GUID.match(tid) and GUID.match(oid)) or tid == MS_CONSUMER_TENANT:
        raise SsoError("not a work or school account")
    if (c.get("iss") != f"https://login.microsoftonline.com/{tid}/v2.0"
            or c.get("aud") != client_id or int(c.get("exp", 0)) <= at.timestamp()
            or c.get("nonce") != nonce):
        raise SsoError("id token did not check out")
    email = str(c.get("email") or c.get("preferred_username") or "").strip().lower()
    return SsoIdentity("microsoft", tid, oid, email)


class HttpMicrosoftClient:
    provider = "microsoft"

    def __init__(self, client_id: str, client_secret: str, timeout: float = 10.0) -> None:
        self.client_id, self.client_secret, self.timeout = client_id, client_secret, timeout

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str:
        return MS_AUTH_URL + "?" + urlencode({
            "client_id": self.client_id, "redirect_uri": redirect_uri, "response_type": "code",
            "response_mode": "query", "scope": "openid profile email", "state": state,
            "nonce": nonce, "prompt": "select_account",
            "code_challenge": code_challenge(verifier), "code_challenge_method": "S256",
        })

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity:
        try:
            with httpx.Client(timeout=self.timeout) as http:
                r = http.post(MS_TOKEN_URL, data={
                    "code": code, "client_id": self.client_id,
                    "client_secret": self.client_secret, "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code", "code_verifier": verifier,
                    "scope": "openid profile email",
                })
        except httpx.HTTPError as exc:
            raise SsoError("could not reach Microsoft") from exc
        if r.status_code != 200:
            raise SsoError(f"token endpoint answered {r.status_code}")
        return read_microsoft_id_token(str(r.json().get("id_token", "")), self.client_id, nonce,
                                       datetime.now(UTC))


class GoogleWorkspaceClient:
    """Staff sign-in over the existing Google client: Workspace accounts only, never the
    birthday scope."""

    provider = "google"

    def __init__(self, google: GoogleClient) -> None:
        self.google = google

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str:
        return self.google.auth_url(state, nonce, verifier, redirect_uri, False)

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity:
        try:
            ident = self.google.finish(code, verifier, nonce, redirect_uri, False)
        except GoogleError as exc:
            raise SsoError(str(exc)) from exc
        if not ident.hosted_domain or not ident.email_verified:
            raise SsoError("not a Google Workspace account")
        return SsoIdentity("google", ident.hosted_domain.lower(), ident.subject,
                           ident.email.strip().lower())
