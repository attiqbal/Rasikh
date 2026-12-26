# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""What the family screens need from the server (22 December audit): staff see and end a class's
parent links, conversations name the child and both sides, staff see which notices they manage,
and a pupil's portfolio says whether they may add to it."""

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.schools import models as sm
from app.modules.tenancy.memberships import Role
from tests.test_b5_api import API, at  # noqa: F401
from tests.test_learner_profile_service import World, world  # noqa: F401
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login

SCHOOLS = "/api/v1/schools"


def _links() -> str:  # the fixture picks the class
    return f"{SCHOOLS}/classes/{base.CLASS}/parent-links"


def test_parent_links_are_listed_and_ended(world: World, client: TestClient, session: Session,
                                           at: list[datetime]) -> None:
    w, child = world, world.pupils[0]
    t = _staff_login(client, session, w.teacher)
    r = client.get(_links(), headers=t)
    assert r.status_code == 200, r.text
    rows = r.json()["links"]
    assert [r["pupil_id"] for r in rows] == [str(child)]
    assert rows[0]["parent_id"] == str(w.parent) and "@" in rows[0]["email"]
    gone = f"{SCHOOLS}/orgs/{base.SCHOOL}/parent-links/{rows[0]['id']}"
    assert client.delete(gone, headers=t).status_code == 404  # only a school admin
    p = _staff_login(client, session, w.parent)
    assert client.get(_links(), headers=p).status_code == 404
    assert client.get(f"{API}/children/{child}/week", headers=p).status_code == 200

    a = _staff_login(client, session, w.admin)
    assert client.delete(gone, headers=a).status_code == 200
    assert client.delete(gone, headers=a).status_code == 200  # idempotent
    assert client.get(_links(), headers=a).json()["links"] == []
    p = _staff_login(client, session, w.parent)
    assert client.get(f"{API}/children/{child}/week", headers=p).status_code == 404
    assert session.query(sm.MembershipRow).filter_by(
        person_id=w.parent, role=Role.PARENT.value, revoked_at=None).count() == 0


def test_a_parent_with_another_child_keeps_the_parent_role(
        world: World, client: TestClient, session: Session, at: list[datetime]) -> None:
    w = world
    a = _staff_login(client, session, w.admin)
    email = client.get(_links(), headers=a).json()["links"][0]["email"]
    r = client.put(f"{SCHOOLS}/orgs/{base.SCHOOL}/parent-links", headers=a,
                   json={"email": email, "pupil_id": str(w.pupils[1])})
    assert r.status_code == 200, r.text
    client.delete(f"{SCHOOLS}/orgs/{base.SCHOOL}/parent-links/{r.json()['link_id']}", headers=a)
    p = _staff_login(client, session, w.parent)
    assert client.get(f"{API}/children/{w.pupils[0]}/week", headers=p).status_code == 200
    assert client.get(f"{API}/children/{w.pupils[1]}/week", headers=p).status_code == 404


def test_names_notices_and_the_pupils_own_portfolio(
        world: World, client: TestClient, session: Session, at: list[datetime]) -> None:
    w, child = world, world.pupils[0]
    t = _staff_login(client, session, w.teacher)
    r = client.post(f"{API}/threads", headers=_idem(t), json={
        "pupil_id": str(child), "other_id": str(w.parent), "topic": "Reading", "body": "Well done"})
    assert r.status_code == 201 and r.json()["pupil_name"]
    # The parent's sign-in email is not a name: staff see "their parent" (audit of 26 Dec 2026).
    assert r.json()["parent_label"] is None and r.json()["staff_label"]
    client.post(f"{API}/notices", headers=_idem(t), json={
        "organisation_id": str(base.SCHOOL), "class_id": str(base.CLASS), "audience": "families",
        "title_en": "Trip", "body_en": "Thursday"})
    assert client.get(f"{API}/schools/{base.SCHOOL}/notices",
                      headers=t).json()[0]["can_manage"] is True
    p = _staff_login(client, session, w.parent)
    mine = client.get(f"{API}/threads", headers=p).json()[0]
    assert mine["mine_as"] == "parent" and "@" in mine["staff_label"] and mine["pupil_name"]
    r = client.get(f"{API}/children/{child}/survey-consent", headers=p)
    assert r.json() == {"needed": False, "consent": None}  # surveys are off
    assert client.get(f"{API}/children/{w.pupils[1]}/survey-consent",
                      headers=p).status_code == 404
    k = _pupil_login(client, w, child)
    r = client.get(f"{API}/me/classes/{base.CLASS}/portfolio", headers=k)
    assert r.json()["can_add"] is False and r.json()["media_consent"] == "none"
