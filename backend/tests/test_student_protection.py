"""The ministry's Student Protection and Care Policy (MoEHE circular 15 of 2025) in safeguarding:
a named officer everyone can find, a way for pupils to ask for help, allegations against staff
that the person named never sees, referral at once when a child is in danger, and a yearly report
of counts and dates with no names."""

import json
import uuid
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts import testing
from app.modules.identity.models import User
from app.modules.safeguarding.models import CATEGORIES, Concern
from app.modules.safeguarding.protection import ProtectionService, school_year_of
from app.modules.safeguarding.service import Forbidden, NotFound, Refused
from app.modules.schools.models import Pupil
from app.modules.tenancy.memberships import Role
from tests.test_safeguarding_api import _idem, _login, at  # noqa: F401
from tests.test_safeguarding_service import (  # noqa: F401
    SUMMARY,
    T0,
    World,
    _raise,
    _set,
    _user,
    access_log,
    world,
)

API = "/api/v1/safeguarding"


@pytest.fixture
def w(world: World) -> World:  # noqa: F811
    return world


@pytest.fixture(autouse=True)
def notes() -> "object":
    with testing.fake_notifier() as fake:
        yield fake


def _p(w: World) -> ProtectionService:
    return ProtectionService(w.svc)


def _appoint(w: World, **values: object) -> dict[str, object]:
    return _p(w).appoint(w.leader, w.school, person_id=w.welfare, kind="officer",
                         values={"name": "Maryam", "phone": "4400 0000", **values}, now=T0,
                         client_key=uuid.uuid4().hex)


def _pupil_user(w: World, session: Session) -> uuid.UUID:
    u = _user(session)
    pupil = session.get(Pupil, w.pupils[0])
    assert pupil is not None
    pupil.user_id = u.id
    session.flush()
    return u.id


def _allege(w: World, about: uuid.UUID | None) -> uuid.UUID:
    r = w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0]],
                            category="staff_allegation", urgency="routine", summary=SUMMARY,
                            now=T0, client_key=uuid.uuid4().hex, about_person=about)
    return uuid.UUID(r["concern_id"])


# ---- the officer ---------------------------------------------------------------------------

def test_staff_pupil_and_parent_find_the_officer(w: World, session: Session) -> None:
    _appoint(w, covers="School trips")
    seen = _p(w).for_staff(w.teacher, w.school)
    assert [o["name"] for o in seen["officers"]] == ["Maryam"]
    assert "all" not in seen and seen["can_manage"] is False
    assert {"scap_schools", "police"} <= {c["key"] for c in seen["contacts"]}
    parent = _p(w).for_family(w.parent, w.pupils[0])
    assert parent["officers"][0]["phone"] == "4400 0000" and parent["can_ask"] is False
    assert "scap_schools" not in {c["key"] for c in parent["contacts"]}  # a line for schools
    assert _p(w).for_me(_pupil_user(w, session))["can_ask"] is True
    for person, pupil in ((w.parent, w.pupils[1]), (w.outsider, w.pupils[0])):
        with pytest.raises(NotFound):
            _p(w).for_family(person, pupil)
    with pytest.raises(Forbidden):
        _p(w).for_staff(w.outsider, w.school)
    _set(w, "safeguarding.officer_shown_to_families", False)
    assert _p(w).for_family(w.parent, w.pupils[0])["officers"] == []


