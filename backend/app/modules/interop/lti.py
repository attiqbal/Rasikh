"""LTI 1.3 (1EdTech) tool side: a school's LMS or Teams opens Rasikh for a person the school
knows. Method `lti-tool-v1`.

Flow (OIDC third-party login, then a signed launch):
1. `login`: the platform names itself (iss, client_id); Rasikh stores a single-use state and
   nonce (state hashed) and sends the browser to the platform's auth endpoint.
2. `launch`: the platform posts an RS256 id_token. Rasikh checks the signature against the
   platform's published keys, issuer, audience, expiry, nonce (single use), deployment, message
   type and version. Nothing else from the token is trusted or stored.
3. The browser lands on the web app with a one-time hand-off code in the URL fragment (never a
   session in a cross-site response, never a code in server logs). The web app swaps it for a
   session (`open_session`) if the school has linked this platform user to a Rasikh person,
   or, once the person signs in, links them (`link_after_sign_in`).

Rules (each has a test): a launch never creates an account; it signs in only a live member of
the platform's school; the setting `interop.lti_enabled` must be on; every launch is audited
with the platform `sub` stored only as a keyed hash; states and hand-offs expire in minutes.
"""

import hashlib
import hmac
import ipaddress
import secrets
import socket
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from urllib.parse import urlencode, urlparse
from uuid import UUID

import httpx
import jwt
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.interop.access import Access, NotFound, Refused
from app.modules.interop.models import LtiLaunch, LtiLoginState, LtiPlatform, LtiUserLink
from app.modules.schools.access import Actor

METHOD_VERSION = "lti-tool-v1"
STATE_TTL = timedelta(minutes=10)
HANDOFF_TTL = timedelta(minutes=10)
LEEWAY_SECONDS = 60
CLAIM = "https://purl.imsglobal.org/spec/lti/claim/"
MESSAGE_TYPES = ("LtiResourceLinkRequest",)
SETTING = "interop.lti_enabled"
OFF = "Opening Rasikh from another platform is switched off for this school."


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


class JwksSource(Protocol):
    def keys(self, url: str) -> Mapping[str, Any]: ...


@dataclass
class HttpJwks:
    """Fetches a platform's JWKS over HTTPS and keeps it for `ttl` seconds."""

    ttl: float = 600.0
    _cache: dict[str, tuple[float, Mapping[str, Any]]] = field(default_factory=dict)

    def keys(self, url: str) -> Mapping[str, Any]:
        hit = self._cache.get(url)
        if hit and time.monotonic() - hit[0] < self.ttl:
            return hit[1]
        # A school types this address. Checked again at every fetch, because a name that was
        # public when it was registered can be pointed inside our network later.
        if not leads_outside(urlparse(url).hostname or ""):
            raise ValueError("the keys address does not lead to the public internet")
        resp = httpx.get(url, timeout=5.0, follow_redirects=False)
        resp.raise_for_status()
        data: Mapping[str, Any] = resp.json()
        self._cache[url] = (time.monotonic(), data)
        return data


@dataclass(frozen=True)
class LoginRedirect:
    url: str


@dataclass(frozen=True)
class LaunchResult:
    handoff: str  # one-time code for the web app
    linked: bool


def _https(url: str, field_name: str) -> str:
    u = urlparse(url)
    if u.scheme != "https" or not u.netloc:
        raise Refused(f"{field_name} must be an https address")
    return url


_INSIDE_NAMES = ("localhost", ".localhost", ".local", ".internal", ".lan", ".home", ".corp")


def _public(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip.split("%")[0]).is_global
    except ValueError:
        return False


def named_inside(host: str) -> bool:
    """True when the host is written as an address or a name inside a private network: a
    number such as 10.0.0.5, 127.0.0.1, 169.254.169.254 or [::1], or a name like localhost."""
    host = host.strip().strip("[]").rstrip(".").lower()
    if not host:
        return True
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        pass
    # 2130706433 or 0x7f.1 are also read as addresses by the network library.
    if host.replace(".", "").isdigit() or host.startswith("0x"):
        return True
    return host == "localhost" or host.endswith(_INSIDE_NAMES[1:])


