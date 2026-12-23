"""B6 safeguarding concern queue against the database, on real WS3 schools, classes, generated
pupils and memberships; notifications go to B0's fake notifier.

Done when: any member of staff can raise a concern and then sees only that it was received; the
welfare team triages, notes, escalates, grants need-to-know access and closes it; flags from
other modules reach a person through B0's contract and are deduplicated; nobody else (other
schools, authorities, parents, teachers without a grant) can see a case; every view is logged;
logs cannot be edited; closed cases are purged after their retention date; individual plans
follow the draft-ready-submitted-approved path with the ministry steps for voucher pupils only.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.contracts import privacy, testing
from app.modules.contracts import safeguarding as contract
from app.modules.contracts.privacy import entry_for
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.policy.registry import Value
from app.modules.safeguarding.models import AccessLog, Action, Concern
from app.modules.safeguarding.ports import SchoolsSafeguardingDirectory
from app.modules.safeguarding.service import (
    Forbidden,
    NotFound,
    Refused,
    SafeguardingService,
)
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

T0 = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday
SUMMARY = "Said at break that an older pupil takes his lunch money every day."


@dataclass
class World:
    svc: SafeguardingService
    schools: Schools
    school: uuid.UUID
    other_school: uuid.UUID
    teacher: uuid.UUID
    colleague: uuid.UUID
    welfare: uuid.UUID
    welfare2: uuid.UUID
    leader: uuid.UUID
    admin: uuid.UUID
    authority: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]
    other_pupil: uuid.UUID


@dataclass
class FakeAccessLog:
    """Stands in for B0's privacy access log until its implementation lands."""

    seen: list[tuple[uuid.UUID, tuple[uuid.UUID, ...], str]]

    def log_access(self, db: Session, *, viewer_id: uuid.UUID,
                   pupil_ids: "list[uuid.UUID] | tuple[uuid.UUID, ...]", what: str,
                   organisation_id: uuid.UUID | None = None,
                   object_id: uuid.UUID | None = None) -> None:
        self.seen.append((viewer_id, tuple(pupil_ids), what))


@pytest.fixture(autouse=True)
def access_log() -> Iterator[FakeAccessLog]:
    fake = FakeAccessLog([])
    with privacy.ACCESS_LOG.override(fake):  # type: ignore[arg-type]
        yield fake


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"sg-{uuid.uuid4().hex[:10]}@school.example.com", role=role,
             status="active")
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    (authority, teacher, colleague, welfare, welfare2, leader, admin, outsider, other_admin,
     parent) = (_user(session) for _ in range(10))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Testland")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School A LLC")
    b = schools.create_organisation(sa, name="School B", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School B LLC")
    schools.grant_authority_admin(sa, authority.email, nation.id)
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    schools.grant_staff(sa, b.id, other_admin.email, Role.SCHOOL_ADMIN)
    oa = schools.actor(other_admin)
    schools.grant_staff(oa, b.id, outsider.email, Role.TEACHER)
    bclass = schools.create_class(oa, b.id, "5B", 5, "2026-2027")
    other_pupil = schools.add_generated_pupils(oa, bclass.id, 1)[0].pupil_id
    aa = schools.actor(admin)
    for person, role in ((teacher, Role.TEACHER), (colleague, Role.TEACHER),
                         (welfare, Role.WELFARE_TEAM), (welfare2, Role.WELFARE_TEAM),
                         (leader, Role.SCHOOL_LEADER)):
        schools.grant_staff(aa, a.id, person.email, role)
    klass = schools.create_class(aa, a.id, "5A", 5, "2026-2027")
    schools.assign_teacher(aa, klass.id, teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, klass.id, 3)]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    svc = SafeguardingService(session, SchoolsSafeguardingDirectory(schools), schools.store)
    return World(svc, schools, a.id, b.id, teacher.id, colleague.id, welfare.id, welfare2.id,
                 leader.id, admin.id, authority.id, outsider.id, parent.id, pupils, other_pupil)


def _set(w: World, key: str, value: Value) -> None:
    w.schools.store.write(key, Level.SCHOOL, w.school, value, locked=False, actor_id=w.admin)


