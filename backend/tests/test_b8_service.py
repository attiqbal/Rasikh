"""B8 continuity and meetings against the database, with real WS3 schools, classes, generated
pupils and parent links, and B0's contract fakes (notifier, safeguarding queue, file store, tag
store, access log). Providers are a fake adapter; B1's timetable and B2's lessons are fakes bound
to continuity's ports.

Done when: a school admin connects a provider only with processor terms and a set secret; a
teacher schedules live lessons for their own class only, and providers get no pupil names; pupils
and parents join only their own lessons, inside the window, and each join is recorded; attendance
is a proposal a teacher confirms, and unmatched provider names are not kept; one switch turns the
timetable into a capped remote timetable, tells families at once and creates links; the daily
check lists who to phone and, after the set days, sends one concern to the welfare team; packs
carry standard tags and pupils' offline work syncs without silent overwrites; nobody sees another
school's or class's data.
"""

import uuid
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.continuity import ports as cports
from app.modules.continuity import service as cs
from app.modules.continuity.models import Closure, RemoteSession
from app.modules.contracts import testing
from app.modules.contracts.meetings import (
    Capability,
    JoinInfo,
    JoinRole,
    MeetingArtifact,
    MeetingSession,
    SessionSpec,
)
from app.modules.contracts.notify import Urgency
from app.modules.contracts.standards_tags import StandardTag
from app.modules.identity.service import IdentityService
from app.modules.learning_loop.api import get_clock
from app.modules.meetings import service as ms
from app.modules.meetings.credentials import Credential, MissingCredential
from app.modules.meetings.models import AttendanceLine, JoinClick, Meeting
from app.modules.meetings.ports import SchoolsB8Directory
from app.modules.meetings.provider import HostLookup, ParticipantRecord
from app.modules.policy.registry import Value
from app.modules.schools import models as sch
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import _user
from tests.test_learning_loop_api import _staff_login

# Sunday 20 Dec 2026, 08:00 in Doha. The closure runs Sun 20 to Tue 22 Dec.
NOW = datetime(2026, 12, 20, 5, 0, tzinfo=UTC)
SUN, MON, TUE = date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 22)
FW = uuid.UUID(int=42)
TAG = StandardTag(FW, "AR.G03.01")


def at(day: date, hour: int, minute: int = 0) -> datetime:
    """School-local time on `day` (Doha is UTC+3)."""
    return datetime(day.year, day.month, day.day, hour - 3, minute, tzinfo=UTC)


# ---- fakes --------------------------------------------------------------------------------

class FakeCreds:
    def resolve(self, ref: str) -> Credential:
        if ref == "MISSING_REF":
            raise MissingCredential(ref)
        return Credential(ref, {"client_id": "x"})


@dataclass
class FakeProvider:
    key: str
    host: HostLookup
    capabilities: frozenset[Capability] = frozenset(Capability)
    specs: list[SessionSpec] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)
    people: list[ParticipantRecord] = field(default_factory=list)

    def create_session(self, spec: SessionSpec) -> MeetingSession:
        self.specs.append(spec)
        host = self.host(spec.host_user_id)
        n = len(self.specs)
        return MeetingSession(self.key, f"{host}|{n}", f"https://zoom.us/j/{n}",
                              spec.starts_at, spec.ends_at)

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession:
        self.specs.append(spec)
        return MeetingSession(self.key, external_id, "https://zoom.us/j/u", spec.starts_at,
                              spec.ends_at)

    def cancel_session(self, external_id: str) -> None:
        self.cancelled.append(external_id)

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo:
        return JoinInfo("https://zoom.us/s/host" if role is JoinRole.HOST else "x")

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]:
        return [MeetingArtifact("recording", "r1")]

    def get_attendance(self, external_id: str) -> Sequence[ParticipantRecord]:
        return self.people


