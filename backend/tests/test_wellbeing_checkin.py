"""The wellbeing check-in: three yeses before anyone is asked, read only by the pupil's class
teachers and the welfare team, never by anything that reports, and deleted when it should be."""

import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.contracts import testing
from app.modules.schools.models import Organisation, Pupil
from app.modules.tenancy.scopes import Level
from app.modules.wellbeing import method
from app.modules.wellbeing.models import CheckIn, Consent
from app.modules.wellbeing.ports import SchoolsWellbeingDirectory
from app.modules.wellbeing.service import NotFound, Refused, WellbeingService
from tests.test_safeguarding_api import _idem, _login, at  # noqa: F401
from tests.test_safeguarding_service import (  # noqa: F401
    T0,
    FakeAccessLog,
    World,
    _set,
    _user,
    access_log,
    world,
)

API = "/api/v1/wellbeing"
HARD = {"belonging": 3, "worry": 1, "sleep": 2}


@pytest.fixture
def w(world: World) -> World:  # noqa: F811
    return world


@pytest.fixture(autouse=True)
def notes() -> "object":
    with testing.fake_notifier() as fake:
        yield fake


@pytest.fixture
def svc(w: World, session: Session) -> WellbeingService:
    return WellbeingService(session, SchoolsWellbeingDirectory(w.schools), w.schools.store)


def _nation(w: World) -> uuid.UUID:
    org = w.schools.db.get(Organisation, w.school)
    assert org is not None
    return org.nation_id


def _on(w: World) -> None:
    nation = _nation(w)
    w.schools.store.write("wellbeing.checkin_permitted", Level.NATION, nation, True,
                          locked=False, actor_id=w.authority)
    _set(w, "wellbeing.checkin_enabled", True)


def _child(w: World, session: Session, i: int = 0) -> uuid.UUID:
    u = _user(session)
    pupil = session.get(Pupil, w.pupils[i])
    assert pupil is not None
    pupil.user_id = u.id
    session.flush()
    return u.id


def _key() -> str:
    return uuid.uuid4().hex


# ---- the rule ------------------------------------------------------------------------------

def test_the_only_thing_worked_out_is_why_to_look_in() -> None:
    assert method.reasons({"belonging": 1, "worry": 2, "sleep": None}, False) == []
    assert method.reasons({"belonging": 3, "worry": 2, "sleep": 3}, True) == [
        "asked", "belonging", "sleep"]


def test_school_weeks_start_on_sunday() -> None:
    assert method.week_of(date(2026, 10, 4)) == date(2026, 10, 4)  # a Sunday
    assert method.week_of(date(2026, 10, 10)) == date(2026, 10, 4)
    assert not method.is_due(date(2026, 10, 4), date(2026, 10, 17), 2)
    assert method.is_due(date(2026, 10, 4), date(2026, 10, 18), 2)


# ---- three yeses ---------------------------------------------------------------------------

def test_nobody_is_asked_until_authority_school_and_parent_all_say_yes(
        w: World, svc: WellbeingService, session: Session) -> None:
    me = _child(w, session)
    assert svc.mine(me, T0)["offered"] is False
    _set(w, "wellbeing.checkin_enabled", True)
    svc.choose(w.parent, w.pupils[0], True, T0)
    assert svc.mine(me, T0)["offered"] is False  # the authority has not permitted it
    with pytest.raises(NotFound):
        svc.answer(me, HARD, False, T0, _key())
    _on(w)
    assert svc.mine(me, T0)["due"] is True
    assert svc.mine(_child(w, session, 1), T0)["offered"] is False  # no parent has said yes
    _set(w, "wellbeing.checkin_min_grade", 6)
    assert svc.mine(me, T0)["offered"] is False
    assert svc.choice(w.parent, w.pupils[0])["asked"] is False


def test_a_real_pupil_without_recorded_consent_is_never_asked(
        w: World, svc: WellbeingService, session: Session) -> None:
    _on(w)
    me = _child(w, session)
    svc.choose(w.parent, w.pupils[0], True, T0)
    pupil = session.get(Pupil, w.pupils[0])
    assert pupil is not None
    pupil.generated, pupil.consent_status = False, "pending"
    session.flush()
    assert svc.mine(me, T0)["offered"] is False