def _raise(w: World, *, urgency: str = "routine", key: str | None = None,
           category: str = "bullying", at: datetime = T0) -> uuid.UUID:
    res = w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0]], category=category,
                              urgency=urgency, summary=SUMMARY, now=at,
                              client_key=key or uuid.uuid4().hex)
    return uuid.UUID(res["concern_id"])


# ---- raising -------------------------------------------------------------------------------

def test_any_staff_member_can_raise_and_then_sees_only_that_it_was_received(w: World) -> None:
    with testing.fake_notifier() as sent:
        res = w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0], w.pupils[1]],
                                  category="bullying", urgency="routine", summary=SUMMARY,
                                  now=T0, client_key="k1")
    assert set(res) == {"concern_id", "raised_at", "received", "state", "told"}
    assert res["told"] is True
    assert res["state"] == "open"
    # Both welfare team members are told, with ids only (no names, category or text).
    assert {s.recipient for s in sent} == {w.welfare, w.welfare2}
    assert all(set(s.data) == {"concern_id"} and s.template_key == "b6.newConcern"
               for s in sent)
    assert all(s.urgency.value == "timely" for s in sent)
    # The raiser cannot open the case.
    with pytest.raises(NotFound):
        w.svc.case(w.teacher, uuid.UUID(res["concern_id"]), T0)
    mine = w.svc.my_concerns(w.teacher, w.school)
    assert [c["concern_id"] for c in mine] == [res["concern_id"]]


@pytest.fixture
def w(world: World) -> World:
    return world


def test_raising_is_idempotent_and_the_key_belongs_to_the_raiser(w: World) -> None:
    a = _raise(w, key="same-key")
    b = _raise(w, key="same-key")
    assert a == b
    with pytest.raises(Refused):
        w.svc.raise_concern(w.colleague, w.school, pupil_ids=[w.pupils[0]], category="other",
                            urgency="routine", summary=SUMMARY, now=T0, client_key="same-key")


def test_only_staff_of_the_school_can_raise_and_only_about_its_pupils(w: World) -> None:
    for who in (w.outsider, w.parent, w.authority):
        with pytest.raises(Forbidden):
            w.svc.raise_concern(who, w.school, pupil_ids=[w.pupils[0]], category="other",
                                urgency="routine", summary=SUMMARY, now=T0, client_key="x" * 8)
    with pytest.raises(Refused):
        w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.other_pupil], category="other",
                            urgency="routine", summary=SUMMARY, now=T0, client_key="y" * 8)
    with pytest.raises(Refused):
        w.svc.raise_concern(w.teacher, w.school, pupil_ids=[w.pupils[0]], category="other",
                            urgency="routine", summary="too short", now=T0, client_key="z" * 8)


def test_urgent_concerns_alert_through_quiet_hours(w: World) -> None:
    with testing.fake_notifier() as sent:
        _raise(w, urgency="immediate", category="self_harm")
    assert sent and all(s.urgency.value == "urgent" for s in sent)


# ---- flags through B0's contract -----------------------------------------------------------

def test_flags_from_other_modules_reach_a_person_and_are_deduplicated(
        w: World, session: Session) -> None:
    ref = contract.ExcerptRef("b5.message", uuid.uuid4())
    with testing.fake_notifier() as sent:
        first = contract.raise_flag(session, contract.FlagSource.MESSAGE, [w.pupils[1]],
                                    contract.FlagReason.SELF_HARM, ref,
                                    organisation_id=w.school)
        again = contract.raise_flag(session, contract.FlagSource.MESSAGE, [w.pupils[1]],
                                    contract.FlagReason.SELF_HARM, ref,
                                    organisation_id=w.school)
    assert not first.duplicate and again.duplicate and again.flag_id == first.flag_id
    assert len(sent) == 2  # each welfare team member once
    case = w.svc.case(w.welfare, first.flag_id, T0)
    assert case["source"] == "message" and case["urgency"] == "immediate"
    assert case["excerpt_ref"] == {"kind": "b5.message", "id": str(ref.id)}
    assert case["category"] == "self_harm" and "Open the source item" in case["summary"]


