"""B1 timetable (Rasikh 2031) against the database, on real WS3 schools, classes, staff and
setting storage: subjects, allocations, the bell schedule, clash rules, who sees what, weekly
minutes against the ministry's rules (MOE-4) and the staff CSV import."""

import uuid
from dataclasses import dataclass
from datetime import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.policy.registry import Value
from app.modules.schools.models import Pupil
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from app.modules.timetable import minutes
from app.modules.timetable.models import Slot, StaffImport
from app.modules.timetable.service import Clash, NotFound, PeriodIn, Refused, TimetableService
from tests.test_learning_loop_api import _idem, _staff_login

YEAR = "2026-2027"
API = "/api/v1/timetable"


@dataclass
class W:
    svc: TimetableService
    schools: Schools
    nation: uuid.UUID
    school: uuid.UUID
    other_school: uuid.UUID
    admin: User
    leader: User
    teacher: User
    teacher2: User
    outsider: User
    parent: User
    spare: User
    class_a: uuid.UUID
    class_b: uuid.UUID
    pupils: list[uuid.UUID]

    def actor(self, u: User):  # type: ignore[no-untyped-def]
        return self.schools.actor(u)


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"b1-{uuid.uuid4().hex[:10]}@school.example.com", role=role, status="active")
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def w(session: Session, mail: FakeEmailSender) -> W:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    admin, leader, teacher, teacher2, outsider, parent, spare = (
        _user(session) for _ in range(7))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Testland")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="british", voucher=False,
                                    controller_name="School A LLC")
    b = schools.create_organisation(sa, name="School B", nation_id=nation.id, region_id=None,
                                    curriculum_type="british", voucher=False,
                                    controller_name="School B LLC")
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    schools.grant_staff(sa, b.id, outsider.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, leader.email, Role.SCHOOL_LEADER)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, teacher2.email, Role.TEACHER)
    ka = schools.create_class(aa, a.id, "2A", 2, YEAR)
    kb = schools.create_class(aa, a.id, "2B", 2, YEAR)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, ka.id, 3)]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    return W(TimetableService(session, schools), schools, nation.id, a.id, b.id, admin, leader,
             teacher, teacher2, outsider, parent, spare, ka.id, kb.id, pupils)


def _set(w: W, key: str, level: Level, scope: uuid.UUID, value: Value) -> None:
    w.schools.store.write(key, level, scope, value, locked=False, actor_id=w.admin.id)


def _bells(w: W) -> list[uuid.UUID]:
    """Sunday: period 1 08:00-08:45, break, period 2 09:00-09:45, period 3 09:45-10:45."""
    rows = w.svc.set_periods(w.actor(w.leader), w.school, YEAR, [
        PeriodIn(7, 1, "P1", time(8, 0), time(8, 45)),
        PeriodIn(7, 2, "Break", time(8, 45), time(9, 0), "break"),
        PeriodIn(7, 3, "P2", time(9, 0), time(9, 45)),
        PeriodIn(7, 4, "P3", time(9, 45), time(10, 45)),
    ])
    return [r.id for r in rows]


def _alloc(w: W, klass: uuid.UUID, teacher: User, subject: str = "arabic", n: int = 5
           ) -> uuid.UUID:
    subj = next(s for s in w.svc.add_standard_subjects(w.actor(w.admin), w.school)
                if s.code == subject)
    return w.svc.allocate(w.actor(w.admin), klass, subject_id=subj.id,
                          teacher_email=teacher.email, periods_per_week=n).id


def test_subjects_are_idempotent_linked_to_standards_and_school_owned(w: W) -> None:
    first = w.svc.add_standard_subjects(w.actor(w.admin), w.school)
    again = w.svc.add_standard_subjects(w.actor(w.leader), w.school)
    assert [s.id for s in first] == [s.id for s in again]
    arabic = next(s for s in first if s.code == "arabic")
    assert arabic.standards_subject == "arabic" and arabic.name_ar
    assert {s.code for s in first} >= {"arabic", "qatar_history", "islamic"}
    with pytest.raises(NotFound):
        w.svc.subjects(w.actor(w.outsider), w.school)
    with pytest.raises(NotFound):  # a teacher reads subjects but does not edit them
        w.svc.add_subject(w.actor(w.teacher), w.school, code="music", name="Music")
    with pytest.raises(Refused):
        w.svc.add_subject(w.actor(w.admin), w.school, code="Bad Code!", name="x")


