"""Request dependencies shared by every router: database session, services, the signed-in user,
CSRF and origin checks, rate limiting.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.core.email import EmailSender, build_email_sender
from app.core.ratelimit import RateLimiter, build_rate_limiter, hashed
from app.db import make_engine
from app.modules.identity import security
from app.modules.identity.google import GoogleClient, HttpGoogleClient
from app.modules.identity.models import AuthSession, User
from app.modules.identity.service import AuthError, IdentityService

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@lru_cache
def get_engine() -> Engine:
    return make_engine()


@lru_cache
def get_mailer() -> EmailSender:
    return build_email_sender()


@lru_cache
def get_limiter() -> RateLimiter:
    return build_rate_limiter()


def get_db(engine: Engine = Depends(get_engine)) -> Iterator[Session]:
    with sessionmaker(engine, expire_on_commit=False)() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


def get_identity(
    db: Session = Depends(get_db),
    mailer: EmailSender = Depends(get_mailer),
    settings: Settings = Depends(get_settings),
) -> IdentityService:
    return IdentityService(db, mailer, settings)


def get_google(settings: Settings = Depends(get_settings)) -> GoogleClient | None:
    """None when Sign in with Google is not set up (no client id)."""
    if not settings.google_client_id:
        return None
    return HttpGoogleClient(settings.google_client_id, settings.google_client_secret)


def check_origin(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Reject browser requests from other sites (defence in depth beside SameSite cookies)."""
    origin = request.headers.get("origin")
    if request.method in SAFE_METHODS or not origin or origin in settings.allowed_origins:
        return
    # The pattern is a dev convenience only; it is ignored outside development.
    pattern = settings.allowed_origin_pattern
    if pattern and settings.env == "development" and re.fullmatch(pattern, origin):
        return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Origin not allowed")


def client_key(request: Request) -> str:
    return hashed(request.client.host if request.client else "unknown")


def limit(request: Request, limiter: RateLimiter, name: str, who: str, max_hits: int,
          seconds: int) -> None:
    if not limiter.allow(f"{name}:{hashed(who)}", max_hits, seconds):
        minutes = max(1, round(seconds / 60))
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many attempts. Try again in {minutes} minute{'s' if minutes != 1 else ''}.",
            headers={"Retry-After": str(seconds)})


@dataclass
class Principal:
    user: User
    session: AuthSession


def current_principal(
    request: Request,
    identity: IdentityService = Depends(get_identity),
    settings: Settings = Depends(get_settings),
    x_csrf_token: str | None = Header(default=None),
    _origin: None = Depends(check_origin),
) -> Principal:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    try:
        user, sess = identity.resolve_session(token)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required") from exc
    if request.method not in SAFE_METHODS and (
        not x_csrf_token or security.token_hash(x_csrf_token) != sess.csrf_hash
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF token missing or wrong")
    return Principal(user, sess)