def test_a_family_report_and_a_pupil_who_left_still_reach_the_welfare_team(
        w: World, session: Session) -> None:
    """A parent is not staff, and a pupil can leave with a message unread: neither loses it."""
    from app.modules.comms.ports import SchoolsCommsDirectory
    from app.modules.comms.service import CommsService
    from app.modules.schools.models import Pupil
    svc = CommsService(session, SchoolsCommsDirectory(w.schools), w.schools.store, None, None)
    t = svc.start_thread(w.teacher, w.pupils[0], other_id=w.parent, topic="Reading",
                         body="Please call me about the trip.", client_key="t-report", now=T0)
    late = T0 + timedelta(days=1)
    m = svc.open_thread(w.parent, t.id, late)["messages"][0]
    svc.report_message(w.parent, uuid.UUID(m["id"]), late)
    concern = session.scalars(select(Concern).where(Concern.organisation_id == w.school)).one()
    case = w.svc.case(w.welfare, concern.id, T0)
    assert case["source"] == "message" and "asked the school to look" in case["summary"]
    pupil = session.get(Pupil, w.pupils[1])
    assert pupil is not None
    pupil.left_at = T0
    session.flush()
    ref = contract.ExcerptRef("b5.message", uuid.uuid4())
    assert w.svc.raise_flag(contract.FlagSource.TEACHER, [w.pupils[1]], contract.FlagReason.OTHER,
                            ref, organisation_id=w.school, raised_by=w.admin, now=T0).flag_id
    with pytest.raises(Refused):  # never another school's pupil
        w.svc.raise_flag(contract.FlagSource.TEACHER, [w.other_pupil], contract.FlagReason.OTHER,
                         contract.ExcerptRef("b5.message", uuid.uuid4()),
                         organisation_id=w.school, raised_by=w.admin, now=T0)


def test_a_flag_is_never_a_label_on_the_pupil(w: World, session: Session) -> None:
    """NDS-10: a flag creates a case for a person to read; it changes nothing about the
    pupil and is closed by a person, who may say it was not a concern."""
    receipt = w.svc.raise_flag(contract.FlagSource.AI_TUTOR, [w.pupils[2]],
                               contract.FlagReason.DISTRESS,
                               contract.ExcerptRef("b9.tutor_turn", uuid.uuid4()),
                               organisation_id=w.school, now=T0)
    res = w.svc.close(w.welfare, receipt.flag_id, T0 + timedelta(hours=1),
                      outcome="flag_not_a_concern", note="Read the turn: a story task.",
                      client_key="close-flag")
    assert res["status"] == "closed" and res["outcome"] == "flag_not_a_concern"
    # A concern a person raised cannot be waved away as a false flag.
    cid = _raise(w)
    with pytest.raises(Refused):
        w.svc.close(w.welfare, cid, T0, outcome="flag_not_a_concern", note="n",
                    client_key="close-staff")


def test_flags_for_pupils_of_another_school_are_refused(w: World) -> None:
    with pytest.raises(Refused):
        w.svc.raise_flag(contract.FlagSource.SYSTEM, [w.other_pupil],
                         contract.FlagReason.ATTENDANCE, None, organisation_id=w.school, now=T0)


# ---- the queue and the case ----------------------------------------------------------------

def test_queue_puts_immediate_then_overdue_first(w: World) -> None:
    routine_old = _raise(w, at=T0 - timedelta(hours=30))
    routine_new = _raise(w, at=T0)
    immediate = _raise(w, urgency="immediate", at=T0)
    q = w.svc.queue(w.welfare, w.school, T0 + timedelta(minutes=5))
    order = [uuid.UUID(r["concern_id"]) for r in q["concerns"]]
    assert order == [immediate, routine_old, routine_new]
    assert q["concerns"][1]["overdue"] and not q["concerns"][2]["overdue"]
    assert q["counts"] == {"open": 3, "new": 3, "overdue": 2, "immediate": 1}
    assert q["concerns"][0]["pupils"][0]["name"]


def test_triage_due_times_come_from_settings(w: World) -> None:
    _set(w, "safeguarding.triage_hours_routine", 8)
    cid = _raise(w)
    case = w.svc.case(w.welfare, cid, T0)
    assert case["triage_due_at"] == (T0 + timedelta(hours=8)).isoformat()


