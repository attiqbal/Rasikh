"""The screens' API on real WS3 schools: the directory adapters reports (WS5) and the learner
profile (WS9) use, the reports and profile endpoints, and who may call them. Anything a caller
may not see is 404 (invariant 7); creating calls are idempotent (invariant 6)."""

import uuid
from collections.abc import Iterator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.modules.identity.models import User
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.learning_loop.api import get_clock
from app.modules.reports.ports import SchoolsReportsDirectory
from app.modules.schools.calendar import TermIn
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests import test_learning_loop_service as ws4
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login
from tests.test_learning_loop_service import T0, World, _diagnostic, world  # noqa: F401

REPORTS, PROFILE = "/api/v1/reports", "/api/v1/profile"
SEMESTERS = [TermIn("Semester 1", date(2026, 8, 24), date(2027, 1, 22), "الفصل الأول"),
             TermIn("Semester 2", date(2027, 1, 25), date(2027, 6, 25), "الفصل الثاني")]


@pytest.fixture
def at(client: TestClient) -> Iterator[list[timedelta]]:
    offset = [timedelta(hours=1)]
    app.dependency_overrides[get_clock] = lambda: (lambda: T0 + offset[0])
    yield offset
    app.dependency_overrides.pop(get_clock, None)


def _person(w: World, tag: str) -> User:
    u = User(email=f"{tag}-{uuid.uuid4().hex[:8]}@school.example.com", role="guardian",
             status="active")
    w.schools.db.add(u)
    w.schools.db.flush()
    return u


def _admin(w: World) -> User:
    u = w.schools.db.get(User, w.admin)
    assert u is not None
    return u


def _staff(w: World, role: Role) -> User:
    u = _person(w, role.value)
    w.schools.grant_staff(w.schools.actor(_admin(w)), ws4.SCHOOL, u.email, role)
    return u


def _parent_of(w: World, pupil: uuid.UUID) -> User:
    u = _person(w, "parent")
    w.schools.link_parent(w.schools.actor(_admin(w)), ws4.SCHOOL, u.email, pupil)
    return u


def _calendar(w: World) -> None:
    w.schools.set_calendar(w.schools.actor(_admin(w)), Level.SCHOOL, ws4.SCHOOL, "2026-2027",
                           "two_semesters", SEMESTERS, locked=False)


def test_directory_adapters_read_ws3(world: World) -> None:  # noqa: F811
    w = world
    d = SchoolsReportsDirectory(w.schools)
    assert d.periods(ws4.SCHOOL, 2026) == []  # no calendar yet
    _calendar(w)
    periods = d.periods(ws4.SCHOOL, 2026)
    assert [(p.seq, p.name_en, p.name_ar, p.ends_on) for p in periods] == [
        (1, "Semester 1", "الفصل الأول", date(2027, 1, 22)),
        (2, "Semester 2", "الفصل الثاني", date(2027, 6, 25))]
    assert d.teachers_of(ws4.CLASS) == [w.teacher]
    assert d.school_chain(ws4.SCHOOL).school == ws4.SCHOOL
    assert [c.id for c in d.classes(ws4.SCHOOL)] == [ws4.CLASS]
    assert d.classes(ws4.OTHER_SCHOOL) == []
    names = d.names(ws4.SCHOOL, [w.pupils[0], w.teacher])
    assert names[w.pupils[0]].startswith("Generated pupil") and "@" in names[w.teacher]
    parent = _parent_of(w, w.pupils[0])
    assert d.children_of(parent.id) == [w.pupils[0]]
    p = SchoolsProfileDirectory(w.schools)
    assert p.is_parent_of(parent.id, w.pupils[0]) and not p.is_parent_of(parent.id, w.pupils[1])
    assert [c.id for c in p.classes(ws4.SCHOOL)] == [ws4.CLASS]


def test_a_pupil_sees_their_classes_and_own_profile_only(
        world: World, client: TestClient, session: Session,  # noqa: F811
        at: list[timedelta]) -> None:
    w = world
    p = _pupil_login(client, w, w.pupils[0])
    me = client.get("/api/v1/schools/me", headers=p).json()
    assert [c["id"] for c in me["pupil"]["classes"]] == [str(ws4.CLASS)]
    mine = client.get(f"{PROFILE}/classes/{ws4.CLASS}/mine", headers=p)
    assert mine.status_code == 200, mine.text
    body = mine.json()
    assert body["audience"] == "pupil" and body["growth"]["percentile"] is None  # off by default
    assert "labels" in body and body["note"]
    # The class view (every pupil) is for staff only.
    assert client.get(f"{PROFILE}/classes/{ws4.CLASS}", headers=p).status_code == 404
    assert client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/summary?school_year=2026",
                      headers=p).status_code == 404