def test_allocating_assigns_the_teacher_to_the_class_and_only_admins_may(w: W) -> None:
    assert not w.actor(w.teacher2).teaches(w.class_b)
    _alloc(w, w.class_b, w.teacher2)
    assert w.actor(w.teacher2).teaches(w.class_b)  # WS3 class membership granted
    maths = next(s for s in w.svc.subjects(w.actor(w.admin), w.school) if s.code == "maths")
    with pytest.raises(NotFound):  # a leader builds the timetable but does not allocate
        w.svc.allocate(w.actor(w.leader), w.class_b, subject_id=maths.id,
                       teacher_email=w.teacher.email, periods_per_week=4)
    with pytest.raises(Refused):  # not a teacher of the school
        _alloc(w, w.class_a, w.spare)
    rows = w.svc.allocations(w.actor(w.teacher2), w.class_b)
    assert rows[0]["subject"]["code"] == "arabic" and rows[0]["scheduled"] == 0
    # Repeating changes only the periods a week.
    _alloc(w, w.class_b, w.teacher2, n=7)
    rows = w.svc.allocations(w.actor(w.admin), w.class_b)
    assert len(rows) == 1 and rows[0]["periods_per_week"] == 7


def test_bell_schedule_rules(w: W) -> None:
    leader = w.actor(w.leader)
    with pytest.raises(Refused) as e:  # Friday is not a school day (Sunday to Thursday)
        w.svc.set_periods(leader, w.school, YEAR, [PeriodIn(5, 1, "P1", time(8), time(9))])
    assert e.value.code == "not_a_school_day"
    with pytest.raises(Refused) as e:
        w.svc.set_periods(leader, w.school, YEAR, [
            PeriodIn(7, 1, "P1", time(8), time(9)), PeriodIn(7, 2, "P2", time(8, 30), time(9))])
    assert e.value.code == "overlap"
    _set(w, "timetable.school_days", Level.SCHOOL, w.school, "mon_fri")
    assert w.svc.set_periods(leader, w.school, YEAR, [PeriodIn(5, 1, "P1", time(8), time(9))])
    with pytest.raises(NotFound):
        w.svc.set_periods(w.actor(w.teacher), w.school, YEAR, [])


def test_clashes_weeks_and_removing_a_period_in_use(w: W) -> None:
    p1, brk, p2, _ = _bells(w)
    leader = w.actor(w.leader)
    a_ar = _alloc(w, w.class_a, w.teacher)
    a_ma = _alloc(w, w.class_a, w.teacher2, "maths")
    b_ar = _alloc(w, w.class_b, w.teacher)
    b_ma = _alloc(w, w.class_b, w.teacher2, "maths")
    s = w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=p1, room="R1")
    assert w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=p1).id == s.id
    with pytest.raises(Clash) as c:
        w.svc.add_slot(leader, w.school, allocation_id=a_ma, period_id=p1)
    assert c.value.what == "class"
    with pytest.raises(Clash) as c:
        w.svc.add_slot(leader, w.school, allocation_id=b_ar, period_id=p1)
    assert c.value.what == "teacher"
    with pytest.raises(Clash) as c:
        w.svc.add_slot(leader, w.school, allocation_id=b_ma, period_id=p1, room="r1")
    assert c.value.what == "room"
    w.svc.add_slot(leader, w.school, allocation_id=b_ma, period_id=p1, room="R2")
    with pytest.raises(Refused) as e:
        w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=brk)
    assert e.value.code == "not_a_lesson_period"
    with pytest.raises(Refused) as e:  # one-week cycle by default
        w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=p2, week="A")
    assert e.value.code == "bad_week"
    _set(w, "timetable.week_cycle", Level.SCHOOL, w.school, "two_week")
    w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=p2, week="A")
    w.svc.add_slot(leader, w.school, allocation_id=a_ma, period_id=p2, week="B")
    with pytest.raises(Clash):  # "all" clashes with A and B
        w.svc.add_slot(leader, w.school, allocation_id=b_ar, period_id=p2)
    with pytest.raises(Refused) as e:  # P1 still has lessons
        w.svc.set_periods(leader, w.school, YEAR, [PeriodIn(7, 3, "P2", time(9), time(9, 45))])
    assert e.value.code == "period_in_use"
    with pytest.raises(NotFound):  # another school's leader
        w.svc.add_slot(w.actor(w.outsider), w.school, allocation_id=a_ar, period_id=p1)
    # Ending an allocation removes its lessons.
    w.svc.end_allocation(w.actor(w.admin), a_ar)
    assert not list(w.svc.db.scalars(select(Slot).where(Slot.allocation_id == a_ar)))