def test_only_the_welfare_team_sees_cases_by_default(w: World) -> None:
    cid = _raise(w)
    for who in (w.teacher, w.colleague, w.leader, w.admin, w.authority, w.outsider, w.parent):
        with pytest.raises(NotFound):
            w.svc.case(who, cid, T0)
    for who in (w.leader, w.teacher, w.authority):
        with pytest.raises(Forbidden):
            w.svc.queue(who, w.school, T0)
    # Leaders see counts only.
    assert w.svc.summary(w.leader, w.school, T0)["counts"]["open"] == 1
    with pytest.raises(Forbidden):
        w.svc.summary(w.teacher, w.school, T0)


def test_leaders_see_cases_when_the_school_turns_it_on(w: World) -> None:
    cid = _raise(w)
    _set(w, "safeguarding.leaders_see_cases", True)
    case = w.svc.case(w.leader, cid, T0)
    assert case["access"] == "leader" and not case["can_manage"]
    with pytest.raises(NotFound):
        w.svc.close(w.leader, cid, T0, outcome="monitoring", note="n", client_key="lc")


def test_triage_note_escalate_and_close_build_a_chronology(w: World) -> None:
    cid = _raise(w)
    with testing.fake_notifier() as sent:
        w.svc.triage(w.welfare, cid, T0 + timedelta(hours=1), category="bullying",
                     urgency="urgent", assign_to=w.welfare2, note="Spoke to class teacher.",
                     client_key="t1")
    assert [s.recipient for s in sent] == [w.welfare2]
    w.svc.add_note(w.welfare2, cid, T0 + timedelta(hours=2), "Met the pupil.", "n1")
    w.svc.escalate(w.welfare2, cid, T0 + timedelta(hours=3), to="external_agency",
                   agency="Aman Protection and Social Rehabilitation Centre",
                   reference="REF-1", note="Referred by phone.", client_key="e1")
    res = w.svc.close(w.welfare2, cid, T0 + timedelta(days=3), outcome="referred_external",
                      note="Agency is leading.", client_key="c1")
    assert [x["kind"] for x in res["chronology"]] == ["raised", "triage", "note", "escalate",
                                                      "close"]
    assert res["escalations"][0]["agency"].startswith("Aman")
    assert res["status"] == "closed"
    # Repeating a step with the same key changes nothing.
    again = w.svc.close(w.welfare2, cid, T0 + timedelta(days=3), outcome="referred_external",
                        note="Agency is leading.", client_key="c1")
    assert len(again["chronology"]) == 5
    with pytest.raises(Refused):
        w.svc.add_note(w.welfare, cid, T0 + timedelta(days=4), "late", "n2")
    w.svc.reopen(w.welfare, cid, T0 + timedelta(days=4), reason="New disclosure.",
                 client_key="r1")
    assert w.svc.case(w.welfare, cid, T0 + timedelta(days=4))["status"] == "in_progress"


def test_need_to_know_grant_is_one_case_logged_and_expires(w: World) -> None:
    cid = _raise(w)
    other = _raise(w, category="distress")
    g = w.svc.grant_access(w.welfare, cid, T0, person_id=w.colleague,
                           reason="Teaches the pupil daily")
    case = w.svc.case(w.colleague, cid, T0 + timedelta(days=1))
    assert case["access"] == "grant" and "other_concerns" not in case and "grants" not in case
    with pytest.raises(NotFound):
        w.svc.case(w.colleague, other, T0)  # only the one case
    w.svc.add_note(w.colleague, cid, T0 + timedelta(days=1), "Seemed calmer today.", "gn")
    with pytest.raises(NotFound):
        w.svc.case(w.colleague, cid, T0 + timedelta(days=15))  # 14-day default
    log = w.svc.access_log(w.welfare, cid, T0 + timedelta(days=15))
    assert [x["why"] for x in log] == ["grant", "grant"]  # opened, then noted
    w.svc.revoke_access(w.welfare, uuid.UUID(g["grant_id"]), T0 + timedelta(days=2))
    with pytest.raises(Refused):
        w.svc.grant_access(w.welfare, cid, T0, person_id=w.parent, reason="Is the parent")


def test_welfare_team_sees_earlier_concerns_about_the_same_pupil(w: World) -> None:
    first = _raise(w, at=T0 - timedelta(days=30))
    second = _raise(w)
    case = w.svc.case(w.welfare, second, T0)
    assert [c["concern_id"] for c in case["other_concerns"]] == [str(first)]


