"""API docs are development-only; API answers are never cacheable; Redis limiter is atomic."""

import importlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.ratelimit import RedisRateLimiter
from app.main import app


def test_security_headers_on_api_answers() -> None:
    r = TestClient(app).get("/api/v1/me")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Cache-Control"] == "no-store"


def test_docs_disabled_outside_development(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.main as main

    # Other fixtures and tests hold (or later import) the original app object, so it is put back
    # after the reload: a fresh app left behind would split the suite across two apps.
    original_app = main.app
    monkeypatch.setenv("EXAMUTOR_ENV", "staging")
    get_settings.cache_clear()
    try:
        client = TestClient(importlib.reload(main).app)
        assert client.get("/api/v1/docs").status_code == 404
        assert client.get("/api/v1/openapi.json").status_code == 404
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
        importlib.reload(main)
        main.app = original_app


def test_saving_the_same_thing_twice_at_once_is_told_plainly(
        client: TestClient, session: Session) -> None:
    """The second of two simultaneous saves is a 409 with words, never a server error; a different
    database fault still fails loudly."""
    from app.api.deps import get_identity

    def clash(sql: str) -> object:
        def run() -> None:
            with session.begin_nested():
                session.execute(text(sql))
        return run
    session.execute(text("create temp table once (id int unique, n int not null)"))
    session.execute(text("insert into once values (1, 1)"))
    for sql, unique in (("insert into once values (1, 1)", True),
                        ("insert into once values (2, null)", False)):
        app.dependency_overrides[get_identity] = clash(sql)
        try:
            if unique:
                r = client.get("/api/v1/me")
                assert r.status_code == 409 and "already saved" in r.json()["detail"]
            else:
                with pytest.raises(IntegrityError):
                    client.get("/api/v1/me")
        finally:
            app.dependency_overrides.pop(get_identity, None)


class FakeRedis:
    def __init__(self) -> None:
        self.data: dict[str, int] = {}
        self.ttl: dict[str, int] = {}

    def set(self, name: str, value: int, nx: bool = False, ex: int | None = None) -> bool:
        if nx and name in self.data:
            return False
        self.data[name] = value
        if ex:
            self.ttl[name] = ex
        return True

    def incr(self, name: str) -> int:
        self.data[name] += 1
        return self.data[name]


def test_redis_limiter_sets_expiry_with_the_counter() -> None:
    fake = FakeRedis()
    limiter = RedisRateLimiter(fake)  # type: ignore[arg-type]
    assert [limiter.allow("k", 2, 60) for _ in range(3)] == [True, True, False]
    assert fake.ttl["rl:k"] == 60
