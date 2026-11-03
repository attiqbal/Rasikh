"""The origin check (CSRF defence beside SameSite cookies), including the dev-only pattern that
lets a codespace's forwarded address call the API."""

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.api.deps import check_origin
from app.config import Settings

CODESPACE = r"https://[a-z0-9-]+-3000\.app\.github\.dev"


def _request(method: str, origin: str | None) -> Request:
    headers = [(b"origin", origin.encode())] if origin else []
    return Request({"type": "http", "method": method, "path": "/", "headers": headers})


def _settings(**kw: object) -> Settings:
    return Settings(allowed_origins=["http://localhost:3000"], **kw)  # type: ignore[arg-type]


def test_listed_origin_and_safe_methods_pass() -> None:
    check_origin(_request("POST", "http://localhost:3000"), _settings())
    check_origin(_request("GET", "https://evil.example"), _settings())
    check_origin(_request("POST", None), _settings())


def test_unlisted_origin_is_refused() -> None:
    with pytest.raises(HTTPException) as exc:
        check_origin(_request("POST", "https://evil.example"), _settings())
    assert exc.value.status_code == 403


def test_dev_pattern_allows_a_codespace_address_only() -> None:
    dev = _settings(env="development", allowed_origin_pattern=CODESPACE)
    check_origin(_request("POST", "https://fuzzy-space-train-x5p9-3000.app.github.dev"), dev)
    for bad in ("https://evil.example",
                "https://x-3000.app.github.dev.evil.example",
                "https://x-8000.app.github.dev",
                "http://x-3000.app.github.dev"):
        with pytest.raises(HTTPException):
            check_origin(_request("POST", bad), dev)


def test_dev_pattern_is_ignored_outside_development() -> None:
    prod = _settings(env="production", allowed_origin_pattern=CODESPACE)
    with pytest.raises(HTTPException):
        check_origin(_request("POST", "https://name-3000.app.github.dev"), prod)