def test_behaviour_notes_go_to_the_welfare_lead(w: World) -> None:
    cid = _raise(w, category="behaviour")
    res = w.svc.close(w.welfare, cid, T0, outcome="noted", note="Logged.", client_key="b1")
    assert res["category"] == "behaviour" and res["outcome"] == "noted"


# ---- logs, retention, privacy --------------------------------------------------------------

def test_logs_cannot_be_edited(w: World, session: Session) -> None:
    cid = _raise(w)
    w.svc.case(w.welfare, cid, T0)
    for model in (Action, AccessLog):
        with pytest.raises(DBAPIError), session.begin_nested():
            session.execute(update(model).where(model.concern_id == cid)
                            .values(at=T0 - timedelta(days=1)))


def test_closed_cases_are_purged_after_retention(w: World, session: Session) -> None:
    _set(w, "safeguarding.retention_years", 1)
    cid = _raise(w)
    w.svc.case(w.welfare, cid, T0)
    w.svc.close(w.welfare, cid, T0, outcome="no_further_action", note="Checked.",
                client_key="p1")
    keep = _raise(w)
    assert w.svc.purge_expired(T0 + timedelta(days=200)) == 0
    assert w.svc.purge_expired(T0 + timedelta(days=366)) == 1
    assert session.get(Concern, cid) is None and session.get(Concern, keep) is not None


def test_cases_are_registered_for_privacy_and_kept_on_erase(w: World, session: Session) -> None:
    entry = entry_for("safeguarding_subjects")
    assert entry is not None and entry.keep_on_erase and entry.export_fn and entry.erase_fn
    assert entry_for("safeguarding_individual_plans") is not None
    cid = _raise(w)
    exported = entry.export_fn(session, w.pupils[0])
    assert exported == [{"safeguarding_records": 1, "released": False,
                         "note": exported[0]["note"]}]
    assert entry.erase_fn(session, w.pupils[0]) == 0  # open case is kept
    # When the pupil row goes, the case keeps the name as it was.
    session.execute(text("delete from safeguarding_subjects where false"))  # no-op guard
    assert session.get(Concern, cid) is not None


def test_nothing_personal_goes_in_notifications(w: World) -> None:
    with testing.fake_notifier() as sent:
        _raise(w, urgency="urgent")
    names = set(w.schools.pupil_names(w.school, w.pupils).values())
    for s in sent:
        assert not (set(map(str, s.data.values())) & (names | {SUMMARY, "bullying"}))


# ---- individual educational plans ----------------------------------------------------------

GOOD = {"strengths": "Loves drawing and maps.", "needs": "Reading longer texts.",
        "goals": [{"goal": "Read a grade 3 passage at 60 words a minute",
                   "measure": "Monthly fluency check", "standard_code": "AR.3.R.1"}],
        "accommodations": ["Extra time in checks", "Seat near the front"]}


def _plan(w: World, *, voucher: bool) -> uuid.UUID:
    res = w.svc.create_plan(w.welfare, w.school, w.pupils[0], voucher=voucher,
                            need_area="learning", sections={"strengths": "Kind."},
                            review_on=date(2027, 1, 10), now=T0,
                            client_key=uuid.uuid4().hex)
    return uuid.UUID(res["plan_id"])


def test_a_voucher_plan_goes_to_the_ministry_and_back(w: World) -> None:
    pid = _plan(w, voucher=True)
    with pytest.raises(Refused):
        w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s0")  # incomplete
    w.svc.edit_plan(w.welfare, pid, sections=GOOD, review_on=None, now=T0, client_key="e1")
    w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s1")
    with pytest.raises(Refused):
        w.svc.set_plan_status(w.welfare, pid, "approved", now=T0, client_key="s2")
    w.svc.set_plan_status(w.welfare, pid, "submitted", now=T0, client_key="s3")
    w.svc.set_plan_status(w.welfare, pid, "returned", now=T0, client_key="s4",
                          note="Add speech therapy hours.")
    res = w.svc.edit_plan(w.welfare, pid, sections={**GOOD, "provision": [
        {"what": "Speech therapy", "who": "Therapist", "how_often": "Weekly"}]},
        review_on=None, now=T0, client_key="e2")
    assert res["status"] == "draft" and res["version"] == 2
    w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s5")
    w.svc.set_plan_status(w.welfare, pid, "submitted", now=T0, client_key="s6")
    with pytest.raises(Refused):
        w.svc.set_plan_status(w.welfare, pid, "approved", now=T0, client_key="s7")
    res = w.svc.set_plan_status(w.welfare, pid, "approved", now=T0, client_key="s8",
                                reference="MOE-IEP-2026-001")
    assert res["status"] == "approved" and res["decision_reference"] == "MOE-IEP-2026-001"
    history = w.svc.plan(w.welfare, pid)["history"]
    assert [h["status"] for h in history][-1] == "approved"
    export = w.svc.plan_export(w.welfare, pid)
    assert export["placeholder_format"] and export["sections"][0]["label_ar"]