def leads_outside(host: str,
                  lookup: Callable[..., list[Any]] = socket.getaddrinfo) -> bool:
    """True only when every address the name has is on the public internet. Rasikh fetches a
    platform's keys from an address a school admin typed; without this the server could be
    sent to read its own network (the cloud's metadata service, the database host)."""
    if named_inside(host):
        return False
    try:
        found = lookup(host.strip("[]"), 443, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(found) and all(_public(str(a[4][0])) for a in found)


def _outside(url: str, field_name: str) -> str:
    """At registration only the written form is checked (no lookup: the LMS may not be live
    yet). The lookup happens at every fetch (HttpJwks.keys)."""
    if named_inside(urlparse(_https(url, field_name)).hostname or ""):
        raise Refused(f"{field_name} must be an address on the public internet")
    return url


@dataclass
class LtiService:
    db: Session
    access: Access
    jwks: JwksSource
    tool_base: str  # e.g. https://api.rasikh.qa
    subject_key: bytes  # keyed hash for the launch log
    web_base: str = ""  # the web app's origin, where launches may land
    now: Callable[[], datetime] = _now

    # ---- platform registration (school admin) ---------------------------------------------

    def register_platform(self, actor: Actor, org_id: UUID, *, name: str, issuer: str,
                          client_id: str, deployment_ids: list[str], auth_login_url: str,
                          jwks_url: str) -> LtiPlatform:
        self.access.require_admin(actor, org_id)
        self.access.require_on(org_id, SETTING, OFF)
        if not deployment_ids or any(not d.strip() for d in deployment_ids):
            raise Refused("Give at least one deployment id")
        existing = self.db.scalar(select(LtiPlatform).where(LtiPlatform.issuer == issuer,
                                                            LtiPlatform.client_id == client_id))
        if existing is not None:
            if existing.organisation_id != org_id:
                raise Refused("This platform registration belongs to another school")
            return existing  # idempotent
        row = LtiPlatform(organisation_id=org_id, name=name.strip()[:80],
                          issuer=_https(issuer, "issuer"), client_id=client_id.strip(),
                          deployment_ids=[d.strip() for d in deployment_ids],
                          auth_login_url=_https(auth_login_url, "auth_login_url"),
                          jwks_url=_outside(jwks_url, "jwks_url"), created_by=actor.person_id)
        self.db.add(row)
        self.db.flush()
        return row

    def platforms(self, actor: Actor, org_id: UUID) -> list[LtiPlatform]:
        self.access.require_admin(actor, org_id)
        return list(self.db.scalars(select(LtiPlatform).where(
            LtiPlatform.organisation_id == org_id).order_by(LtiPlatform.name)))

    def disable_platform(self, actor: Actor, platform_id: UUID) -> None:
        p = self.db.get(LtiPlatform, platform_id)
        if p is None:
            raise NotFound
        self.access.require_admin(actor, p.organisation_id)
        p.status = "disabled"
        self.db.flush()

    def link_user(self, actor: Actor, platform_id: UUID, subject: str, user: User) -> LtiUserLink:
        """A school admin links a platform user id to a person of the school."""
        p = self.db.get(LtiPlatform, platform_id)
        if p is None:
            raise NotFound
        self.access.require_admin(actor, p.organisation_id)
        if not self.access.belongs_to(user, p.organisation_id):
            raise NotFound
        return self._link(p, subject, user.id, actor.person_id)

    def _link(self, p: LtiPlatform, subject: str, person_id: UUID, by: UUID) -> LtiUserLink:
        row = self.db.scalar(select(LtiUserLink).where(LtiUserLink.platform_id == p.id,
                                                       LtiUserLink.subject == subject))
        if row is not None:
            if row.person_id != person_id:
                raise Refused("This platform account is already linked to someone else; ask "
                              "the school to remove that link first")
            return row
        row = LtiUserLink(organisation_id=p.organisation_id, platform_id=p.id, subject=subject,
                          person_id=person_id, linked_by=by)
        self.db.add(row)
        self.db.flush()
        return row

    def unlink(self, actor: Actor, link_id: UUID) -> None:
        row = self.db.get(LtiUserLink, link_id)
        if row is None:
            raise NotFound
        self.access.require_admin(actor, row.organisation_id)
        self.db.delete(row)
        self.db.flush()

    # ---- 1. login initiation -------------------------------------------------------------

    def _platform_for(self, issuer: str, client_id: str | None) -> LtiPlatform:
        stmt = select(LtiPlatform).where(LtiPlatform.issuer == issuer,
                                         LtiPlatform.status == "active")
        if client_id:
            stmt = stmt.where(LtiPlatform.client_id == client_id)
        rows = list(self.db.scalars(stmt))
        if len(rows) != 1:
            raise NotFound
        return rows[0]

    def login(self, params: Mapping[str, str]) -> LoginRedirect:
        p = self._platform_for(params.get("iss", ""), params.get("client_id"))
        self.access.require_on(p.organisation_id, SETTING, OFF)
        login_hint = params.get("login_hint")
        target = params.get("target_link_uri", "")
        bases = [b.rstrip("/") + "/" for b in (self.tool_base, self.web_base) if b]
        if not login_hint or not any(target.startswith(b) for b in bases):
            raise Refused("The login request is incomplete")
        dep = params.get("lti_deployment_id")
        if dep and dep not in p.deployment_ids:
            raise NotFound
        state, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self.db.add(LtiLoginState(state_hash=_hash(state), platform_id=p.id, nonce=nonce,
                                  target_link_uri=target[:500],
                                  expires_at=self.now() + STATE_TTL))
        self.db.flush()
        query = {"scope": "openid", "response_type": "id_token", "response_mode": "form_post",
                 "prompt": "none", "client_id": p.client_id,
                 "redirect_uri": f"{self.tool_base}/api/v1/interop/lti/launch",
                 "login_hint": login_hint, "state": state, "nonce": nonce}
        if params.get("lti_message_hint"):
            query["lti_message_hint"] = params["lti_message_hint"]
        sep = "&" if "?" in p.auth_login_url else "?"
        return LoginRedirect(f"{p.auth_login_url}{sep}{urlencode(query)}")

    # ---- 2. launch -----------------------------------------------------------------------

    def _audit(self, p: LtiPlatform, subject: str | None, message_type: str | None,
               outcome: str, reason: str | None = None) -> None:
        digest = (hmac.new(self.subject_key, f"{p.id}:{subject}".encode(), "sha256").hexdigest()
                  if subject else None)
        self.db.add(LtiLaunch(organisation_id=p.organisation_id, platform_id=p.id,
                              subject_hash=digest, message_type=message_type, outcome=outcome,
                              reason=reason))
        self.db.flush()

    def _claims(self, p: LtiPlatform, id_token: str) -> dict[str, Any]:
        try:
            header = jwt.get_unverified_header(id_token)
            jwk_set = jwt.PyJWKSet.from_dict(dict(self.jwks.keys(p.jwks_url)))
            kid = header.get("kid")
            candidates = [k for k in jwk_set.keys if kid is None or k.key_id == kid]
            if len(candidates) != 1:
                raise jwt.InvalidTokenError("no matching key")
            claims: dict[str, Any] = jwt.decode(
                id_token, candidates[0].key, algorithms=["RS256"], audience=p.client_id,
                issuer=p.issuer, leeway=LEEWAY_SECONDS,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "nonce"]})
        except (jwt.PyJWTError, httpx.HTTPError, ValueError) as exc:
            raise Refused("The launch could not be verified") from exc
        aud = claims.get("aud")
        if isinstance(aud, list) and len(aud) > 1 and claims.get("azp") != p.client_id:
            raise Refused("The launch could not be verified")
        return claims

    def launch(self, state: str, id_token: str) -> LaunchResult:
        row = self.db.get(LtiLoginState, _hash(state), with_for_update=True)
        if row is None or row.used_at is not None or row.expires_at < self.now():
            raise NotFound
        row.used_at = self.now()  # single use, even if what follows fails
        p = self.db.get(LtiPlatform, row.platform_id)
        if p is None or p.status != "active":
            raise NotFound
        self.access.require_on(p.organisation_id, SETTING, OFF)
        try:
            claims = self._claims(p, id_token)
        except Refused:
            self._audit(p, None, None, "refused", "signature_or_claims")
            raise
        message_type = str(claims.get(CLAIM + "message_type") or "")[:64]
        problems = [
            ("nonce", not hmac.compare_digest(str(claims.get("nonce", "")), row.nonce)),
            ("deployment", claims.get(CLAIM + "deployment_id") not in p.deployment_ids),
            ("message_type", message_type not in MESSAGE_TYPES),
            ("version", claims.get(CLAIM + "version") != "1.3.0"),
        ]
        bad = [name for name, failed in problems if failed]
        subject = str(claims["sub"])[:255]
        if bad:
            self._audit(p, subject, message_type, "refused", ",".join(bad))
            raise Refused("The launch could not be verified")
        link = self.db.scalar(select(LtiUserLink).where(LtiUserLink.platform_id == p.id,
                                                        LtiUserLink.subject == subject))
        code = secrets.token_urlsafe(32)
        row.handoff_hash = _hash(code)
        row.handoff_expires_at = self.now() + HANDOFF_TTL
        if link is not None:
            row.person_id = link.person_id
            self._audit(p, subject, message_type, "signed_in")
        else:
            row.subject = subject
            self._audit(p, subject, message_type, "unlinked")
        self.db.flush()
        return LaunchResult(code, link is not None)

    # ---- 3. hand-off ---------------------------------------------------------------------

    def _handoff(self, code: str) -> tuple[LtiLoginState, LtiPlatform]:
        row = self.db.scalar(select(LtiLoginState).where(
            LtiLoginState.handoff_hash == _hash(code)).with_for_update())
        if (row is None or row.handoff_used_at is not None or row.handoff_expires_at is None
                or row.handoff_expires_at < self.now()):
            raise NotFound
        p = self.db.get(LtiPlatform, row.platform_id)
        if p is None or p.status != "active":
            raise NotFound
        return row, p

    def open_session(self, code: str) -> tuple[User | None, str]:
        """The person to sign in (None when not linked yet: sign in, then link) and the path in
        the web app to go to."""
        row, p = self._handoff(code)
        path = urlparse(row.target_link_uri).path or "/"
        if row.person_id is None:
            return None, path
        row.handoff_used_at = self.now()
        user = self.db.get(User, row.person_id)
        if user is None or not self.access.belongs_to(user, p.organisation_id):
            self.db.flush()
            raise NotFound
        self.db.flush()
        return user, path

    def link_after_sign_in(self, code: str, user: User) -> str:
        """The person signed in to Rasikh themselves; link their platform account to them if
        they belong to the platform's school."""
        row, p = self._handoff(code)
        if row.subject is None or not self.access.belongs_to(user, p.organisation_id):
            raise NotFound
        self._link(p, row.subject, user.id, user.id)
        row.handoff_used_at = self.now()
        row.subject = None
        self.db.flush()
        return urlparse(row.target_link_uri).path or "/"

    def purge(self) -> int:
        return purge_expired(self.db, self.now())

    # ---- tool configuration for the school's LMS admin ------------------------------------

    def tool_configuration(self) -> dict[str, str]:
        api = f"{self.tool_base}/api/v1/interop/lti"
        return {"login_initiation_url": f"{api}/login", "redirect_uri": f"{api}/launch",
                "target_link_uri": f"{self.tool_base}/", "jwks_url": f"{api}/jwks",
                "note": "Open in a new window: Rasikh signs people in on its own site."}


def purge_expired(db: Session, now: datetime) -> int:
    """Delete expired login states. Run nightly by app/privacy/job.py."""
    cutoff = now - STATE_TTL - HANDOFF_TTL
    result = db.execute(delete(LtiLoginState).where(LtiLoginState.expires_at < cutoff))
    return int(getattr(result, "rowcount", 0) or 0)