def test_a_parents_no_counts_even_where_the_authority_does_not_ask_first(
        w: World, svc: WellbeingService, session: Session) -> None:
    _on(w)
    nation = _nation(w)
    w.schools.store.write("wellbeing.checkin_needs_parent_yes", Level.NATION, nation, False,
                          locked=False, actor_id=w.authority)
    me = _child(w, session)
    assert svc.mine(me, T0)["offered"] is True
    svc.choose(w.parent, w.pupils[0], False, T0)
    assert svc.mine(me, T0)["offered"] is False


def test_taking_back_consent_deletes_the_answers(
        w: World, svc: WellbeingService, session: Session) -> None:
    _on(w)
    me = _child(w, session)
    svc.choose(w.parent, w.pupils[0], True, T0)
    svc.choose(w.parent, w.pupils[0], True, T0)  # saying it twice records it once
    svc.answer(me, HARD, False, T0, _key())
    out = svc.choose(w.parent, w.pupils[0], False, T0 + timedelta(hours=1))
    assert (out["granted"], out["answered"]) == (False, True)
    assert session.scalar(select(func.count()).select_from(CheckIn)) == 0
    assert session.scalar(select(func.count()).select_from(Consent)) == 2
    with pytest.raises(NotFound):
        svc.choose(w.parent, w.pupils[1], True, T0)  # not their child


# ---- answering -----------------------------------------------------------------------------

def _ready(w: World, svc: WellbeingService, session: Session) -> uuid.UUID:
    _on(w)
    svc.choose(w.parent, w.pupils[0], True, T0)
    return _child(w, session)


def test_answering_is_optional_question_by_question_and_once_a_period(
        w: World, svc: WellbeingService, session: Session) -> None:
    me, key = _ready(w, svc, session), _key()
    for bad in ({}, {"worry": 4}):
        with pytest.raises(Refused):
            svc.answer(me, bad, False, T0, _key())
    for _ in range(2):  # sent twice, saved once
        assert svc.answer(me, {"sleep": 1}, False, T0, key)["saved"] is True
    row = session.scalars(select(CheckIn)).one()
    assert (row.belonging, row.sleep, row.method_version) == (None, 1, "checkin-v1")
    with pytest.raises(Refused) as e:
        svc.answer(me, HARD, False, T0 + timedelta(days=8), _key())
    assert e.value.code == "already"
    assert svc.mine(me, T0 + timedelta(days=14))["due"] is True


def test_asking_to_talk_tells_the_teacher_and_the_team_without_a_name(
        w: World, svc: WellbeingService, session: Session,
        notes: list[testing.SentNotification]) -> None:
    me = _ready(w, svc, session)
    assert svc.answer(me, {}, True, T0, _key())["told"] is True
    assert {n.recipient for n in notes} == {w.teacher, w.welfare, w.welfare2}
    assert all(dict(n.data) == {"organisation_id": str(w.school)} for n in notes)


# ---- who reads -----------------------------------------------------------------------------

def test_only_the_class_teacher_and_welfare_team_read_answers(
        w: World, svc: WellbeingService, session: Session,
        access_log: FakeAccessLog) -> None:  # noqa: F811
    me = _ready(w, svc, session)
    svc.answer(me, HARD, False, T0, _key())
    klass = w.schools.classes_of_pupil(w.pupils[0])[0].id
    for reader in (w.teacher, w.welfare):
        view = svc.class_view(reader, klass)
        assert (view["taking_part"], view["not_taking_part"]) == (1, 2)
        [p] = view["pupils"]
        assert p["checkins"][0]["look_in"] == ["belonging"]
        assert (reader, (w.pupils[0],), "b6.wellbeingCheckins") in access_log.seen
    assert svc.school_view(w.welfare, w.school)["pupils"][0]["class"] == "5A"
    for other in (w.colleague, w.leader, w.admin, w.authority, w.outsider, w.parent, me):
        with pytest.raises(NotFound):
            svc.class_view(other, klass)
        with pytest.raises(NotFound):
            svc.school_view(other, w.school)
    with pytest.raises(NotFound):
        svc.school_view(w.teacher, w.school)  # their own class, not the school
    _set(w, "wellbeing.checkin_teachers_see", False)
    with pytest.raises(NotFound):
        svc.class_view(w.teacher, klass)
    _set(w, "wellbeing.checkin_enabled", False)
    with pytest.raises(NotFound):
        svc.class_view(w.welfare, klass)