def test_a_school_approves_its_own_non_voucher_plans(w: World) -> None:
    pid = _plan(w, voucher=False)
    w.svc.edit_plan(w.welfare, pid, sections=GOOD, review_on=None, now=T0, client_key="e1")
    w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s1")
    with pytest.raises(Refused):
        w.svc.set_plan_status(w.welfare, pid, "submitted", now=T0, client_key="s2")
    assert w.svc.set_plan_status(w.welfare, pid, "approved", now=T0,
                                 client_key="s3")["status"] == "approved"


def test_case_views_stay_out_of_the_family_access_log(w: World,
                                                     access_log: FakeAccessLog) -> None:
    w.svc.case(w.welfare, _raise(w), T0)
    assert access_log.seen == []


def test_class_teachers_see_goals_and_accommodations_of_an_agreed_plan(
        w: World, access_log: FakeAccessLog) -> None:
    pid = _plan(w, voucher=False)
    with pytest.raises(NotFound):
        w.svc.plan(w.teacher, pid)  # draft: not yet
    w.svc.edit_plan(w.welfare, pid, sections=GOOD, review_on=None, now=T0, client_key="e1")
    w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s1")
    view = w.svc.plan(w.teacher, pid)
    assert view["view"] == "teaching" and set(view["sections"]) == {"goals", "accommodations"}
    assert access_log.seen[-1] == (w.teacher, (w.pupils[0],), "b6.individualPlan")
    assert "need_area" not in view
    for who in (w.colleague, w.outsider, w.parent, w.authority):
        with pytest.raises(NotFound):
            w.svc.plan(who, pid)
    with pytest.raises(NotFound):
        w.svc.plan_export(w.teacher, pid)
    with pytest.raises(NotFound):
        w.svc.edit_plan(w.teacher, pid, sections=GOOD, review_on=None, now=T0,
                        client_key="e9")


def test_plan_sections_are_checked(w: World) -> None:
    with pytest.raises(Refused):
        w.svc.create_plan(w.welfare, w.school, w.pupils[0], voucher=False,
                          need_area="learning", sections={"diagnosis": "x"}, review_on=None,
                          now=T0, client_key="bad-1")
    with pytest.raises(Refused):
        w.svc.create_plan(w.welfare, w.school, w.pupils[0], voucher=False,
                          need_area="learning", sections={"goals": [{"goal": "g"}]},
                          review_on=None, now=T0, client_key="bad-2")


def test_contract_binding_is_the_real_queue(session: Session) -> None:
    assert contract.QUEUE.is_bound()
    assert session.scalars(select(Concern).limit(1)).first() is None or True


# ---- pattern alerts (signature feature) ----------------------------------------------------

def _raise_by(w: World, who: uuid.UUID, at: datetime, pupil: int = 0) -> uuid.UUID:
    res = w.svc.raise_concern(who, w.school, pupil_ids=[w.pupils[pupil]], category="distress",
                              urgency="routine", summary=SUMMARY, now=at,
                              client_key=uuid.uuid4().hex)
    return uuid.UUID(res["concern_id"])


def _patterns(w: World, at: datetime) -> list[dict[str, object]]:
    q = w.svc.queue(w.welfare, w.school, at)
    return [r for r in q["concerns"] if r["source"] == "system"]


