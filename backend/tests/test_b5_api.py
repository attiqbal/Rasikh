# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""B5 over HTTP: a teacher posts a notice and messages a parent; the parent reads it, replies,
gives media consent and opens the one-tap week summary; a teacher drafts, approves and (by the
scheduled run) sends the weekly message; uploads are raw bodies; outsiders get 404."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.main import app
from app.modules.comms import job
from app.modules.contracts import testing
from app.modules.learning_loop.api import get_clock
from tests.test_learner_profile_service import World, world  # noqa: F401
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login

API = "/api/v1/family"
NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)  # Monday 10:00 in Doha
THURSDAY = NOW + timedelta(days=3)


@pytest.fixture
def at() -> Iterator[list[datetime]]:
    now = [NOW]
    app.dependency_overrides[get_clock] = lambda: (lambda: now[0])
    with testing.fake_safeguarding(), testing.fake_file_store(), testing.fake_access_log():
        yield now
    app.dependency_overrides.pop(get_clock, None)


def test_family_flows_over_http(world: World, client: TestClient, session: Session,
                                at: list[datetime]) -> None:
    w, child = world, world.pupils[0]
    t = _staff_login(client, session, w.teacher)
    r = client.post(f"{API}/notices", headers=_idem(t), json={
        "organisation_id": str(base.SCHOOL), "class_id": str(base.CLASS),
        "audience": "families", "title_en": "Museum trip", "body_en": "Thursday, 9am.",
        "needs_ack": True})
    assert r.status_code == 201, r.text
    notice = r.json()["id"]
    r = client.post(f"{API}/threads", headers=_idem(t), json={
        "pupil_id": str(child), "other_id": str(w.parent), "topic": "Reading",
        "body": "Ali read beautifully today."})
    assert r.status_code == 201, r.text
    thread = r.json()["id"]
    r = client.post(f"{API}/classes/{base.CLASS}/weekly/build", headers=t)
    assert r.status_code == 200, r.text
    msg = next(m for m in r.json()["messages"] if m["pupil_id"] == str(child))
    r = client.post(f"{API}/classes/{base.CLASS}/weekly/approve", headers=t,
                    json={"message_ids": [msg["id"]]})
    assert r.json() == {"approved": 1}
    r = client.post(f"{API}/weekly/{msg['id']}/translation-draft", headers=t)
    assert r.status_code == 422  # no AI configured and not allowed: the teacher writes it

    # The scheduled run sends the approved message on the school's send day.
    assert job.run(session, THURSDAY)["weekly_sent"] == 1
    at[0] = THURSDAY

    p = _staff_login(client, session, w.parent)
    assert client.get(f"{API}/notifications", headers=p).json()["unread"] >= 2
    week = client.get(f"{API}/children/{child}/week", headers=p)
    assert week.status_code == 200, week.text
    assert week.json()["weekly_message"]["id"] == msg["id"]
    assert week.json()["notices_to_acknowledge"] == 1 and week.json()["messages_unread"] == 1
    r = client.post(f"{API}/notices/{notice}/open", headers=p,
                    json={"acknowledge": True, "pupil_id": str(child)})
    assert r.status_code == 200 and r.json()["acknowledged"] is True
    r = client.get(f"{API}/threads/{thread}", headers=p)
    assert r.status_code == 200 and r.json()["messages"][0]["from"] == "staff"
    r = client.post(f"{API}/threads/{thread}/messages", headers=_idem(p),
                    json={"body": "Thank you! We read every night."})
    assert r.status_code == 201, r.text
    r = client.post(f"{API}/children/{child}/media-consent", headers=p, json={"give": True})
    assert r.json() == {"media_consent": "given"}
    assert client.get(f"{API}/children/{w.pupils[1]}/week", headers=p).status_code == 404

    # A photo for the portfolio is a raw upload with its own Content-Type.
    t = _staff_login(client, session, w.teacher)
    r = client.post(f"{API}/classes/{base.CLASS}/pupils/{child}/portfolio/files?kind=photo",
                    headers={**t, "Content-Type": "image/jpeg"}, content=b"\xff\xd8jpeg")
    assert r.status_code == 201, r.text
    r = client.post(f"{API}/classes/{base.CLASS}/pupils/{child}/portfolio", headers=_idem(t),
                    json={"kind": "photo", "file_id": r.json()["file_id"],
                          "caption": "Our bridge", "caption_language": "en"})
    assert r.status_code == 201 and r.json()["status"] == "published"
    r = client.post(f"{API}/classes/{base.CLASS}/pupils/{child}/portfolio/files?kind=photo",
                    headers={**t, "Content-Type": "text/html"}, content=b"<html>")
    assert r.status_code == 422

    # Pupils see their own notices; another school's admin sees nothing.
    h = _pupil_login(client, w, child)  # type: ignore[arg-type]
    assert [n["id"] for n in client.get(f"{API}/me/notices", headers=h).json()] == [notice]
    assert client.get(f"{API}/threads/{thread}", headers=h).status_code == 404
    # A pupil opens a notice as themselves, whatever pupil the request names.
    r = client.post(f"{API}/notices/{notice}/open", headers=h,
                    json={"pupil_id": str(w.pupils[1])})
    assert r.status_code == 200, r.text
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{API}/threads/{thread}", headers=o).status_code == 404
    # Naming a pupil of this school does not let an outsider open its notice (26 Dec 2026 audit:
    # it used to return the notice and count a read). Only the pupil or their parent may.
    r = client.post(f"{API}/notices/{notice}/open", headers=o, json={"pupil_id": str(child)})
    assert r.status_code == 404, r.text
    assert client.get(f"{API}/classes/{base.CLASS}/weekly", headers=o).status_code == 404
    assert client.get(f"{API}/notices/{uuid.uuid4()}/reach", headers=o).status_code == 404