def test_only_leaders_and_admins_name_officers_from_the_welfare_team(w: World) -> None:
    key = uuid.uuid4().hex
    for _ in range(2):  # sending it twice names one officer
        out = _p(w).appoint(w.admin, w.school, person_id=w.welfare, kind="officer",
                            values={"name": "Maryam"}, now=T0, client_key=key)
        assert len(out["all"]) == 1
    for who in (w.teacher, w.welfare, w.authority):
        with pytest.raises(Forbidden):
            _p(w).appoint(who, w.school, person_id=w.welfare2, kind="deputy",
                          values={"name": "x"}, now=T0, client_key=uuid.uuid4().hex)
    for person, code in ((w.teacher, "not_welfare"), (w.welfare, "already_officer")):
        with pytest.raises(Refused) as e:
            _p(w).appoint(w.leader, w.school, person_id=person, kind="deputy",
                          values={"name": "x"}, now=T0, client_key=uuid.uuid4().hex)
        assert e.value.code == code
    oid = uuid.UUID(out["all"][0]["officer_id"])
    with pytest.raises(Refused):
        _p(w).change(w.leader, oid, {"ministry_told_on": date(2027, 1, 1)}, T0)
    _p(w).change(w.leader, oid, {"ministry_told_on": date(2026, 10, 1)}, T0)
    ended = _p(w).end(w.leader, oid, T0)
    assert ended["officers"] == [] and ended["all"][0]["ended_on"] == "2026-10-04"


# ---- pupils ask for help --------------------------------------------------------------------

def test_a_pupil_can_tell_the_welfare_team(w: World, session: Session) -> None:
    me, key = _pupil_user(w, session), uuid.uuid4().hex
    for _ in range(2):
        assert w.svc.pupil_asks(me, category="abuse", danger_now=True, words="Please help me.",
                                now=T0, client_key=key) == {"received": True, "told": True}
    rows = w.svc.queue(w.welfare, w.school, T0)["concerns"]
    assert len(rows) == 1
    assert (rows[0]["source"], rows[0]["urgency"]) == ("pupil", "immediate")
    case = w.svc.case(w.welfare, uuid.UUID(rows[0]["concern_id"]), T0)
    assert case["summary"] == "Please help me." and case["report_now"] is True
    with pytest.raises(Forbidden):
        w.svc.pupil_asks(w.parent, category="other", danger_now=False, words="x", now=T0,
                         client_key=key)


# ---- allegations against staff ---------------------------------------------------------------

def test_the_person_named_never_sees_the_case(w: World, session: Session) -> None:
    cid = _allege(w, w.welfare)
    assert w.svc.queue(w.welfare, w.school, T0)["concerns"] == []
    assert w.svc.summary(w.welfare, w.school, T0)["counts"]["open"] == 0
    with pytest.raises(NotFound):
        w.svc.case(w.welfare, cid, T0)
    report = _p(w).report(w.welfare, w.school, None, T0)["concerns"]
    assert report["total"] == 0 and report["allegations"] == 0
    case = w.svc.case(w.welfare2, cid, T0)
    assert case["urgency"] == "urgent"  # never routine
    assert str(w.welfare) not in {s["person_id"] for s in case["staff"]}
    for call in (
        lambda: w.svc.triage(w.welfare2, cid, T0, category="staff_allegation", urgency="urgent",
                             assign_to=w.welfare, note=None, client_key="a" * 10),
        lambda: w.svc.grant_access(w.welfare2, cid, T0, person_id=w.welfare, reason="to see"),
        lambda: w.svc.escalate(w.welfare2, cid, T0, to="welfare_lead", to_person=w.welfare,
                               note="x", client_key="b" * 10)):
        with pytest.raises(Refused) as e:
            call()
        assert e.value.code == "named_in_case"


def test_no_notice_goes_to_the_person_named(w: World) -> None:
    with testing.fake_notifier() as fake:
        _allege(w, w.welfare)
    assert {n.recipient for n in fake} == {w.welfare2}


def test_a_pattern_alert_about_it_is_hidden_from_them_too(w: World) -> None:
    _set(w, "safeguarding.pattern_min_signals", 2)
    _raise(w)
    w.svc.raise_concern(w.colleague, w.school, pupil_ids=[w.pupils[0]],
                        category="staff_allegation", urgency="urgent", summary=SUMMARY, now=T0,
                        client_key=uuid.uuid4().hex, about_person=w.welfare)
    assert len(w.svc.queue(w.welfare2, w.school, T0)["concerns"]) == 3
    assert len(w.svc.queue(w.welfare, w.school, T0)["concerns"]) == 1