@dataclass
class Providers:
    made: dict[str, FakeProvider] = field(default_factory=dict)
    people: list[ParticipantRecord] = field(default_factory=list)

    def __call__(self, key: str, cred: Credential, hosts: HostLookup) -> FakeProvider:
        p = self.made.setdefault(key, FakeProvider(key, hosts))
        p.host, p.people = hosts, self.people
        return p


@dataclass
class Timetable:
    slots: dict[tuple[uuid.UUID, date], list[cports.LessonSlot]] = field(default_factory=dict)

    def slots_for(self, db: Session, class_id: uuid.UUID, day: date
                  ) -> Sequence[cports.LessonSlot]:
        return self.slots.get((class_id, day), [])


@dataclass
class Lessons:
    def lessons_for(self, db: Session, class_id: uuid.UUID, start: date, end: date
                    ) -> Sequence[cports.LessonContent]:
        return [cports.LessonContent(
            lesson_ref="L1", class_id=class_id, day=start, subject="arabic",
            title="Reading together", language="ar", tags=(TAG,),
            sections=(cports.LessonSection("مراجعة", "Review", "اقرأ القصة"),))]


# ---- world --------------------------------------------------------------------------------

@dataclass
class World:
    db: Session
    schools: Schools
    meetings: ms.MeetingsService
    svc: cs.ContinuityService
    providers: Providers
    timetable: Timetable
    sent: list[testing.SentNotification]
    flags: list[testing.RaisedFlag]
    files: testing.FakeFileStore
    tags: testing.FakeTagStore
    seen: list[testing.LoggedAccess]
    school: uuid.UUID
    other_school: uuid.UUID
    admin: uuid.UUID
    teacher: uuid.UUID
    other_teacher: uuid.UUID
    welfare: uuid.UUID
    parent: uuid.UUID
    g3: uuid.UUID
    g9: uuid.UUID
    pupils: list[uuid.UUID]
    nine: list[uuid.UUID]
    nation: uuid.UUID


def setting(w: World, key: str, value: Value, level: Level = Level.SCHOOL) -> None:
    scope = w.school if level is Level.SCHOOL else w.nation
    w.schools.store.write(key, level, scope, value, locked=False, actor_id=w.admin)


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> Iterator[World]:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    admin, teacher, other_teacher, welfare, parent, other_admin = (_user(session)
                                                                   for _ in range(6))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Testland")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School A LLC")
    b = schools.create_organisation(sa, name="School B", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School B LLC")
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    schools.grant_staff(sa, b.id, other_admin.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, other_teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, welfare.email, Role.WELFARE_TEAM)
    g3 = schools.create_class(aa, a.id, "3B", 3, "2026-2027")
    g9 = schools.create_class(aa, a.id, "9A", 9, "2026-2027")
    schools.assign_teacher(aa, g3.id, teacher.email)
    schools.assign_teacher(aa, g9.id, other_teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, g3.id, 4)]
    nine = [p.pupil_id for p in schools.add_generated_pupils(aa, g9.id, 1)]
    for pid, name in zip(pupils, ("Fatima A.", "Omar B.", "Yousef S.", "Mariam K."),
                         strict=True):
        session.get(sch.Pupil, pid).display_name = name  # type: ignore[union-attr]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    session.flush()

    directory = SchoolsB8Directory(schools)
    providers = Providers()
    meetings = ms.MeetingsService(session, directory, schools.store, FakeCreds(), providers)
    svc = cs.ContinuityService(session, directory, schools.store, meetings)
    tt = Timetable()
    with testing.fake_notifier() as sent, testing.fake_safeguarding() as flags, \
            testing.fake_file_store() as files, testing.fake_tag_store() as tags, \
            testing.fake_access_log() as seen, cports.TIMETABLE.override(tt), \
            cports.LESSONS.override(Lessons()):
        yield World(session, schools, meetings, svc, providers, tt, sent, flags, files, tags,
                    seen, a.id, b.id, admin.id, teacher.id, other_teacher.id, welfare.id,
                    parent.id, g3.id, g9.id, pupils, nine, nation.id)