def test_who_sees_which_week(w: W) -> None:
    p1, _, p2, _ = _bells(w)
    leader = w.actor(w.leader)
    w.svc.add_slot(leader, w.school, allocation_id=_alloc(w, w.class_a, w.teacher),
                   period_id=p1)
    w.svc.add_slot(leader, w.school, allocation_id=_alloc(w, w.class_b, w.teacher2, "maths"),
                   period_id=p2)
    mine = w.svc.my_week(w.teacher.id, w.actor(w.teacher), YEAR)
    assert [x["class_name"] for x in mine["lessons"]] == ["2A"]
    assert w.svc.class_timetable(w.teacher.id, w.actor(w.teacher), w.class_a)["lessons"]
    with pytest.raises(NotFound):  # teacher of 2A only
        w.svc.class_timetable(w.teacher.id, w.actor(w.teacher), w.class_b)
    pupil = w.schools.db.get(Pupil, w.pupils[0])
    assert pupil is not None
    pupil_user = w.schools.db.get(User, pupil.user_id)
    assert pupil_user is not None
    week = w.svc.my_week(pupil_user.id, w.actor(pupil_user), YEAR)
    assert len(week["lessons"]) == 1 and "teacher" not in week["lessons"][0]  # off by default
    _set(w, "timetable.families_see_teacher", Level.SCHOOL, w.school, True)
    child = w.svc.child_week(w.parent.id, w.pupils[0], YEAR)
    assert child["lessons"][0]["teacher"] == w.teacher.email
    with pytest.raises(NotFound):
        w.svc.child_week(w.parent.id, w.pupils[1], YEAR)
    with pytest.raises(NotFound):
        w.svc.class_timetable(w.parent.id, w.actor(w.parent), w.class_b)
    whole = w.svc.school_timetable(w.actor(w.teacher), w.school, YEAR)
    assert len(whole["lessons"]) == 2 and whole["can_edit"] is False


def test_weekly_minutes_against_the_ministry_rules(w: W) -> None:
    assert minutes.check("moehe_2027", 2, "2027-2028", {"arabic": 300})[0]["status"] == "met"
    assert minutes.check("moehe_2027", 5, "2027-2028", {"arabic": 240})[0]["status"] == "short"
    assert minutes.check("moehe_2027", 0, "2027-2028", {})[0]["required"] == 120
    assert minutes.check("moehe_2027", 7, "2027-2028", {})[0]["status"] == "upcoming"
    assert minutes.check("moehe_2027", 10, "2027-2028", {"arabic": 0}) == []
    assert minutes.weekly_minutes([("arabic", 45, "all"), ("arabic", 60, "A"),
                                   (None, 45, "all")]) == {"arabic": 75}

    p1, _, p2, p3 = _bells(w)
    leader = w.actor(w.leader)
    ar = _alloc(w, w.class_a, w.teacher)
    for p in (p1, p2, p3):
        w.svc.add_slot(leader, w.school, allocation_id=ar, period_id=p)
    report = w.svc.minutes_report(leader, w.school, YEAR)
    row = next(r for r in report["classes"] if r["class_name"] == "2A")
    arabic = next(c for c in row["checks"] if c["subject"] == "arabic")
    assert row["minutes"] == {"arabic": 150}
    assert arabic["required"] == 300 and arabic["status"] == "upcoming" and not arabic["would_meet"]
    history = next(c for c in row["checks"] if c["subject"] == "qatar_history")
    assert history["required"] == 45 and history["planned"] == 0
    overview = w.svc.class_overview(w.actor(w.teacher), w.class_a)
    assert overview["subjects"][0]["scheduled"] == 3
    assert overview["minutes"]["minutes"] == {"arabic": 150}
    _set(w, "timetable.minutes_rules", Level.NATION, w.nation, "none")
    assert w.svc.minutes_report(leader, w.school, YEAR)["classes"][0]["checks"] == []
    with pytest.raises(NotFound):
        w.svc.minutes_report(w.actor(w.teacher), w.school, YEAR)