def test_a_leader_gets_a_case_no_welfare_member_can_handle(w: World,
                                                           session: Session) -> None:
    user = session.get(User, w.admin)
    assert user is not None
    admin = w.schools.actor(user)
    for ms, _ in w.schools.staff(admin, w.school):
        if ms.person_id == w.welfare2 and ms.role == Role.WELFARE_TEAM.value:
            w.schools.revoke_membership(admin, w.school, ms.id)
    ordinary = _raise(w)
    with testing.fake_notifier() as fake:
        cid = _allege(w, w.welfare)
    assert {n.recipient for n in fake} == {w.leader}
    q = w.svc.queue(w.leader, w.school, T0)["concerns"]
    assert [r["concern_id"] for r in q] == [str(cid)]
    assert w.svc.case(w.leader, cid, T0)["can_manage"] is True
    with pytest.raises(NotFound):
        w.svc.case(w.leader, ordinary, T0)


def test_the_screen_is_told_when_nobody_can_read_it(w: World, session: Session) -> None:
    user = session.get(User, w.admin)
    assert user is not None
    admin = w.schools.actor(user)
    for ms, _ in w.schools.staff(admin, w.school):
        if ms.role in (Role.WELFARE_TEAM.value, Role.SCHOOL_LEADER.value):
            w.schools.revoke_membership(admin, w.school, ms.id)
    r = w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0]], category="abuse",
                            urgency="urgent", summary=SUMMARY, now=T0,
                            client_key=uuid.uuid4().hex)
    assert r["received"] is True and r["told"] is False
    assert w.svc.pupil_asks(_pupil_user(w, session), category="other", danger_now=False,
                            words="Help", now=T0, client_key="k" * 10)["told"] is False


def test_an_allegation_closes_only_after_an_investigation_starts(w: World) -> None:
    cid = _allege(w, w.colleague)

    def close() -> dict[str, object]:
        return w.svc.close(w.welfare, cid, T0, outcome="noted", note="done",
                           client_key=uuid.uuid4().hex)

    for call in (close, lambda: w.svc.investigation(w.welfare, cid, T0, stage="finished",
                                                    note="x", client_key="c" * 10)):
        with pytest.raises(Refused) as e:
            call()
        assert e.value.code == "investigation_needed"
    case = w.svc.investigation(w.welfare, cid, T0, stage="started", note="Committee met.",
                               client_key="d" * 10)
    assert case["investigation"] == ["started"] and case["status"] == "in_progress"
    assert close()["status"] == "closed"
    with pytest.raises(Refused):
        w.svc.investigation(w.welfare, _raise(w), T0, stage="started", note="x",
                            client_key="e" * 10)


def test_only_an_allegation_names_staff_of_this_school(w: World) -> None:
    for category, about in (("bullying", w.colleague), ("staff_allegation", w.outsider)):
        with pytest.raises(Refused):
            w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0]], category=category,
                                urgency="urgent", summary=SUMMARY, now=T0,
                                client_key=uuid.uuid4().hex, about_person=about)
    assert str(w.outsider) not in {s["person_id"] for s in
                                   w.svc.staff_of_school(w.teacher, w.school)}
    with pytest.raises(Forbidden):
        w.svc.staff_of_school(w.parent, w.school)


# ---- referral and the yearly report ----------------------------------------------------------

def test_danger_asks_for_scap_or_the_police(w: World) -> None:
    cid = _raise(w, urgency="immediate", category="neglect")
    assert w.svc.case(w.welfare, cid, T0)["report_now"] is True
    w.svc.escalate(w.welfare, cid, T0, to="external_agency", agency_key="aman", note="x",
                   client_key="f" * 10)
    assert w.svc.case(w.welfare, cid, T0)["report_now"] is True
    case = w.svc.escalate(w.welfare, cid, T0, to="external_agency", agency_key="scap",
                          note="Called.", client_key="g" * 10)
    assert case["report_now"] is False
    assert case["escalations"][-1]["agency_key"] == "scap"
    with pytest.raises(Refused):  # "other" says who
        w.svc.escalate(w.welfare, cid, T0, to="external_agency", note="x", client_key="h" * 10)