def connect_zoom(w: World) -> None:
    w.meetings.connect(w.admin, w.school, "zoom", credential_ref="ZOOM_SCHOOL_A",
                       processor_terms="Zoom DPA v2026-03", data_region="EU (Frankfurt)",
                       now=NOW)


def schedule(w: World, key: str = "k1", **kw: object) -> Meeting:
    args: dict[str, object] = dict(provider="zoom", starts_at=at(SUN, 9),
                                   ends_at=at(SUN, 9, 40), client_key=key, now=NOW)
    args.update(kw)
    return w.meetings.schedule(w.teacher, w.g3, **args)  # type: ignore[arg-type]


# ---- meetings -----------------------------------------------------------------------------

def test_only_a_school_admin_connects_and_only_with_terms_and_a_secret(world: World) -> None:
    w = world
    with pytest.raises(ms.Forbidden):
        w.meetings.connect(w.teacher, w.school, "zoom", credential_ref="ZOOM_SCHOOL_A",
                           processor_terms="Zoom DPA v1", data_region="EU", now=NOW)
    with pytest.raises(ms.Refused):
        w.meetings.connect(w.admin, w.school, "zoom", credential_ref="MISSING_REF",
                           processor_terms="Zoom DPA v1", data_region="EU", now=NOW)
    with pytest.raises(ms.Refused):
        w.meetings.connect(w.admin, w.school, "zoom", credential_ref="ZOOM_SCHOOL_A",
                           processor_terms="", data_region="EU", now=NOW)
    connect_zoom(w)
    rows = {r["provider"]: r for r in w.meetings.connections(w.teacher, w.school)}
    assert rows["zoom"]["connected"] and rows["zoom"]["processor_terms"] == "Zoom DPA v2026-03"
    assert not rows["teams"]["connected"]
    setting(w, "meetings.providers_allowed", "teams,manual", Level.NATION)
    with pytest.raises(ms.Refused):
        w.meetings.connect(w.admin, w.school, "zoom", credential_ref="ZOOM_SCHOOL_A",
                           processor_terms="Zoom DPA v1", data_region="EU", now=NOW)


def test_a_teacher_schedules_for_their_own_class_and_providers_get_no_pupil_names(
        world: World) -> None:
    w = world
    connect_zoom(w)
    m = schedule(w)
    assert schedule(w).id == m.id  # idempotent
    spec = w.providers.made["zoom"].specs[0]
    assert spec.lobby and not spec.allow_recording and spec.title == "3B"
    with pytest.raises(ms.Refused):
        schedule(w, "k2", title="Extra help for Fatima")
    with pytest.raises(ms.Forbidden):
        w.meetings.schedule(w.other_teacher, w.g3, provider="zoom", starts_at=at(SUN, 9),
                            ends_at=at(SUN, 10), client_key="k3", now=NOW)
    with pytest.raises(ms.Refused):
        schedule(w, "k4", provider="teams")  # not connected
    manual = schedule(w, "k5", provider="manual", link="https://meet.google.com/abc-defg-hij")
    assert manual.join_url == "https://meet.google.com/abc-defg-hij"
    with pytest.raises(ms.Refused):
        schedule(w, "k6", provider="manual", link="https://evil.example.com/x")


def test_recording_needs_the_authority_and_the_school(world: World) -> None:
    w = world
    connect_zoom(w)
    setting(w, "meetings.cloud_recording_enabled", True)
    schedule(w, "r1")
    setting(w, "meetings.cloud_recording_permitted", True, Level.NATION)
    m = schedule(w, "r2")
    assert [s.allow_recording for s in w.providers.made["zoom"].specs] == [False, True]
    assert len(w.meetings.artifacts(w.teacher, m.id)) == 1
    with pytest.raises(ms.Forbidden):
        w.meetings.artifacts(w.other_teacher, m.id)


