"""A slot for national digital ID sign-in (Rasikh 2031, stream B4 part 2).

Qatar's National Authentication System (Tawtheeq, run by MCIT) gives residents one account for
government e-services. Its technical interface is given to agencies on agreement, not published,
so Rasikh ships a standard OpenID Connect client (authorisation code + PKCE) that is switched on
only when the platform is configured with an issuer (`EXAMUTOR_NATIONAL_ID_*`) and a school
allows it (`identity.national_id_sign_in`, off by default). Any other national scheme that
speaks OpenID Connect fits the same slot; one that does not binds its own client to `CLIENT`.

Privacy (PDPPL): a national identifier is sensitive. Rasikh never stores, logs or shows it. The
subject is turned into an HMAC-SHA256 with a platform secret the moment it arrives, and only that
keyed hash is kept as the link (`identity_sso_links`, provider "national_id"). A link is made
only by a person who is already signed in, never by matching names or emails.
"""

import base64
import hashlib
import hmac
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx

from app.config import Settings
from app.modules.contracts._binding import Slot
from app.modules.identity.google import code_challenge
from app.modules.identity.sso import SsoClient, SsoError, SsoIdentity, _claims

PROVIDER = "national_id"
# Bound by app.main when the platform is configured (or by a scheme-specific adapter). Unbound:
# the national ID button is hidden and its endpoints answer 404.
CLIENT: Slot[SsoClient] = Slot("identity.national_id")


class NationalIdKeyError(RuntimeError):
    """The keyed-hash secret is missing or too short."""


def subject_key(settings: Settings) -> bytes:
    try:
        key = base64.b64decode(settings.national_id_hmac_key, validate=True)
    except ValueError as exc:
        raise NationalIdKeyError("national_id_hmac_key is not base64") from exc
    if len(key) < 32:
        raise NationalIdKeyError("national_id_hmac_key must be at least 32 bytes")
    return key


def subject_hash(key: bytes, issuer: str, subject: str) -> str:
    return hmac.new(key, f"{issuer}\x00{subject}".encode(), hashlib.sha256).hexdigest()


def read_id_token(id_token: str, issuer: str, client_id: str, nonce: str,
                  at: datetime) -> SsoIdentity:
    c = _claims(id_token)
    aud = c.get("aud")
    auds = aud if isinstance(aud, list) else [aud]
    sub = str(c.get("sub") or "")
    if (c.get("iss") != issuer or client_id not in auds or int(c.get("exp", 0)) <= at.timestamp()
            or c.get("nonce") != nonce or not sub):
        raise SsoError("id token did not check out")
    return SsoIdentity(PROVIDER, issuer, sub, "")  # no email: links are made signed in only


class OidcNationalIdClient:
    provider = PROVIDER

    def __init__(self, settings: Settings, timeout: float = 10.0) -> None:
        self.s, self.timeout = settings, timeout

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str:
        return self.s.national_id_authorize_url + "?" + urlencode({
            "client_id": self.s.national_id_client_id, "redirect_uri": redirect_uri,
            "response_type": "code", "scope": self.s.national_id_scope, "state": state,
            "nonce": nonce, "code_challenge": code_challenge(verifier),
            "code_challenge_method": "S256",
        })

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity:
        try:
            with httpx.Client(timeout=self.timeout) as http:
                r = http.post(self.s.national_id_token_url, data={
                    "code": code, "client_id": self.s.national_id_client_id,
                    "client_secret": self.s.national_id_client_secret,
                    "redirect_uri": redirect_uri, "grant_type": "authorization_code",
                    "code_verifier": verifier,
                })
        except httpx.HTTPError as exc:
            raise SsoError("could not reach the national identity service") from exc
        if r.status_code != 200:
            raise SsoError(f"token endpoint answered {r.status_code}")
        return read_id_token(str(r.json().get("id_token", "")), self.s.national_id_issuer,
                             self.s.national_id_client_id, nonce, datetime.now(UTC))


def bind_from_settings(settings: Settings) -> None:
    """Called at start-up: bind the OpenID Connect client when an issuer is configured."""
    if settings.national_id_issuer and not CLIENT.is_bound():
        subject_key(settings)  # fail at start-up, not at someone's first sign-in
        CLIENT.bind(OidcNationalIdClient(settings))