def test_staff_csv_import_previews_applies_and_keeps_no_emails(w: W, session: Session) -> None:
    newcomer = _user(session)
    w.svc.add_standard_subjects(w.actor(w.admin), w.school)
    csv_text = ("Email,Role,Class,Subject,Periods_per_week\n"
                f"{newcomer.email},teacher,2B,maths,6\n"
                f"{w.leader.email},school_leader,,,\n"
                "not-an-email,teacher,,,\n"
                "nobody@example.com,teacher,,,\n"
                f"{newcomer.email},welfare_team,2B,maths,\n"
                f"{newcomer.email},teacher,9Z,maths,2\n"
                f"{newcomer.email},teacher,2B,maths,6\n")
    preview = w.svc.import_staff(w.actor(w.admin), w.school, csv_text, apply=False)
    assert preview.rows_total == 7 and preview.rows_ok == 2
    assert {(p["row"], p["code"]) for p in preview.problems} == {
        (4, "bad_email"), (5, "no_account"), (6, "allocation_needs_teacher"),
        (7, "class_unknown"), (8, "duplicate_row")}
    assert not w.actor(newcomer).is_staff_of(w.school)  # a preview changes nothing
    done = w.svc.import_staff(w.actor(w.admin), w.school, csv_text, apply=True)
    assert done.applied and done.rows_ok == 2
    assert w.actor(newcomer).teaches(w.class_b)
    assert w.svc.allocations(w.actor(w.admin), w.class_b)[0]["periods_per_week"] == 6
    stored = str(session.scalars(select(StaffImport.problems)).all())
    assert "@" not in stored  # invariant 8: no emails kept
    with pytest.raises(NotFound):
        w.svc.import_staff(w.actor(w.leader), w.school, csv_text, apply=False)
    bad = w.svc.import_staff(w.actor(w.admin), w.school, "name,phone\nx,y\n", apply=False)
    assert bad.problems == [{"row": 1, "code": "missing_header"}]


def test_timetable_over_http(w: W, client: TestClient, session: Session) -> None:
    h = _staff_login(client, session, w.leader.id)
    r = client.put(f"{API}/schools/{w.school}/periods?year={YEAR}", headers=h, json={"periods": [
        {"weekday": 7, "seq": 1, "label": "P1", "starts_at": "08:00", "ends_at": "08:45"}]})
    assert r.status_code == 200, r.text
    period = r.json()[0]["id"]
    alloc = _alloc(w, w.class_a, w.teacher)
    body = {"allocation_id": str(alloc), "period_id": period, "room": "Lab 1"}
    r = client.post(f"{API}/schools/{w.school}/lessons", headers=_idem(h), json=body)
    assert r.status_code == 201, r.text
    other = _alloc(w, w.class_a, w.teacher2, "maths")
    r = client.post(f"{API}/schools/{w.school}/lessons", headers=_idem(h),
                    json={"allocation_id": str(other), "period_id": period})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "clash_class"
    r = client.get(f"{API}/schools/{w.school}?year={YEAR}", headers=h)
    assert r.status_code == 200 and r.json()["lessons"][0]["room"] == "Lab 1"
    assert client.get(f"{API}/schools/{w.school}/minutes?year={YEAR}",
                      headers=h).status_code == 200
    t = _staff_login(client, session, w.teacher.id)
    r = client.get(f"{API}/classes/{w.class_a}/overview", headers=t)
    assert r.status_code == 200 and r.json()["class"]["name"] == "2A"
    assert client.get(f"{API}/classes/{w.class_b}/overview", headers=t).status_code == 404
    assert client.get(f"{API}/me?year={YEAR}", headers=t).json()["role"] == "teacher"
    o = _staff_login(client, session, w.outsider.id)
    assert client.get(f"{API}/schools/{w.school}?year={YEAR}", headers=o).status_code == 404