def test_the_teacher_class_view_names_pupils_and_outsiders_get_404(
        world: World, client: TestClient, session: Session,  # noqa: F811
        at: list[timedelta]) -> None:
    w = world
    h = _staff_login(client, session, w.teacher)
    assert client.post(f"{PROFILE}/classes/{ws4.CLASS}/refresh", headers=h).status_code == 200
    view = client.get(f"{PROFILE}/classes/{ws4.CLASS}", headers=h).json()
    assert len(view["pupils"]) == len(w.pupils)
    assert all(p["name"].startswith("Generated pupil") for p in view["pupils"])
    assert view["min_group"] >= 5 and all(p["percentile_now"] is None for p in view["pupils"])
    # Every loop subject has its own profile; a subject without official standards has none.
    for q in ("/refresh?subject=maths", "/refresh?subject=ai"):
        assert client.post(f"{PROFILE}/classes/{ws4.CLASS}{q}", headers=h).status_code == \
            (200 if "maths" in q else 422)
    # Leaders open the same view.
    lead = _staff_login(client, session, _staff(w, Role.SCHOOL_LEADER).id)
    seen = client.get(f"{PROFILE}/classes/{ws4.CLASS}", headers=lead)
    assert seen.status_code == 200 and len(seen.json()["pupils"]) == len(view["pupils"])
    maths = client.get(f"{PROFILE}/classes/{ws4.CLASS}?subject=maths", headers=h).json()
    assert (view["subject"], maths["subject"]) == ("arabic", "maths")
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{PROFILE}/classes/{ws4.CLASS}", headers=o).status_code == 404
    assert client.get(f"{REPORTS}/classes/{ws4.CLASS}/plans", headers=o).status_code == 404


def test_reports_over_http(world: World, client: TestClient, session: Session,  # noqa: F811
                           at: list[timedelta]) -> None:
    w = world
    leader = _staff(w, Role.SCHOOL_LEADER)
    welfare = _staff(w, Role.WELFARE_TEAM)
    h = _staff_login(client, session, leader.id)
    body = {"subject": "arabic", "school_year": 2026, "period_seq": 1}
    # No calendar: the period does not exist.
    assert client.post(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=_idem(h),
                       json=body).status_code == 404
    _calendar(w)
    r = client.post(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=_idem(h), json=body)
    assert r.status_code == 422  # the semester has not ended
    at[0] = date(2027, 1, 24) - T0.date()
    key = _idem(h)
    first = client.post(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=key, json=body)
    assert first.status_code == 201, first.text
    # Closing the whole period says so when no pupil took a check in any subject.
    none = client.post(f"{REPORTS}/orgs/{ws4.SCHOOL}/period-snapshots", headers=_idem(h),
                       json={"school_year": 2026, "period_seq": 2, "preview": True})
    assert none.status_code == 422 and "no pupil took a check" in none.text
    again = client.post(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=key, json=body)
    assert again.json()["id"] == first.json()["id"]  # idempotent
    snap = first.json()["id"]
    assert first.json()["period"]["name_ar"] == "الفصل الأول"
    listed = client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=h).json()
    assert [s["id"] for s in listed] == [snap]
    summary = client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/summary?school_year=2026", headers=h)
    assert summary.status_code == 200, summary.text
    assert client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/self-review?school_year=2026",
                      headers=h).status_code == 200
    # Results by teacher are off by default.
    off = client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots/{snap}/teachers", headers=h)
    assert off.status_code == 422
    # The teacher sees their class report; the welfare team sees the welfare view.
    t = _staff_login(client, session, w.teacher)
    assert client.get(f"{REPORTS}/classes/{ws4.CLASS}/snapshots/{snap}",
                      headers=t).status_code == 200
    assert client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/welfare", headers=t).status_code == 404
    wf = _staff_login(client, session, welfare.id)
    assert client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/welfare", headers=wf).status_code == 200
    # Another school's admin sees nothing.
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{REPORTS}/orgs/{ws4.SCHOOL}/snapshots", headers=o).status_code == 404
    assert client.get(f"{REPORTS}/classes/{ws4.CLASS}/snapshots/{snap}",
                      headers=o).status_code == 404


def test_parents_see_only_their_own_child(world: World, client: TestClient,  # noqa: F811
                                          session: Session, at: list[timedelta]) -> None:
    w = world
    parent = _parent_of(w, w.pupils[0])
    h = _staff_login(client, session, parent.id)
    me = client.get("/api/v1/schools/me", headers=h).json()
    assert [c["id"] for c in me["children"][0]["classes"]] == [str(ws4.CLASS)]
    assert client.get(f"{REPORTS}/children/{w.pupils[0]}", headers=h).json() == []
    own = client.get(f"{PROFILE}/children/{w.pupils[0]}/classes/{ws4.CLASS}", headers=h)
    assert own.status_code == 200 and own.json()["audience"] == "parent"
    for path in (f"{REPORTS}/children/{w.pupils[1]}",
                 f"{PROFILE}/children/{w.pupils[1]}/classes/{ws4.CLASS}"):
        assert client.get(path, headers=h).status_code == 404


def test_support_plans_over_http(world: World, client: TestClient,  # noqa: F811
                                 session: Session, at: list[timedelta]) -> None:
    w = world
    t = _staff_login(client, session, w.teacher)
    key = _idem(t)
    body = {"pupil_id": str(w.pupils[0]), "level": 1, "actions": "Reading with a partner",
            "review_on": "2026-10-01"}
    r = client.post(f"{REPORTS}/classes/{ws4.CLASS}/plans", headers=key, json=body)
    assert r.status_code == 201, r.text
    assert client.post(f"{REPORTS}/classes/{ws4.CLASS}/plans", headers=key,
                       json=body).json()["plan_id"] == r.json()["plan_id"]
    plans = client.get(f"{REPORTS}/classes/{ws4.CLASS}/plans", headers=t).json()
    assert [p["plan_id"] for p in plans] == [r.json()["plan_id"]]
    closed = client.put(f"{REPORTS}/plans/{r.json()['plan_id']}/closed", headers=t,
                        json={"reason": "met"})
    assert closed.status_code == 200 and closed.json()["status"] == "closed"