def test_every_kind_of_concern_can_be_recorded(w: World, session: Session) -> None:
    for c in CATEGORIES:
        _raise(w, category=c)
    kinds = set(session.scalars(select(Concern.category).where(Concern.source == "teacher")))
    assert kinds == set(CATEGORIES)


def test_the_yearly_report_counts_and_never_names(w: World) -> None:
    _raise(w, at=T0 - timedelta(days=120))  # last school year
    danger = _raise(w, urgency="immediate", category="abuse")
    _raise(w)
    _allege(w, w.colleague)
    r = _p(w).report(w.leader, w.school, None, T0 + timedelta(days=2))
    state = {d["key"]: d["state"] for d in r["duties"]}
    assert r["school_year"] == "2026-2027" and r["concerns"]["total"] == 3
    assert r["concerns"]["read_late"] == 2
    assert state["officer_named"] == state["danger_reported"] == "missing"
    assert state["allegations_investigated"] == "missing"
    _appoint(w, ministry_told_on=date(2026, 9, 1))
    w.svc.escalate(w.welfare, danger, T0 + timedelta(hours=1), to="external_agency",
                   agency_key="police", note="Called.", client_key="i" * 10)
    r = _p(w).record_year(w.welfare, w.school, "2026-2027",
                          {"shared_with_staff_on": date(2026, 9, 2), "staff_trained": 40,
                           "policy_reviewed_on": date(2025, 1, 5)}, T0)
    state = {d["key"]: d["state"] for d in r["duties"]}
    assert all(state[k] == "done" for k in ("officer_named", "ministry_told",
                                            "shared_with_staff", "policy_reviewed",
                                            "danger_reported"))
    assert state["shared_with_families"] == "missing"
    assert r["concerns"]["by_agency"] == {"police": 1} and r["dates"]["staff_trained"] == 40
    text = json.dumps(r)
    names = w.svc.directory.pupil_names(w.school, w.pupils).values()
    assert SUMMARY not in text and not any(n in text for n in names)
    assert _p(w).report(w.leader, w.school, "2025-2026", T0)["concerns"]["total"] == 1


def test_who_may_read_and_record_the_year(w: World) -> None:
    for who in (w.teacher, w.parent, w.authority, w.outsider, w.admin):
        with pytest.raises(Forbidden):
            _p(w).report(who, w.school, None, T0)
    for year, values in (("2026", {}), ("2026-2028", {}),
                         ("2026-2027", {"staff_trained_on": date(2027, 1, 1)})):
        with pytest.raises(Refused):
            _p(w).record_year(w.leader, w.school, year, values, T0)
    assert school_year_of(date(2026, 7, 31)) == "2025-2026"


def test_the_policy_over_http(w: World, client: TestClient, session: Session,
                              at: None) -> None:  # noqa: F811
    h = _login(client, session, w.leader)
    r = client.post(f"{API}/orgs/{w.school}/officers", headers=_idem(h),
                    json={"person_id": str(w.welfare), "kind": "officer", "name": "Maryam"})
    assert r.status_code == 201, r.text
    assert client.get(f"{API}/orgs/{w.school}/protection-report", headers=h).status_code == 200
    assert client.put(f"{API}/orgs/{w.school}/protection-years/2026-2027", headers=h,
                      json={"shared_with_staff_on": "2026-09-01"}).status_code == 200
    me = _pupil_user(w, session)
    h = _login(client, session, me)
    assert client.get(f"{API}/me/help", headers=h).json()["officers"][0]["name"] == "Maryam"
    assert client.post(f"{API}/me/ask", headers=_idem(h),
                       json={"category": "bullying", "words": "It happens at break."}
                       ).status_code == 201
    assert client.get(f"{API}/orgs/{w.school}/queue", headers=h).status_code == 404
    h = _login(client, session, w.outsider)
    assert client.get(f"{API}/orgs/{w.school}/officers", headers=h).status_code == 404