def test_solver_builds_a_clash_free_week_deterministically(w: W) -> None:
    from app.modules.timetable import solver

    leader = w.actor(w.leader)
    days = (7, 1, 2, 3, 4)
    w.svc.set_periods(leader, w.school, YEAR, [
        PeriodIn(d, s, f"P{s}", time(7 + s), time(7 + s, 45)) for d in days for s in (1, 2, 3)])
    a_ar = _alloc(w, w.class_a, w.teacher, "arabic", 6)
    a_ma = _alloc(w, w.class_a, w.teacher2, "maths", 5)
    b_ar = _alloc(w, w.class_b, w.teacher, "arabic", 6)
    b_ma = _alloc(w, w.class_b, w.teacher2, "maths", 5)
    preview = w.svc.solve(leader, w.school, YEAR, apply=False)
    assert preview["unplaced"] == [] and len(preview["placed"]) == 22
    assert not w.svc.db.scalars(select(Slot)).all()  # a preview changes nothing
    again = w.svc.solve(leader, w.school, YEAR, apply=False)
    assert again["placed"] == preview["placed"]  # deterministic
    w.svc.solve(leader, w.school, YEAR, apply=True)
    slots = list(w.svc.db.scalars(select(Slot)))
    assert len(slots) == 22
    assert len({(s.period_id, s.class_id) for s in slots}) == 22
    assert len({(s.period_id, s.teacher_id) for s in slots}) == 22
    # Spread: Arabic for 2A falls on every school day.
    periods = {p.id: p.weekday for p in w.svc.periods(leader, w.school, YEAR)}
    assert {periods[s.period_id] for s in slots if s.allocation_id == a_ar} == set(days)
    assert w.svc.solve(leader, w.school, YEAR, apply=True)["placed"] == []  # idempotent
    counts = {r["id"]: r["scheduled"] for r in w.svc.allocations(leader, w.class_b)}
    assert counts == {str(b_ar): 6, str(b_ma): 5}
    assert a_ma
    # Too much demand is reported, never forced.
    over = solver.solve([solver.P(uuid.uuid4(), 7, 1)],
                        [solver.Need(uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), 2)], [], days)
    assert len(over.placed) == 1 and list(over.unplaced.values()) == [1]
    with pytest.raises(NotFound):
        w.svc.solve(w.actor(w.teacher), w.school, YEAR, apply=False)


def test_solver_repairs_by_moving_its_own_lesson() -> None:
    from app.modules.timetable import solver

    p1, p2 = solver.P(uuid.UUID(int=1), 7, 1), solver.P(uuid.UUID(int=2), 7, 2)
    t, c1, c2 = uuid.UUID(int=10), uuid.UUID(int=11), uuid.UUID(int=12)
    # Class 2 is busy in p2, so its lesson with teacher t must go in p1; class 1 can take either.
    res = solver.solve([p1, p2], [solver.Need(uuid.UUID(int=20), c1, t, 1),
                                  solver.Need(uuid.UUID(int=21), c2, t, 1)],
                       [(p2.id, c2)], (7,))
    assert res.unplaced == {} and sorted(res.placed) == sorted(
        [(uuid.UUID(int=20), p2.id), (uuid.UUID(int=21), p1.id)])


def test_moving_a_lesson_keeps_it_and_checks_clashes(w: W) -> None:
    """Item 29: drag a lesson to another period. Same lesson id and room; a repeat changes
    nothing; the class, teacher and room rules still hold; breaks and other schools refuse."""
    p1, brk, p2, p3 = _bells(w)
    leader = w.actor(w.leader)
    a_ar = _alloc(w, w.class_a, w.teacher)
    b_ar = _alloc(w, w.class_b, w.teacher)
    a_ma = _alloc(w, w.class_a, w.teacher2, "maths")
    s = w.svc.add_slot(leader, w.school, allocation_id=a_ar, period_id=p1, room="R1")
    moved = w.svc.move_slot(leader, s.id, period_id=p2)
    assert (moved.id, moved.period_id, moved.room) == (s.id, p2, "R1")
    assert w.svc.move_slot(leader, s.id, period_id=p2).period_id == p2  # idempotent
    w.svc.add_slot(leader, w.school, allocation_id=b_ar, period_id=p3)
    with pytest.raises(Clash) as c:  # the teacher is busy with 2B then
        w.svc.move_slot(leader, s.id, period_id=p3)
    assert c.value.what == "teacher"
    m = w.svc.add_slot(leader, w.school, allocation_id=a_ma, period_id=p1)
    with pytest.raises(Clash) as c:  # 2A already has maths in P2's place
        w.svc.move_slot(leader, m.id, period_id=p2)
    assert c.value.what == "class"
    with pytest.raises(Refused) as e:
        w.svc.move_slot(leader, s.id, period_id=brk)
    assert e.value.code == "not_a_lesson_period"
    with pytest.raises(NotFound):
        w.svc.move_slot(w.actor(w.outsider), s.id, period_id=p1)
    with pytest.raises(NotFound):  # teachers read the week but do not edit it
        w.svc.move_slot(w.actor(w.teacher), s.id, period_id=p1)
    assert w.svc.db.get(Slot, s.id).period_id == p2  # failed moves left it where it was
