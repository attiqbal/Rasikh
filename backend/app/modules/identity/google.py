"""Sign in with Google (OpenID Connect, authorisation code flow with PKCE).

What Google gives us: a stable account id (`sub`), the email and whether Google has verified it,
and `hd` for Google Workspace accounts (schools and companies). There is no age in the ID token.
The birthday on the account is only available through the People API with the separate
`user.birthday.read` scope, which Google treats as sensitive (app verification needed before the
public can grant it), and it is whatever the account holder typed, not a checked document.
See docs/product/AGE_AND_FAMILY_ACCESS.md.
"""

import base64
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 - a public URL, not a secret
PEOPLE_URL = "https://people.googleapis.com/v1/people/me?personFields=birthdays"
ISSUERS = ("https://accounts.google.com", "accounts.google.com")
BIRTHDAY_SCOPE = "https://www.googleapis.com/auth/user.birthday.read"


class GoogleError(Exception):
    """The Google step failed or its answer did not check out. Never carries tokens."""


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    email_verified: bool
    hosted_domain: str | None = None
    birth_date: date | None = None  # only with the birthday scope, and only with a year


def code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


class GoogleClient(Protocol):
    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str,
                 ask_birthday: bool) -> str: ...

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str,
               ask_birthday: bool) -> GoogleIdentity: ...


def pick_birthday(people: dict[str, Any]) -> date | None:
    """The account birthday from a People API answer. Entries without a year say nothing
    about age, so they are skipped; the ACCOUNT source (set at sign-up) wins over PROFILE."""
    found: list[tuple[int, date]] = []
    for b in people.get("birthdays") or []:
        d = b.get("date") or {}
        if not (d.get("year") and d.get("month") and d.get("day")):
            continue
        try:
            when = date(int(d["year"]), int(d["month"]), int(d["day"]))
        except (TypeError, ValueError):
            continue
        source = ((b.get("metadata") or {}).get("source") or {}).get("type")
        found.append((0 if source == "ACCOUNT" else 1, when))
    return min(found)[1] if found else None


def read_id_token(id_token: str, client_id: str, nonce: str, at: datetime) -> dict[str, Any]:
    """Checks the claims of an ID token that came straight from Google's token endpoint.

    OpenID Connect Core 3.1.3.7 allows the TLS connection to the token endpoint to stand in for
    the signature check in this case; issuer, audience, expiry and nonce are still checked.
    """
    try:
        payload = id_token.split(".")[1]
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        claims: dict[str, Any] = json.loads(raw)
    except (IndexError, ValueError) as exc:
        raise GoogleError("unreadable id token") from exc
    aud = claims.get("aud")
    if (claims.get("iss") not in ISSUERS or (aud != client_id and client_id not in (aud or []))
            or int(claims.get("exp", 0)) <= at.timestamp() or claims.get("nonce") != nonce
            or not claims.get("sub") or not claims.get("email")):
        raise GoogleError("id token did not check out")
    return claims


class HttpGoogleClient:
    def __init__(self, client_id: str, client_secret: str, timeout: float = 10.0) -> None:
        self.client_id, self.client_secret, self.timeout = client_id, client_secret, timeout

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str,
                 ask_birthday: bool) -> str:
        scope = "openid email" + (f" {BIRTHDAY_SCOPE}" if ask_birthday else "")
        return AUTH_URL + "?" + urlencode({
            "client_id": self.client_id, "redirect_uri": redirect_uri, "response_type": "code",
            "scope": scope, "state": state, "nonce": nonce, "prompt": "select_account",
            "code_challenge": code_challenge(verifier), "code_challenge_method": "S256",
        })

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str,
               ask_birthday: bool) -> GoogleIdentity:
        try:
            with httpx.Client(timeout=self.timeout) as http:
                r = http.post(TOKEN_URL, data={
                    "code": code, "client_id": self.client_id,
                    "client_secret": self.client_secret, "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code", "code_verifier": verifier,
                })
                if r.status_code != 200:
                    raise GoogleError(f"token endpoint answered {r.status_code}")
                tokens = r.json()
                claims = read_id_token(tokens.get("id_token", ""), self.client_id, nonce,
                                       datetime.now(UTC))
                birth = None
                granted = str(tokens.get("scope", "")).split()
                if ask_birthday and BIRTHDAY_SCOPE in granted and tokens.get("access_token"):
                    p = http.get(PEOPLE_URL,
                                 headers={"Authorization": f"Bearer {tokens['access_token']}"})
                    birth = pick_birthday(p.json()) if p.status_code == 200 else None
        except httpx.HTTPError as exc:
            raise GoogleError("could not reach Google") from exc
        return GoogleIdentity(subject=str(claims["sub"]), email=str(claims["email"]),
                              email_verified=bool(claims.get("email_verified")),
                              hosted_domain=claims.get("hd"), birth_date=birth)
