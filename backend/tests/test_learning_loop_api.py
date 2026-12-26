"""WS4 learning loop over HTTP: a teacher sets the diagnostic, a pupil signs in through WS3, sits
it and sees their own results; other pupils and other schools get 404."""

import uuid
from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.learning_loop.api import get_clock
from tests.test_learning_loop_service import T0, World, _diagnostic, world  # noqa: F401

API = "/api/v1/loop"
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password


@pytest.fixture
def at(client: TestClient) -> Iterator[list[timedelta]]:
    """The server clock for these requests: T0 plus the offset in the list."""
    offset = [timedelta(hours=1)]
    app.dependency_overrides[get_clock] = lambda: (lambda: T0 + offset[0])
    yield offset
    app.dependency_overrides.pop(get_clock, None)


def _staff_login(client: TestClient, session: Session, user_id: uuid.UUID) -> dict[str, str]:
    u = session.get(User, user_id)
    assert u is not None
    u.password_hash = security.hash_password(PASSWORD)
    u.email_verified_at = T0
    session.flush()
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": u.email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def _pupil_login(client: TestClient, w: World, pupil_id: uuid.UUID) -> dict[str, str]:
    user = w.schools.db.get(User, w.teacher)
    assert user is not None
    teacher = w.schools.actor(user)
    issued = w.schools.reset_sign_in(teacher, pupil_id)
    client.cookies.clear()
    r = client.post("/api/v1/schools/pupil-sign-in",
                    json={"username": issued.username, "secret": issued.secret})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def _idem(h: dict[str, str]) -> dict[str, str]:
    return {**h, "Idempotency-Key": uuid.uuid4().hex}


def test_a_pupil_sits_the_diagnostic_over_http(world: World, client: TestClient,  # noqa: F811
                                               session: Session, at: list[timedelta]) -> None:
    w = world
    win = _diagnostic(w)
    h = _staff_login(client, session, w.teacher)
    assert [x["id"] for x in client.get(f"{API}/classes/{_class(w)}/windows",
                                        headers=h).json()] == [str(win)]
    key = _idem(h)
    r = client.post(f"{API}/classes/{_class(w)}/checks", headers=key,
                    json={"window_id": str(win)})
    assert r.status_code == 201, r.text
    again = client.post(f"{API}/classes/{_class(w)}/checks", headers=key,
                        json={"window_id": str(win)})
    assert again.json()["id"] == r.json()["id"]  # idempotent
    assignment = r.json()["id"]

    pupil = w.pupils[0]
    p = _pupil_login(client, w, pupil)
    mine = client.get(f"{API}/classes/{_class(w)}/mine", headers=p).json()
    assert [a["assignment_id"] for a in mine["assignments"]] == [assignment]
    s = client.post(f"{API}/assignments/{assignment}/sittings", headers=_idem(p))
    assert s.status_code == 201, s.text
    sid = s.json()["id"]
    view = client.get(f"{API}/sittings/{sid}", headers=p).json()
    assert view["questions"] and all("correct_answer" not in q for q in view["questions"])
    for q in view["questions"]:
        r = client.put(f"{API}/sittings/{sid}/answers/{q['question_version_id']}", headers=p,
                       json={"answer": "A", "revision": 1, "time_ms": 30_000})
        assert r.status_code == 200 and r.json()["is_correct"] is None
    assert client.get(f"{API}/sittings/{sid}/results", headers=p).status_code == 422
    assert client.post(f"{API}/sittings/{sid}/submit", headers=p).json()["status"] == "submitted"
    res = client.get(f"{API}/sittings/{sid}/results", headers=p).json()
    assert res["standards"] and all(x["band"] == 1 and x["placeholder_note"]
                                    for x in res["standards"])

    # Screens open on the subject they last worked on; a pupil who has done nothing gets none.
    assert client.get(f"{API}/start-subject", headers=p).json() == {"subject": "arabic"}
    # Another pupil cannot see it; the teacher sees the class picture.
    other = _pupil_login(client, w, w.pupils[1])
    assert client.get(f"{API}/sittings/{sid}", headers=other).status_code == 404
    assert client.get(f"{API}/start-subject", headers=other).json() == {"subject": None}
    h = _staff_login(client, session, w.teacher)
    assert client.get(f"{API}/start-subject", headers=h).json() == {"subject": "arabic"}
    pic = client.get(f"{API}/classes/{_class(w)}/windows/{win}/picture", headers=h).json()
    assert pic["sat"] == 1 and pic["reportable"] is False


def test_other_schools_get_404(world: World, client: TestClient, session: Session,  # noqa: F811
                               at: list[timedelta]) -> None:
    w = world
    win = _diagnostic(w)
    h = _staff_login(client, session, w.outsider)
    assert client.get(f"{API}/classes/{_class(w)}/windows", headers=h).status_code == 404
    r = client.post(f"{API}/classes/{_class(w)}/checks", headers=_idem(h),
                    json={"window_id": str(win)})
    assert r.status_code == 404


def test_practice_over_http_gives_hints_and_feedback(world: World,  # noqa: F811
                                                     client: TestClient, session: Session,
                                                     at: list[timedelta]) -> None:
    from tests.test_learning_loop_service import STANDARDS

    w = world
    h = _staff_login(client, session, w.teacher)
    r = client.post(f"{API}/classes/{_class(w)}/practice", headers=_idem(h), json={
        "standard_ids": [str(STANDARDS[0])], "opens_at": T0.isoformat(),
        "closes_at": (T0 + timedelta(days=7)).isoformat()})
    assert r.status_code == 201, r.text
    p = _pupil_login(client, w, w.pupils[2])
    sid = client.post(f"{API}/assignments/{r.json()['id']}/sittings",
                      headers=_idem(p)).json()["id"]
    q = client.get(f"{API}/sittings/{sid}", headers=p).json()["questions"][0]
    qid = q["question_version_id"]
    hint = client.post(f"{API}/sittings/{sid}/questions/{qid}/hint", headers=p).json()
    assert hint["hint"] and hint["hints_used"] == 1
    saved = client.put(f"{API}/sittings/{sid}/answers/{qid}", headers=p,
                       json={"answer": "B", "revision": 1, "confidence": "think"}).json()
    assert saved["is_correct"] is False and saved["feedback"]["correct_answer"] == "A"

    # Audit of 26 Dec 2026: finishing early showed every unasked question and no word on how
    # it went. While practice is open the view says nothing about right or wrong; once the
    # pupil finishes it shows only what they answered, each marked, and a count.
    during = client.get(f"{API}/sittings/{sid}", headers=p).json()
    assert "summary" not in during and all("is_correct" not in x for x in during["questions"])
    assert len(during["questions"]) > 1, "more questions were waiting"
    assert client.post(f"{API}/sittings/{sid}/submit", headers=_idem(p)).status_code == 200
    after = client.get(f"{API}/sittings/{sid}", headers=p).json()
    assert after["status"] == "submitted"
    assert after["summary"] == {"answered": 1, "right": 0}
    assert [x["question_version_id"] for x in after["questions"]] == [qid]
    assert after["questions"][0]["is_correct"] is False and after["questions"][0]["answer"] == "B"


def _class(w: World) -> uuid.UUID:
    from tests import test_learning_loop_service as t

    return t.CLASS
