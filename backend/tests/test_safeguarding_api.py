"""B6 safeguarding over HTTP: a teacher raises a concern, the welfare team opens and closes it;
the raiser, other staff and other schools get 404, and case responses are never cached."""

import uuid
from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.modules.contracts import testing
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.learning_loop.api import get_clock
from tests.test_safeguarding_service import (  # noqa: F401
    SUMMARY,
    T0,
    World,
    access_log,
    world,
)

API = "/api/v1/safeguarding"
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password


@pytest.fixture
def at(client: TestClient) -> Iterator[None]:
    app.dependency_overrides[get_clock] = lambda: (lambda: T0 + timedelta(hours=1))
    with testing.fake_notifier():
        yield
    app.dependency_overrides.pop(get_clock, None)


def _login(client: TestClient, session: Session, user_id: uuid.UUID) -> dict[str, str]:
    u = session.get(User, user_id)
    assert u is not None
    u.password_hash = security.hash_password(PASSWORD)
    u.email_verified_at = T0
    session.flush()
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": u.email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def _idem(h: dict[str, str]) -> dict[str, str]:
    return {**h, "Idempotency-Key": uuid.uuid4().hex}


def test_raise_triage_and_close_over_http(world: World, client: TestClient,  # noqa: F811
                                          session: Session, at: None) -> None:
    w = world
    h = _login(client, session, w.teacher)
    r = client.post(f"{API}/orgs/{w.school}/concerns", headers=_idem(h),
                    json={"pupil_ids": [str(w.pupils[0])], "category": "bullying",
                          "summary": SUMMARY})
    assert r.status_code == 201, r.text
    cid = r.json()["concern_id"]
    assert client.get(f"{API}/concerns/{cid}", headers=h).status_code == 404
    mine = client.get(f"{API}/orgs/{w.school}/concerns/mine", headers=h).json()
    assert mine[0]["state"] == "open"

    h = _login(client, session, w.outsider)
    assert client.get(f"{API}/concerns/{cid}", headers=h).status_code == 404
    assert client.get(f"{API}/orgs/{w.school}/queue", headers=h).status_code == 404

    h = _login(client, session, w.welfare)
    q = client.get(f"{API}/orgs/{w.school}/queue", headers=h)
    assert q.status_code == 200 and q.headers["cache-control"] == "no-store"
    assert q.json()["concerns"][0]["concern_id"] == cid
    r = client.post(f"{API}/concerns/{cid}/triage", headers=_idem(h),
                    json={"category": "bullying", "urgency": "urgent"})
    assert r.status_code == 200 and r.json()["status"] == "triaged"
    r = client.post(f"{API}/concerns/{cid}/close", headers=_idem(h),
                    json={"outcome": "support_in_school", "note": "Plan agreed with family."})
    assert r.status_code == 200 and r.json()["status"] == "closed"
    r = client.post(f"{API}/concerns/{cid}/close", headers=_idem(h),
                    json={"outcome": "support_in_school", "note": "Again."})
    assert r.status_code == 422
