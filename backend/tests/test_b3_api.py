# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""B3 over HTTP: a teacher picks standards for the class, sets homework, a pupil hands it in, the
teacher releases feedback with next steps, the pupil answers them before seeing points, and the
gradebook shows the mark. Another school's staff get 404."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.main import app
from app.modules.contracts import testing as fakes
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.learning_loop.api import get_clock
from tests.test_learner_profile_service import World, world  # noqa: F401

A = "/api/v1/assignments"
G = "/api/v1/gradebook"
NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)  # Monday 10:00 in Doha
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password


@pytest.fixture
def wired(client: TestClient) -> Iterator[None]:
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    with fakes.fake_file_store(), fakes.fake_tag_store(), fakes.fake_evidence_sink(), \
            fakes.fake_notifier(), fakes.fake_access_log():
        yield
    app.dependency_overrides.pop(get_clock, None)


def _staff(client: TestClient, session: Session, user_id: uuid.UUID) -> dict[str, str]:
    u = session.get(User, user_id)
    assert u is not None
    u.password_hash = security.hash_password(PASSWORD)
    u.email_verified_at = NOW
    session.flush()
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": u.email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def _pupil(client: TestClient, w: World, pupil_id: uuid.UUID) -> dict[str, str]:
    user = w.schools.db.get(User, w.teacher)
    assert user is not None
    issued = w.schools.reset_sign_in(w.schools.actor(user), pupil_id)
    client.cookies.clear()
    r = client.post("/api/v1/schools/pupil-sign-in",
                    json={"username": issued.username, "secret": issued.secret})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def test_homework_round_trip_over_http(world: World, client: TestClient, session: Session,
                                       wired: None) -> None:
    w = world
    h = _staff(client, session, w.teacher)
    picker = client.get(f"{A}/classes/{base.CLASS}/standards", headers=h)
    assert picker.status_code == 200, picker.text
    ids = {s["id"] for s in picker.json()}
    assert {str(s) for s in w.standards[:2]} <= ids
    labels = client.get(f"{A}/labels", headers=h,
                        params=[("ids", str(s)) for s in w.standards[:2]]).json()
    assert set(labels) == {str(s) for s in w.standards[:2]}

    body = {"kind": "homework", "title": "Describe your home",
            "instructions": "Write five sentences.",
            "standard_ids": [str(s) for s in w.standards[:2]],
            "opens_at": NOW.isoformat(), "due_at": (NOW + timedelta(days=2)).isoformat(),
            "estimated_minutes": 20, "max_points": 10, "response_types": ["text"]}
    key = {**h, "Idempotency-Key": uuid.uuid4().hex}
    r = client.post(f"{A}/classes/{base.CLASS}", headers=key, json=body)
    assert r.status_code == 201, r.text
    again = client.post(f"{A}/classes/{base.CLASS}", headers=key, json=body)
    assert again.json()["id"] == r.json()["id"]  # idempotent
    aid = r.json()["id"]
    assert client.post(f"{A}/{aid}/publish", headers=h).json()["status"] == "published"

    pupil = w.pupils[0]
    p = _pupil(client, w, pupil)
    mine = client.get(f"{A}/classes/{base.CLASS}/me", headers=p).json()
    assert [x["id"] for x in mine] == [aid] and mine[0]["accepting"]
    assert client.put(f"{A}/{aid}/me", headers=p,
                      json={"text": "بيتي كبير وجميل."}).status_code == 200
    sub = client.post(f"{A}/{aid}/me/submit", headers=p)
    assert sub.json()["status"] == "submitted", sub.text

    h = _staff(client, session, w.teacher)
    rows = client.get(f"{A}/{aid}/submissions", headers=h).json()["pupils"]
    assert any(x["pupil_id"] == str(pupil) and x["submission"] for x in rows)
    waiting = client.get(f"{A}/to-mark", headers=h).json()  # the teacher's Today screen
    assert waiting == [{"assignment_id": aid, "class_id": str(base.CLASS),
                        "title": "Describe your home", "waiting": 1}]
    fb = client.put(f"{A}/{aid}/pupils/{pupil}/feedback", headers=h,
                    json={"points": 7, "release": True,
                          "next_steps": [{"text": "Add one sentence about your street."}]})
    assert fb.status_code == 200, fb.text
    grid = client.get(f"{G}/classes/{base.CLASS}", headers=h).json()
    row = next(x for x in grid["rows"] if x["pupil_id"] == str(pupil))
    assert row["marks"][aid]["points"] == 7
    assert client.get(f"{A}/to-mark", headers=h).json() == []

    p = _pupil(client, w, pupil)
    seen = client.get(f"{A}/{aid}/me/feedback", headers=p).json()
    assert seen[0]["points"] is None and seen[0]["points_hidden"]
    step = client.post(f"{A}/feedback/{seen[0]['id']}/steps/0", headers=p,
                       json={"response": "شارعنا هادئ وفيه أشجار."})
    assert step.status_code == 201, step.text
    assert client.get(f"{A}/{aid}/me/feedback", headers=p).json()[0]["points"] == 7
    assert client.get(f"{G}/classes/{base.CLASS}/me/map", headers=p).status_code == 200

    o = _staff(client, session, w.outsider)
    assert client.get(f"{A}/{aid}/submissions", headers=o).status_code == 404
    assert client.get(f"{A}/to-mark", headers=o).json() == []
    assert client.get(f"{A}/classes/{base.CLASS}/standards", headers=o).status_code == 404