def test_pupils_and_parents_join_their_own_lessons_inside_the_window(world: World) -> None:
    w = world
    connect_zoom(w)
    m = schedule(w)
    with pytest.raises(ms.Refused):
        w.meetings.join(w.pupils[1], m.id, at(SUN, 8, 30))  # too early
    w.meetings.join(w.pupils[1], m.id, at(SUN, 8, 50))
    w.meetings.join(w.pupils[1], m.id, at(SUN, 9, 5))
    w.meetings.join(w.pupils[0], m.id, at(SUN, 9, 1), parent_id=w.parent)
    with pytest.raises(ms.Forbidden):
        w.meetings.join(w.nine[0], m.id, at(SUN, 9, 1))
    with pytest.raises(ms.Forbidden):
        w.meetings.join(w.pupils[1], m.id, at(SUN, 9, 1), parent_id=w.parent)
    clicks = {c.pupil_id: c.clicks for c in w.db.scalars(select(JoinClick))}
    assert clicks == {w.pupils[1]: 2, w.pupils[0]: 1}
    assert w.meetings.host_join(w.teacher, m.id).url == "https://zoom.us/s/host"


def test_attendance_is_a_proposal_until_the_teacher_confirms(world: World) -> None:
    w = world
    connect_zoom(w)
    m = schedule(w)
    w.meetings.join(w.pupils[2], m.id, at(SUN, 9))
    w.providers.people[:] = [
        ParticipantRecord("1", at(SUN, 9), at(SUN, 9, 35), 35 * 60, "Fatima Al-Thani"),
        ParticipantRecord("2", at(SUN, 9), at(SUN, 9, 40), 40 * 60, "Teacher",
                          w.meetings.directory.person_email(w.teacher)),
        ParticipantRecord("3", at(SUN, 9), at(SUN, 9, 30), 30 * 60, "Unknown iPad")]
    with pytest.raises(ms.Refused):
        w.meetings.reconcile(w.teacher, m.id, at(SUN, 10))  # switched off by default
    setting(w, "meetings.attendance_reconciliation", True)
    with pytest.raises(ms.Refused):
        w.meetings.reconcile(w.teacher, m.id, at(SUN, 9, 20))  # not finished yet
    lines = w.meetings.reconcile(w.teacher, m.id, at(SUN, 10))
    by = {ln.pupil_id: ln for ln in lines}
    assert by[w.pupils[0]].present and by[w.pupils[2]].present
    assert not by[w.pupils[1]].present
    assert [ln.unmatched_label for ln in lines if ln.pupil_id is None] == ["Unknown iPad"]
    assert all(ln.status == "proposed" for ln in lines)
    done = w.meetings.confirm(w.teacher, m.id, {w.pupils[1]: True}, at(SUN, 10, 5))
    assert all(ln.status == "confirmed" and ln.pupil_id for ln in done)
    assert {ln.pupil_id for ln in done if ln.present} == {w.pupils[0], w.pupils[1], w.pupils[2]}
    assert w.db.scalar(select(func.count()).select_from(AttendanceLine)
                       .where(AttendanceLine.unmatched_label.is_not(None))) == 0
    assert w.seen and w.seen[-1].what == "b8.attendance"
    with pytest.raises(ms.Refused):
        w.meetings.reconcile(w.teacher, m.id, at(SUN, 11))


# ---- closure mode -------------------------------------------------------------------------

def slots(w: World, day: date) -> None:
    w.timetable.slots[(w.g3, day)] = [
        cports.LessonSlot(f"s{day.day}-{h}", w.g3, "arabic", at(day, h), at(day, h, 45),
                          w.teacher, (TAG,)) for h in (8, 9, 10)]


def declare(w: World, **kw: object) -> Closure:
    args: dict[str, object] = dict(starts_on=SUN, ends_on=TUE, reason="weather",
                                   class_ids=[w.g3], client_key="c1", now=NOW)
    args.update(kw)
    return w.svc.declare(w.admin, w.school, **args)  # type: ignore[arg-type]


