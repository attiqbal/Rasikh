# ruff: noqa: F811  (the `w` fixture is imported from the timetable tests)
"""B1 attendance (Rasikh 2031): off by default; when a school switches it on, the register and
the Law 25 absence-notice workflow (LIC-6): guardian notice in the app, ministry notice logged as
due, nothing sent twice, excused days cancel a ministry notice still due."""

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.attendance.models import Mark, Notice
from app.modules.attendance.service import AttendanceService, MarkIn, NotFound, Refused
from app.modules.contracts.privacy import classification_of, entry_for
from app.modules.contracts.testing import fake_access_log, fake_notifier
from app.modules.tenancy.scopes import Level
from tests.test_learning_loop_api import _staff_login
from tests.test_timetable import W, _set, w  # noqa: F401

NOW = datetime(2026, 10, 15, 9, 0, tzinfo=UTC)  # a Thursday



DAYS = [date(2026, 10, d) for d in (4, 5, 6, 7, 8, 11, 12, 13, 14, 15)]  # Sun-Thu school days


def _svc(w: W) -> AttendanceService:
    return AttendanceService(w.svc.db, w.schools)


def _absent(svc: AttendanceService, w: W, days: list[date], status: str = "absent") -> None:
    for d in days:
        svc.take_register(w.actor(w.teacher), w.class_a, d, [
            MarkIn(w.pupils[0], status), MarkIn(w.pupils[1], "present")], NOW)


def test_on_by_default_a_school_can_switch_off_and_tables_classified(w: W) -> None:  # noqa: F811
    svc = _svc(w)
    w.schools.assign_teacher(w.actor(w.admin), w.class_a, w.teacher.email)
    svc.register(w.actor(w.teacher), w.class_a, DAYS[0])  # D3: on from day one
    _set(w, "attendance.enabled", Level.SCHOOL, w.school, False)
    with pytest.raises(Refused) as e:
        svc.register(w.actor(w.teacher), w.class_a, DAYS[0])
    assert e.value.code == "attendance_off"
    for t in ("attendance_marks", "attendance_notices"):
        c = classification_of(t)
        assert c is not None and c.level == "C3"
        assert entry_for(t) is not None


def test_register_runs_and_notices(w: W) -> None:  # noqa: F811
    svc = _svc(w)
    w.schools.assign_teacher(w.actor(w.admin), w.class_a, w.teacher.email)
    _set(w, "attendance.enabled", Level.SCHOOL, w.school, True)
    with pytest.raises(Refused):
        svc.take_register(w.actor(w.teacher), w.class_a, NOW.date() + timedelta(days=1),
                          [MarkIn(w.pupils[0], "present")], NOW)
    with pytest.raises(NotFound):  # another class's teacher, or a pupil not on the roll
        svc.register(w.actor(w.teacher2), w.class_a, DAYS[0])
    with fake_notifier() as sent:
        _absent(svc, w, DAYS[:1])
        guardian = svc.db.scalars(select(Notice).where(Notice.kind == "guardian")).all()
        assert [(n.status, n.channel, n.days) for n in guardian] == [("sent", "app", 1)]
        assert [s.recipient for s in sent] == [w.parent.id]
        assert sent[0].template_key == "b1.absence_guardian"
        _absent(svc, w, DAYS[:1])  # the same register again sends nothing new
        assert len(sent) == 1
        _absent(svc, w, DAYS[1:5])  # 5 days: not yet a ministry notice (1 + 5 needed)
        assert not svc.db.scalars(select(Notice).where(Notice.kind == "ministry")).all()
        _absent(svc, w, DAYS[5:6])
        ministry = svc.db.scalars(select(Notice).where(Notice.kind == "ministry")).all()
        assert [(n.status, n.days) for n in ministry] == [("due", 6)]
        assert len(sent) == 1  # still one guardian notice for this run
        leader = w.actor(w.leader)
        listed = svc.notices(leader, w.school)
        assert [n["kind"] for n in listed] == ["ministry"]
        assert listed[0]["display_name"]
        # The family brings a note: the last day is excused, the ministry notice is cancelled.
        _absent(svc, w, DAYS[5:6], "excused")
        assert ministry[0].status == "cancelled"
        with pytest.raises(Refused):
            svc.record_sent(leader, ministry[0].id, channel="ministry_system", reference="X",
                            now=NOW)
        # A new run after a present day starts a new guardian notice.
        svc.take_register(w.actor(w.teacher), w.class_a, DAYS[6],
                          [MarkIn(w.pupils[0], "present")], NOW)
        _absent(svc, w, DAYS[7:8])
        assert len(sent) == 2
    with pytest.raises(NotFound):
        svc.notices(w.actor(w.teacher), w.school)
    with fake_access_log() as seen:  # staff views of pupils' data are logged for the privacy view
        svc.register(w.actor(w.teacher), w.class_a, DAYS[0])
        svc.notices(w.actor(w.leader), w.school, open_only=False)
    assert [(s.what, s.viewer_id) for s in seen] == [
        ("b1.register", w.teacher.id), ("b1.absence_notices", w.leader.id)]
    assert set(seen[0].pupil_ids) == set(w.pupils)
    days = svc.child_days(w.parent.id, w.pupils[0])["days"]
    assert days[0] == {"day": DAYS[7].isoformat(), "status": "absent"}
    with pytest.raises(NotFound):
        svc.child_days(w.parent.id, w.pupils[1])
    with pytest.raises(Refused):  # a reason goes with an absence, not with present
        svc.take_register(w.actor(w.teacher), w.class_a, DAYS[9],
                          [MarkIn(w.pupils[2], "present", "illness")], NOW)


def test_ministry_notice_recorded_by_a_leader(w: W) -> None:  # noqa: F811
    svc = _svc(w)
    w.schools.assign_teacher(w.actor(w.admin), w.class_a, w.teacher.email)
    _set(w, "attendance.enabled", Level.SCHOOL, w.school, True)
    _set(w, "attendance.ministry_notice_after_days", Level.SCHOOL, w.school, 1)
    with fake_notifier():
        _absent(svc, w, DAYS[:2])
    due = svc.db.scalar(select(Notice).where(Notice.kind == "ministry"))
    assert due is not None and due.status == "due"
    with pytest.raises(NotFound):
        svc.record_sent(w.actor(w.outsider), due.id, channel="letter", reference=None, now=NOW)
    svc.record_sent(w.actor(w.leader), due.id, channel="ministry_system", reference="MOE-1",
                    now=NOW)
    assert (due.status, due.reference, due.sent_by) == ("sent", "MOE-1", w.leader.id)


def test_register_over_http(w: W, client: TestClient, session: Session) -> None:  # noqa: F811
    w.schools.assign_teacher(w.actor(w.admin), w.class_a, w.teacher.email)
    h = _staff_login(client, session, w.teacher.id)
    url = f"/api/v1/attendance/classes/{w.class_a}/days/2026-10-04"
    assert client.get(url, headers=h).status_code == 200  # on by default (D3)
    _set(w, "attendance.enabled", Level.SCHOOL, w.school, False)
    r = client.get(url, headers=h)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "attendance_off"
    _set(w, "attendance.enabled", Level.SCHOOL, w.school, True)
    r = client.put(url, headers=h, json={"marks": [
        {"pupil_id": str(w.pupils[1]), "status": "late", "reason": "appointment"}]})
    assert r.status_code == 200, r.text
    assert session.scalar(select(Mark.status).where(Mark.pupil_id == w.pupils[1])) == "late"
    assert client.get(f"/api/v1/attendance/schools/{w.school}/enabled",
                      headers=h).json() == {"enabled": True}