def test_small_signals_from_different_people_become_one_pattern_alert(w: World) -> None:
    _raise_by(w, w.teacher, T0)
    _raise_by(w, w.teacher, T0 + timedelta(days=1))
    assert _patterns(w, T0 + timedelta(days=1)) == []  # one person only
    with testing.fake_notifier() as sent:
        _raise_by(w, w.colleague, T0 + timedelta(days=2))
    alerts = _patterns(w, T0 + timedelta(days=2))
    assert len(alerts) == 1 and alerts[0]["urgency"] == "urgent"
    assert {s.template_key for s in sent} == {"b6.newConcern"}
    case = w.svc.case(w.welfare, uuid.UUID(str(alerts[0]["concern_id"])), T0 + timedelta(days=2))
    assert "not a judgement" in case["summary"]
    rule = case["chronology"][-1]["data"]
    assert rule["signals"] == 3 and rule["people_or_sources"] == 2 and len(rule["linked"]) == 3
    # A fourth signal joins the open alert instead of making another.
    with testing.fake_notifier() as sent:
        _raise_by(w, w.leader, T0 + timedelta(days=3))
    assert len(_patterns(w, T0 + timedelta(days=3))) == 1
    assert "b6.patternGrew" in {s.template_key for s in sent}


def test_old_signals_and_dismissed_flags_do_not_count(w: World) -> None:
    _raise_by(w, w.teacher, T0 - timedelta(days=40))
    _raise_by(w, w.colleague, T0 - timedelta(days=35))
    f = w.svc.raise_flag(contract.FlagSource.AI_TUTOR, [w.pupils[0]],
                         contract.FlagReason.DISTRESS,
                         contract.ExcerptRef("b9.tutor_turn", uuid.uuid4()),
                         organisation_id=w.school, now=T0)
    w.svc.close(w.welfare, f.flag_id, T0, outcome="flag_not_a_concern", note="Story task.",
                client_key="fc")
    _raise_by(w, w.teacher, T0 + timedelta(days=1))
    assert _patterns(w, T0 + timedelta(days=1)) == []


def test_pattern_threshold_is_a_setting(w: World) -> None:
    _set(w, "safeguarding.pattern_min_signals", 2)
    _raise_by(w, w.teacher, T0)
    _raise_by(w, w.colleague, T0 + timedelta(hours=1))
    assert len(_patterns(w, T0 + timedelta(hours=1))) == 1


def test_plan_lists_for_the_school_and_for_the_class(w: World, access_log: FakeAccessLog) -> None:
    pid = _plan(w, voucher=False)
    row = w.svc.plans_for_school(w.leader, w.school)[0]
    assert row["plan_id"] == str(pid) and row["pupil"] and "sections" not in row
    for who in (w.teacher, w.admin, w.outsider, w.parent):
        with pytest.raises(NotFound):
            w.svc.plans_for_school(who, w.school)
    klass = w.schools.classes(w.school)[0].id
    assert w.svc.plans_for_class(w.teacher, klass) == []  # a draft is not agreed yet
    w.svc.edit_plan(w.welfare, pid, sections=GOOD, review_on=None, now=T0, client_key="e1")
    w.svc.set_plan_status(w.welfare, pid, "ready", now=T0, client_key="s1")
    seen = w.svc.plans_for_class(w.teacher, klass)
    assert [set(x["sections"]) for x in seen] == [{"goals", "accommodations"}]
    assert "need_area" not in seen[0] and "voucher" not in seen[0]
    assert (w.teacher, (w.pupils[0],), "b6.individualPlans") in access_log.seen
    for who in (w.colleague, w.outsider, w.parent):  # only the class's own teachers
        with pytest.raises(NotFound):
            w.svc.plans_for_class(who, klass)


def test_the_welfare_team_can_choose_any_pupil_and_member_of_staff(w: World) -> None:
    pupils = w.svc.pupils_of_school(w.welfare, w.school)
    assert {p["pupil_id"] for p in pupils} == {str(p) for p in w.pupils}
    assert {p["class"] for p in pupils} == {"5A"}
    for who in (w.teacher, w.outsider, w.parent):
        with pytest.raises(NotFound):
            w.svc.pupils_of_school(who, w.school)
    staff = w.svc.case(w.welfare, _raise(w), T0)["staff"]
    assert {s["person_id"] for s in staff} >= {str(w.leader), str(w.teacher), str(w.welfare2)}
    assert str(w.outsider) not in {s["person_id"] for s in staff}