def test_one_switch_converts_the_timetable_tells_families_and_links_lessons(
        world: World) -> None:
    w = world
    for d in (SUN, MON, TUE):
        slots(w, d)
    connect_zoom(w)
    setting(w, "continuity.default_provider", "zoom")
    with pytest.raises(ms.Forbidden):
        w.svc.declare(w.teacher, w.school, starts_on=SUN, ends_on=TUE, reason="weather",
                      class_ids=[w.g3], client_key="x", now=NOW)
    c = declare(w)
    assert declare(w).id == c.id  # idempotent
    sessions = w.svc.sessions(w.g3, SUN, TUE)
    sunday = [s for s in sessions if s.day == SUN]
    # KG-3 cap 60 live minutes a day, 40 per lesson: one live lesson, then self-paced.
    assert [s.mode for s in sunday] == ["live", "self_paced", "self_paced"]
    assert sunday[0].ends_at - sunday[0].starts_at == timedelta(minutes=40)
    live = [s for s in sessions if s.mode == "live"]
    # A lesson already starting when the closure is declared is left for the teacher to link.
    assert all(s.meeting_id for s in live if s.starts_at > NOW)
    assert sunday[0].meeting_id is None and len([s for s in live if s.meeting_id]) == 2
    assert w.tags.tags[("b8.remote_session", sunday[0].id)] == [TAG]
    urgent = [n for n in w.sent if n.template_key == "b8.closure_declared"]
    assert [n.recipient for n in urgent] == [w.parent] and urgent[0].urgency is Urgency.URGENT
    assert c.families_notified == 1
    assert any(n.recipient == w.teacher and n.template_key == "b8.closure_declared_staff"
               for n in w.sent)
    with pytest.raises(ms.Refused):
        declare(w, client_key="c2")  # overlaps
    with pytest.raises(ms.NotFound):
        w.svc.declare(w.admin, w.school, starts_on=SUN, ends_on=SUN, reason="weather",
                      class_ids=[uuid.uuid4()], client_key="c3", now=NOW)


def test_pupils_see_their_timetable_and_ending_cancels_what_is_left(world: World) -> None:
    w = world
    for d in (SUN, MON, TUE):
        slots(w, d)
    c = declare(w)
    w.svc.view_class(w.pupils[1], w.g3, pupil_id=w.pupils[1])
    w.svc.view_class(w.parent, w.g3, pupil_id=w.pupils[0], parent=True)
    with pytest.raises(ms.Forbidden):
        w.svc.view_class(w.nine[0], w.g3, pupil_id=w.nine[0])
    s = next(x for x in w.svc.sessions(w.g3, SUN, SUN) if x.mode == "live")
    w.svc.set_live_link(w.teacher, s.id, provider="manual",
                        link="https://teams.microsoft.com/l/meetup-join/1", now=NOW)
    w.svc.set_explanation(w.teacher, s.id, "https://example.org/short-video")
    with pytest.raises(ms.Refused):
        w.svc.set_explanation(w.teacher, s.id, "javascript:alert(1)")
    w.svc.set_recap(w.teacher, s.id, "We read the story and found the long vowels.")
    w.svc.end(w.admin, c.id, at(MON, 7))
    left = [x for x in w.svc.sessions(w.g3, SUN, TUE) if x.status == "planned"]
    assert {x.day for x in left} == {SUN}
    assert any(n.template_key == "b8.closure_ended" for n in w.sent)


