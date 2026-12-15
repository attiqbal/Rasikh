"""Shared HTTP plumbing for the adapters: one injectable `httpx.Client`, a cached OAuth token,
and errors that never carry a token, a body or a person's data."""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.modules.meetings.provider import ProviderError

TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def default_client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT)


class TokenCache:
    """Holds one access token until a minute before it expires."""

    def __init__(self, fetch: Callable[[], tuple[str, int]],
                 now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._fetch = fetch
        self._now = now
        self._token: str | None = None
        self._until = datetime.min.replace(tzinfo=UTC)

    def get(self) -> str:
        if self._token is None or self._now() >= self._until:
            token, seconds = self._fetch()
            self._token = token
            self._until = self._now() + timedelta(seconds=max(seconds - 60, 0))
        return self._token


class Api:
    """JSON calls to one provider with a bearer token."""

    def __init__(self, kind: str, base: str, client: httpx.Client,
                 token: TokenCache) -> None:
        self.kind = kind
        self.base = base.rstrip("/")
        self.client = client
        self.token = token

    def url(self, path: str) -> str:
        return path if path.startswith("https://") else f"{self.base}/{path.lstrip('/')}"

    def call(self, operation: str, method: str, path: str, *,
             json: Mapping[str, Any] | None = None, params: Mapping[str, str] | None = None,
             ok_missing: bool = False) -> Any:
        """Returns the decoded JSON body (or None for an empty one). With `ok_missing`, a 404
        returns None instead of raising."""
        try:
            r = self.client.request(method, self.url(path), json=json, params=params,
                                    headers={"Authorization": f"Bearer {self.token.get()}"})
        except httpx.HTTPError as exc:
            raise ProviderError(self.kind, operation) from exc
        if ok_missing and r.status_code == 404:
            return None
        if r.status_code >= 400:
            raise ProviderError(self.kind, operation, r.status_code)
        return r.json() if r.content else None


def token_request(kind: str, client: httpx.Client, url: str, *,
                  data: Mapping[str, str] | None = None, params: Mapping[str, str] | None = None,
                  auth: tuple[str | bytes, str | bytes] | None = None) -> tuple[str, int]:
    try:
        r = client.post(url, data=data, params=params, auth=auth) if auth else \
            client.post(url, data=data, params=params)
    except httpx.HTTPError as exc:
        raise ProviderError(kind, "token") from exc
    if r.status_code >= 400:
        raise ProviderError(kind, "token", r.status_code)
    body = r.json()
    token = body.get("access_token")
    if not isinstance(token, str):
        raise ProviderError(kind, "token")
    return token, int(body.get("expires_in", 3600))


def parse_time(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        t = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def iso_z(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