def test_saying_an_adult_looked_in(w: World, svc: WellbeingService, session: Session) -> None:
    me = _ready(w, svc, session)
    svc.answer(me, HARD, True, T0, _key())
    cid = session.scalars(select(CheckIn.id)).one()
    for other in (w.colleague, w.leader, w.outsider, w.parent):
        with pytest.raises(NotFound):
            svc.followed_up(other, cid, T0)
    svc.followed_up(w.teacher, cid, T0)
    svc.followed_up(w.welfare, cid, T0 + timedelta(days=1))
    row = session.get(CheckIn, cid)
    assert row is not None and (row.followed_up_by, row.followed_up_at) == (w.teacher, T0)


# ---- keeping -------------------------------------------------------------------------------

def test_old_answers_go_even_after_the_school_stops_asking(
        w: World, svc: WellbeingService, session: Session) -> None:
    me = _ready(w, svc, session)
    svc.answer(me, HARD, False, T0, _key())
    _set(w, "wellbeing.checkin_enabled", False)
    assert svc.purge_expired(T0 + timedelta(weeks=26)) == 0
    assert svc.purge_expired(T0 + timedelta(weeks=26, minutes=1)) == 1


def test_no_reporting_code_mentions_the_answers() -> None:
    """The import contracts stop other modules calling this one; this stops them reading its
    tables by name."""
    root = Path(__file__).parents[1] / "app"
    found = [str(p.relative_to(root)) for p in root.rglob("*.py")
             if "wellbeing_checkins" in p.read_text(encoding="utf-8")
             and "modules/wellbeing/" not in p.as_posix()]
    assert found == []


# ---- over HTTP -----------------------------------------------------------------------------

def test_over_http(w: World, client: TestClient, session: Session,
                   at: None) -> None:  # noqa: F811
    _on(w)
    me = _child(w, session)
    klass = w.schools.classes_of_pupil(w.pupils[0])[0].id
    h = _login(client, session, w.parent)
    at_child = f"{API}/children/{w.pupils[0]}/choice"
    assert client.get(at_child).json()["asked"] is True
    assert client.put(at_child, headers=h, json={"granted": True}).json()["granted"] is True
    h = _login(client, session, me)
    assert client.get(f"{API}/mine").json()["due"] is True
    assert client.post(f"{API}/mine", headers=_idem(h), json={"worry": 9}).status_code == 422
    assert client.post(f"{API}/mine", headers=_idem(h), json=HARD).status_code == 201
    again = client.post(f"{API}/mine", headers=_idem(h), json=HARD)
    assert (again.status_code, again.json()["detail"]["error"]) == (409, "already")
    assert client.get(f"{API}/classes/{klass}").status_code == 404
    h = _login(client, session, w.teacher)
    assert client.get(f"{API}/reader?class_id={klass}").json() == {"can_read": True}
    assert client.get(f"{API}/reader?org_id={w.school}").json() == {"can_read": False}
    [p] = client.get(f"{API}/classes/{klass}").json()["pupils"]
    cid = p["checkins"][0]["checkin_id"]
    assert client.put(f"{API}/checkins/{cid}/followed-up", headers=h).status_code == 204
    assert client.get(f"{API}/schools/{w.school}").status_code == 404
    _login(client, session, w.leader)
    assert client.get(f"{API}/reader?class_id={klass}&org_id={w.school}").json() == {
        "can_read": False}
    assert client.get(f"{API}/classes/{klass}").status_code == 404
