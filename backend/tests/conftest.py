"""Database fixtures. Each test session gets a fresh database built by the real migrations.

Needs PostgreSQL 16. Locally: EXAMUTOR_TEST_DATABASE_URL (default: the docker-compose database).
If the server is unreachable the DB tests skip locally, and fail in CI (CI=true) so a missing
service can never make the suite silently green.
"""

import json
import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

# --- b2031/B4 ---
# Older suites sign staff in with a password alone. The rollout switch for staff MFA is off for
# them; tests/test_b4_*.py switch it on through a settings override.
os.environ.setdefault("EXAMUTOR_STAFF_MFA_ENFORCED", "false")
# --- end B4 ---

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api import deps
from app.core.email import FakeEmailSender
from app.core.ratelimit import MemoryRateLimiter
from app.main import app
from app.modules.learn import traps

ADMIN_URL = os.environ.get(
    "EXAMUTOR_TEST_DATABASE_URL", "postgresql+psycopg://examutor:examutor@localhost:5432/postgres"
)


def _alembic(url: str) -> Config:
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


@pytest.fixture(scope="session")
def db_url() -> Iterator[str]:
    admin = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    name = f"examutor_test_{uuid.uuid4().hex[:8]}"
    try:
        with admin.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{name}"'))
    except OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("PostgreSQL not reachable; DB tests skipped")
    url = make_url(ADMIN_URL).set(database=name).render_as_string(hide_password=False)
    command.upgrade(_alembic(url), "head")
    yield url
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))


@pytest.fixture(scope="session")
def engine(db_url: str) -> Iterator[Engine]:
    eng = create_engine(db_url)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose work is rolled back after each test."""
    conn = engine.connect()
    trans = conn.begin()
    sess = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield sess
    sess.close()
    trans.rollback()
    conn.close()


@pytest.fixture
def mail() -> FakeEmailSender:
    return FakeEmailSender()


@pytest.fixture
def client(session: Session, mail: FakeEmailSender) -> Iterator[TestClient]:
    limiter = MemoryRateLimiter()
    app.dependency_overrides[deps.get_db] = lambda: session
    app.dependency_overrides[deps.get_mailer] = lambda: mail
    app.dependency_overrides[deps.get_limiter] = lambda: limiter
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def draft_traps(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The committed trap pages are approved; tests of draft gating need draft copies."""
    for f in traps.TRAP_DIR.glob("*.json"):
        raw = json.loads(f.read_text())
        raw["status"] = "draft"
        (tmp_path / f.name).write_text(json.dumps(raw))
    original = traps.load_all
    monkeypatch.setattr(traps, "load_all", lambda directory=tmp_path: original(directory))