def test_the_daily_check_lists_who_to_phone_and_flags_after_the_set_days(world: World) -> None:
    w = world
    c = declare(w, starts_on=SUN, ends_on=TUE)
    w.svc.check_in(w.pupils[0], at(SUN, 8), parent_id=w.parent, need="printed_pack")
    w.svc.check_in(w.pupils[1], at(SUN, 8, 30))
    w.svc.record_contact(w.teacher, w.g3, w.pupils[2], outcome="no_answer", need=None,
                         now=at(SUN, 10))
    early = w.svc.reach_list(w.teacher, w.g3, at(SUN, 10, 30))
    assert not any(p["follow_up"] for p in early["pupils"])
    late = {p["pupil_id"]: p for p in w.svc.reach_list(w.teacher, w.g3, at(SUN, 12))["pupils"]}
    assert late[str(w.pupils[0])]["status"] == "reached"
    assert late[str(w.pupils[0])]["needs"] == ["printed_pack"]
    assert late[str(w.pupils[2])]["status"] == "no_answer" and late[str(w.pupils[2])]["follow_up"]
    assert late[str(w.pupils[3])]["status"] == "not_yet"
    assert w.seen[-1].what == "b8.reach_list"
    with pytest.raises(ms.Forbidden):
        w.svc.reach_list(w.other_teacher, w.g3, at(SUN, 12))
    # Monday: pupils 0 and 1 again; 2 and 3 not heard from for two school days.
    w.svc.check_in(w.pupils[0], at(MON, 8))
    w.svc.check_in(w.pupils[1], at(MON, 8))
    assert w.svc.raise_due_flags(c.id, at(MON, 20)) == 0  # Monday is not over
    assert w.svc.raise_due_flags(c.id, at(TUE, 6)) == 2
    assert w.svc.raise_due_flags(c.id, at(TUE, 7)) == 0  # once per pupil
    assert {f.subject_ids for f in w.flags} == {(w.pupils[2],), (w.pupils[3],)}
    assert all(f.reason.value == "attendance" and f.source.value == "system" for f in w.flags)
    ref = w.flags[0].excerpt_ref
    assert ref is not None and ref.kind == "b8.unreached"
    detail = w.svc.flag_detail(w.welfare, ref.id)
    assert detail["unreached_school_days"] == 2 and "name" not in detail
    with pytest.raises(ms.Forbidden):
        w.svc.flag_detail(w.teacher, ref.id)
    with pytest.raises(ms.Refused):
        w.svc.check_in(w.nine[0], at(MON, 8))  # their class is not closed


def test_packs_and_offline_work_sync_without_silent_overwrites(world: World) -> None:
    w = world
    c = declare(w)
    pack = w.svc.build_pack(w.teacher, w.g3, start=SUN, end=TUE, language="both",
                            client_key="p1", now=NOW)
    assert w.svc.build_pack(w.teacher, w.g3, start=SUN, end=TUE, language="both",
                            client_key="p1", now=NOW).id == pack.id
    assert pack.closure_id == c.id and pack.lesson_count == 1
    assert w.tags.tags[("b8.lesson_pack", pack.id)] == [TAG]
    html = w.files.blobs[pack.file_id].decode()
    assert "Reading together" in html and "Fatima" not in html
    assert w.svc.pack_link(w.parent, pack.id, pupil_id=w.pupils[0], parent=True)
    with pytest.raises(ms.Forbidden):
        w.svc.pack_link(w.nine[0], pack.id, pupil_id=w.nine[0])

    def item(data: bytes, base: int, key: str = "L1/review/p1") -> cs.WorkItem:
        return cs.WorkItem(key, base, data, "b12-ink-v1", at(SUN, 9))

    p = w.pupils[1]
    first = cs.sync_work(w.svc, p, pack.id, [item(b'{"strokes":[1]}', 0)], at(SUN, 18))
    assert [(r.status, r.version) for r in first] == [("saved", 1)]
    again = cs.sync_work(w.svc, p, pack.id, [item(b'{"strokes":[1]}', 0)], at(SUN, 18))
    assert again[0].status == "unchanged"
    second = cs.sync_work(w.svc, p, pack.id, [item(b'{"strokes":[1,2]}', 1)], at(SUN, 19))
    assert second[0].version == 2
    stale = cs.sync_work(w.svc, p, pack.id, [item(b'{"strokes":[9]}', 1)], at(SUN, 20))
    assert [(r.status, r.version) for r in stale] == [("conflict", 2)]
    typed = cs.sync_work(w.svc, p, pack.id, [cs.WorkItem("L1/review/p2", 0, b"long vowels",
                                                         "text-v1", at(SUN, 9), "text/plain")],
                         at(SUN, 20))
    assert typed[0].status == "saved"
    seen = cs.work_for(w.svc, w.teacher, pack.id, p)
    assert [s["version"] for s in seen] == [2, 1] and w.seen[-1].what == "b8.pack_work"
    with pytest.raises(ms.Forbidden):
        cs.work_for(w.svc, w.other_teacher, pack.id, p)
    with pytest.raises(ms.Forbidden):
        cs.sync_work(w.svc, w.nine[0], pack.id, [item(b"x", 0)], at(SUN, 20))
    stored = [f for f in w.files.files.values() if f.purpose == "b8.pack_work"]
    assert stored and all(f.pupil_id == p for f in stored)