def test_surveys_over_http(world: World, client: TestClient, session: Session,
                           at: list[datetime]) -> None:
    from app.modules.tenancy.scopes import Level
    from tests.test_learner_profile_service import _set
    w, child = world, world.pupils[0]
    _set(w, "surveys.allowed", Level.NATION, base.NATION, True)
    _set(w, "surveys.enabled", Level.SCHOOL, base.SCHOOL, True)
    a = _staff_login(client, session, w.admin)
    r = client.post(f"{API}/schools/{base.SCHOOL}/surveys", headers=_idem(a), json={
        "audience": "parents", "opens_at": NOW.isoformat(),
        "closes_at": (NOW + timedelta(days=14)).isoformat()})
    assert r.status_code == 201, r.text
    survey = r.json()["id"]
    p = _staff_login(client, session, w.parent)
    assert [s["id"] for s in client.get(f"{API}/me/surveys", headers=p).json()] == [survey]
    r = client.post(f"{API}/me/surveys/{survey}/answers", headers=p,
                    json={"answers": {"f_informed": 4}})
    assert r.json() == {"recorded": True}
    assert client.get(f"{API}/me/surveys", headers=p).json() == []
    r = client.post(f"{API}/children/{child}/survey-consent", headers=p, json={"give": True})
    assert r.json() == {"consent": "give"}
    a = _staff_login(client, session, w.admin)  # the client holds one signed-in session
    res = client.get(f"{API}/schools/{base.SCHOOL}/surveys", headers=a).json()
    assert res[0]["answered"] == 1 and res[0]["items"] is None  # hidden below the minimum
    t = _staff_login(client, session, w.teacher)
    assert client.get(f"{API}/schools/{base.SCHOOL}/surveys", headers=t).status_code == 404
    pupil = _pupil_login(client, w, child)
    assert client.get(f"{API}/me/surveys", headers=pupil).json() == []  # no pupil survey open
