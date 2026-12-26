import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.api.deps import get_engine
from app.main import app

client = TestClient(app)


def test_health_ok() -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_health_leaks_no_secrets() -> None:
    body = client.get("/api/v1/health").text.lower()
    assert "password" not in body and "database_url" not in body


def test_ready_says_ok_only_when_the_database_answers(engine: Engine) -> None:
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        r = client.get("/api/v1/health/ready")
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "database": "ok", "rate_limits": "ok"}
        # A database that is not there: the server is up, but no lesson can be served.
        dead = create_engine("postgresql+psycopg://nobody:wrong@127.0.0.1:1/none",
                             connect_args={"connect_timeout": 1})
        app.dependency_overrides[get_engine] = lambda: dead
        r = client.get("/api/v1/health/ready")
        assert r.status_code == 503
        assert r.json()["status"] == "unavailable" and r.json()["database"] == "unavailable"
        text = r.text.lower()
        assert "nobody" not in text and "127.0.0.1" not in text and "wrong" not in text
    finally:
        app.dependency_overrides.pop(get_engine, None)


def test_ready_notices_a_missing_rate_limit_store(engine: Engine,
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings
    monkeypatch.setenv("EXAMUTOR_RATE_LIMIT_BACKEND", "redis")
    monkeypatch.setenv("EXAMUTOR_REDIS_URL", "redis://127.0.0.1:1/0")
    get_settings.cache_clear()
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        r = client.get("/api/v1/health/ready")
        assert r.status_code == 503 and r.json()["rate_limits"] == "unavailable"
        assert r.json()["database"] == "ok"
    finally:
        app.dependency_overrides.pop(get_engine, None)
        monkeypatch.undo()
        get_settings.cache_clear()