def test_return_summary_shows_what_was_taught_and_who_needs_catching_up(
        world: World) -> None:
    w = world
    for d in (SUN, MON, TUE):
        slots(w, d)
    c = declare(w)
    for d in (SUN, MON, TUE):
        w.svc.check_in(w.pupils[0], at(d, 8))
    w.svc.check_in(w.pupils[1], at(SUN, 8))
    w.svc.end(w.admin, c.id, at(TUE, 18))
    out = w.svc.return_summary(w.teacher, c.id, w.g3)
    assert out["school_days"] == 3
    assert out["standards"] == [{"framework_id": str(FW), "standard_code": "AR.G03.01"}]
    rows = {r["pupil_id"]: r for r in out["pupils"]}
    assert not rows[str(w.pupils[0])]["catch_up"] and rows[str(w.pupils[1])]["catch_up"]
    with pytest.raises(ms.Forbidden):
        w.svc.return_summary(w.other_teacher, c.id, w.g3)


def test_nightly_retention_clears_old_reach_checks(world: World) -> None:
    w = world
    c = declare(w)
    w.svc.check_in(w.pupils[0], at(SUN, 8))
    w.svc.end(w.admin, c.id, at(SUN, 18))
    assert cs.purge_expired(w.db, at(SUN, 18) + timedelta(days=30)) == 0
    assert cs.purge_expired(w.db, at(SUN, 18) + timedelta(days=91)) == 1
    assert w.db.scalar(select(func.count()).select_from(RemoteSession)) == 0  # no timetable


def test_closure_over_http_and_the_days_after_it(world: World, client: TestClient,
                                                 session: Session) -> None:
    """Everyone in the class can see that it is learning from home; only its staff are pointed
    to the return plan, for a month; anyone else gets 404."""
    w = world
    now = [at(MON, 9)]
    app.dependency_overrides[get_clock] = lambda: (lambda: now[0])
    try:
        url = f"/api/v1/continuity/classes/{w.g3}/closure"
        c = declare(w)
        _staff_login(client, session, w.parent)
        assert client.get(url, params={"pupil_id": str(w.pupils[1])}).status_code == 404
        mine = client.get(url, params={"pupil_id": str(w.pupils[0])}).json()
        assert mine["closure"]["reason"] == c.reason and "returning_from" not in mine
        _staff_login(client, session, w.other_teacher)
        assert client.get(url).status_code == 404
        _staff_login(client, session, w.teacher)
        assert client.get(url).json()["returning_from"] is None
        w.svc.end(w.admin, c.id, at(MON, 18))
        now[0] = at(MON, 9) + timedelta(days=2)
        assert client.get(url).json() == {"closure": None, "returning_from": str(c.id)}
        now[0] = at(MON, 9) + timedelta(days=60)
        assert client.get(url).json()["returning_from"] is None
    finally:
        app.dependency_overrides.pop(get_clock, None)
