"""P5 reading fluency against the database, on real WS3 schools, classes, generated pupils,
parent links, memberships and setting storage; only the audio store is a stand-in.

Done when: a teacher can run a one-minute reading for a KG-3 pupil, the server times and scores
it with versioned method and profile keys, practice is never evidence, audio needs authority
permission + school switch + parent consent and is deleted on time or on withdrawal, and a
withdrawn pupil's data is erased.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.policy.registry import Value
from app.modules.reading_fluency import benchmarks, probes
from app.modules.reading_fluency.benchmarks import Kind
from app.modules.reading_fluency.models import AudioConsent, Reading, Recording
from app.modules.reading_fluency.ports import (
    SchoolsDirectory,
    SchoolsGuardians,
    SchoolsPupilConsent,
)
from app.modules.reading_fluency.service import (
    Forbidden,
    NotFound,
    ReadingFluencyService,
    Refused,
)
from app.modules.schools import models as schools_models
from app.modules.schools.service import Schools
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

T0 = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday
# Filled per test by the `world` fixture with real row ids.
NATION = SCHOOL = CLASS = OTHER_CLASS = uuid.uuid4()


@dataclass
class FakeAudio:
    deleted: list[str] = field(default_factory=list)
    saved: list[str] = field(default_factory=list)

    def save(self, *, organisation_id: uuid.UUID, teacher_id: uuid.UUID, pupil_id: uuid.UUID,
             content_type: str, data: bytes, days: int) -> str:
        self.saved.append(f"{organisation_id}/{uuid.uuid4()}")
        return self.saved[-1]

    def delete(self, storage_ref: str) -> None:
        self.deleted.append(storage_ref)


@dataclass
class World:
    svc: ReadingFluencyService
    schools: Schools
    audio: FakeAudio
    authority: uuid.UUID
    teacher: uuid.UUID
    admin: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"rf-{uuid.uuid4().hex[:10]}@school.example.com", role=role,
             status="active")
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    global NATION, SCHOOL, CLASS, OTHER_CLASS
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    authority, teacher, admin, outsider, other_admin, parent = (_user(session)
                                                                for _ in range(6))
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
    schools.grant_staff(schools.actor(other_admin), b.id, outsider.email, Role.TEACHER)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    klass = schools.create_class(aa, a.id, "2A", 2, "2026-2027")
    older = schools.create_class(aa, a.id, "6A", 6, "2026-2027")
    schools.assign_teacher(aa, klass.id, teacher.email)
    schools.assign_teacher(aa, older.id, teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, klass.id, 4)]
    schools.add_generated_pupils(aa, older.id, 1)
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    NATION, SCHOOL, CLASS, OTHER_CLASS = nation.id, a.id, klass.id, older.id
    audio = FakeAudio()
    svc = ReadingFluencyService(session, SchoolsDirectory(schools), schools.store,
                                SchoolsGuardians(schools), SchoolsPupilConsent(session), audio)
    return World(svc, schools, audio, authority.id, teacher.id, admin.id, outsider.id,
                 parent.id, pupils)


def _set(w: World, key: str, level: Level, scope_id: uuid.UUID, value: Value) -> None:
    """Write a setting through WS3's audited store."""
    w.schools.store.write(key, level, scope_id, value, locked=False, actor_id=w.admin)


def _read(w: World, pupil: uuid.UUID, kind: Kind, attempted: int, errors: Sequence[int],
          *, at: datetime = T0, key: str | None = None, window: uuid.UUID | None = None,
          right: Sequence[int] = ()) -> dict[str, object]:
    r = w.svc.start(w.teacher, CLASS, pupil, kind, at, client_key=key or uuid.uuid4().hex,
                    window_id=window)
    return w.svc.submit(w.teacher, r["reading_id"], at + timedelta(seconds=75),  # type: ignore[arg-type]
                        attempted=attempted, errors=errors, questions_right=right)


def test_a_reading_is_timed_by_the_server_scored_and_banded(world: World) -> None:
    res = _read(world, world.pupils[0], Kind.WORDS, 30, [2, 5, 7])
    assert res["per_minute"] == 27.0 and res["band"] == "developing"
    assert res["method_version"] == "fluency-v1"
    assert res["profile_key"] == "placeholder-fluency-v1"
    assert res["tier"] == "practice" and res["reportable"] is False and res["placeholder"]
    probe = probes.bank()["wd-a"]
    assert res["missed"] == [probe.items[2], probe.items[5], probe.items[7]]
    assert res["next_step"] == benchmarks.NEXT_STEPS[(Kind.WORDS, benchmarks.Band.DEVELOPING)]


def test_submitting_before_the_minute_ends_needs_finished_or_stop(world: World) -> None:
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.PASSAGE, T0, client_key="p1")
    rid = r["reading_id"]
    with pytest.raises(Refused):
        world.svc.submit(world.teacher, rid, T0 + timedelta(seconds=40), attempted=45, errors=[])
    world.svc.finish(world.teacher, rid, T0 + timedelta(seconds=45))
    res = world.svc.submit(world.teacher, rid, T0 + timedelta(seconds=70), attempted=45,
                           errors=[], questions_right=[0, 1, 2, 3])
    assert res["per_minute"] == 60.0 and res["comprehension"] == {"asked": 5, "right": 4}


def test_a_stopped_reading_is_kept_but_not_scored(world: World) -> None:
    r = world.svc.start(world.teacher, CLASS, world.pupils[1], Kind.WORDS, T0, client_key="s")
    res = world.svc.submit(world.teacher, r["reading_id"], T0 + timedelta(seconds=20),
                           attempted=0, errors=[], stopped=True)
    assert res["status"] == "stopped" and "per_minute" not in res


def test_start_and_submit_are_idempotent(world: World) -> None:
    a = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="k")
    b = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="k")
    assert a["reading_id"] == b["reading_id"]
    later = T0 + timedelta(seconds=70)
    one = world.svc.submit(world.teacher, a["reading_id"], later, attempted=20, errors=[1])
    two = world.svc.submit(world.teacher, a["reading_id"], later, attempted=20, errors=[1])
    assert one == two
    with pytest.raises(Refused):
        world.svc.submit(world.teacher, a["reading_id"], later, attempted=21, errors=[1])


def test_marking_must_be_saved_soon(world: World) -> None:
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="late")
    with pytest.raises(Refused):
        world.svc.submit(world.teacher, r["reading_id"], T0 + timedelta(minutes=20),
                         attempted=20, errors=[])


def test_forms_alternate_per_pupil(world: World) -> None:
    first = _read(world, world.pupils[0], Kind.NONWORDS, 10, [])
    second = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.NONWORDS,
                             T0 + timedelta(days=1), client_key="nw2")
    assert first["reading_id"] != second["reading_id"]
    assert second["probe"]["form"] == "B"  # type: ignore[index]


def test_weekly_cap_protects_young_pupils(world: World) -> None:
    for i in range(4):
        _read(world, world.pupils[2], Kind.LETTER_SOUNDS, 10, [], at=T0 + timedelta(hours=i))
    with pytest.raises(Refused):
        world.svc.start(world.teacher, CLASS, world.pupils[2], Kind.WORDS,
                        T0 + timedelta(hours=5), client_key="fifth")
    # A week later the pupil can read again.
    world.svc.start(world.teacher, CLASS, world.pupils[2], Kind.WORDS, T0 + timedelta(days=8),
                    client_key="next-week")


def test_only_staff_of_the_class_can_run_or_see_readings(world: World) -> None:
    with pytest.raises(Forbidden):
        world.svc.start(world.outsider, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="x")
    res = _read(world, world.pupils[0], Kind.WORDS, 20, [])
    with pytest.raises(NotFound):
        world.svc.finish(world.outsider, res["reading_id"], T0)  # type: ignore[arg-type]
    assert world.svc.pupil_history(world.admin, CLASS, world.pupils[0])
    with pytest.raises(NotFound):
        world.svc.start(world.teacher, CLASS, uuid.uuid4(), Kind.WORDS, T0, client_key="y")


def test_no_reading_for_a_real_or_departed_pupil_until_ws3_consent_lands(
        world: World, session: Session) -> None:
    real = session.get(schools_models.Pupil, world.pupils[3])
    assert real is not None
    real.generated = False  # a real pupil: needs WS3's parental consent records first
    session.flush()
    with pytest.raises(Refused):
        world.svc.start(world.teacher, CLASS, world.pupils[3], Kind.WORDS, T0, client_key="c")
    left = session.get(schools_models.Pupil, world.pupils[2])
    assert left is not None
    left.left_at = T0 - timedelta(days=1)
    session.flush()
    with pytest.raises(Refused):
        world.svc.start(world.teacher, CLASS, world.pupils[2], Kind.WORDS, T0, client_key="d")


def test_letter_sounds_can_be_checked_above_kg_without_a_benchmark(world: World) -> None:
    res = _read(world, world.pupils[0], Kind.LETTER_SOUNDS, 30, [])
    assert res["band"] is None and res["next_step"] is None and res["per_minute"] == 30.0


def test_only_kg_to_grade_3(world: World) -> None:
    pupil = world.svc.directory.pupils_in(OTHER_CLASS)[0]
    with pytest.raises(Refused):
        world.svc.start(world.teacher, OTHER_CLASS, pupil, Kind.WORDS, T0, client_key="g6")


def test_supervised_windows_set_the_tier_but_placeholders_are_never_reportable(
        world: World) -> None:
    w = world.svc.create_window(world.authority, level=Level.NATION, scope_id=NATION, grade=2,
                                opens_at=T0, closes_at=T0 + timedelta(days=7), supervised=True,
                                locked=True, client_key="rw1")
    res = _read(world, world.pupils[0], Kind.PASSAGE, 40, [], window=w.id)
    assert res["tier"] == "national_check" and res["reportable"] is False
    assert world.svc.evidence_for(SCHOOL, world.pupils) == []
    school = world.svc.create_window(world.admin, level=Level.SCHOOL, scope_id=SCHOOL, grade=2,
                                     opens_at=T0, closes_at=T0 + timedelta(days=7),
                                     supervised=True, locked=False, client_key="rw2")
    assert _read(world, world.pupils[1], Kind.WORDS, 20, [], window=school.id)["tier"] == \
        "school_check"
    with pytest.raises(Refused):
        world.svc.create_window(world.admin, level=Level.SCHOOL, scope_id=SCHOOL, grade=2,
                                opens_at=T0, closes_at=T0 + timedelta(days=7), supervised=True,
                                locked=True, client_key="rw3")
    with pytest.raises(Forbidden):
        world.svc.create_window(world.teacher, level=Level.SCHOOL, scope_id=SCHOOL, grade=2,
                                opens_at=T0, closes_at=T0 + timedelta(days=7), supervised=True,
                                locked=False, client_key="rw4")


def test_official_supervised_readings_become_evidence(world: World, monkeypatch:
                                                      pytest.MonkeyPatch) -> None:
    official = benchmarks.Profile("official-test", Provenance.OFFICIAL, 0.9,
                                  benchmarks.PLACEHOLDER.cuts, "test only")
    monkeypatch.setitem(benchmarks.PROFILES, official.key, official)
    bank = {k: probes.Probe(**{**p.__dict__, "provenance": Provenance.OFFICIAL})
            for k, p in probes.bank().items()}
    monkeypatch.setattr(probes, "bank", lambda: bank)
    w = world.svc.create_window(world.authority, level=Level.NATION, scope_id=NATION, grade=2,
                                opens_at=T0, closes_at=T0 + timedelta(days=7), supervised=True,
                                locked=True, client_key="rw-off")
    w.benchmark_profile = official.key  # as if the authority had chosen an official profile
    res = _read(world, world.pupils[0], Kind.WORDS, 40, [], window=w.id)
    assert res["reportable"] is True
    practice = _read(world, world.pupils[1], Kind.WORDS, 40, [])
    assert practice["reportable"] is False
    ev = world.svc.evidence_for(SCHOOL, world.pupils)
    assert [e["pupil_id"] for e in ev] == [world.pupils[0]]


def test_practice_can_never_be_stored_as_reportable(world: World, session: Session) -> None:
    res = _read(world, world.pupils[0], Kind.WORDS, 20, [])
    r = session.get(Reading, res["reading_id"])
    assert r is not None
    r.reportable = True
    with pytest.raises(IntegrityError), session.begin_nested():
        session.flush()


def test_class_overview_is_in_roster_order_and_suggests_who_to_listen_to(world: World) -> None:
    _read(world, world.pupils[1], Kind.WORDS, 40, [])  # on track
    _read(world, world.pupils[0], Kind.WORDS, 12, [])  # needs support
    view = world.svc.class_overview(world.teacher, CLASS, T0 + timedelta(weeks=4))
    assert [v["pupil_id"] for v in view] == list(world.svc.directory.pupils_in(CLASS))
    due = {v["pupil_id"]: v["listen_due"] for v in view}
    # Needs support: due after 3 weeks (half of 6); on track: not yet; never read: due.
    assert due[world.pupils[0]] and not due[world.pupils[1]] and due[world.pupils[2]]


def _audio_on(w: World) -> None:
    _set(w, "fluency.audio_recording_permitted", Level.NATION, NATION, True)
    _set(w, "fluency.audio_recording_enabled", Level.SCHOOL, SCHOOL, True)


def test_audio_needs_permission_school_switch_and_parent_consent(world: World) -> None:
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="a1")
    rid = r["reading_id"]
    with pytest.raises(Refused):  # nothing switched on
        world.svc.attach_recording(world.teacher, rid, "s3://x/1", T0)
    world.svc.set_audio_consent(world.parent, world.pupils[0], SCHOOL, True, T0)
    with pytest.raises(Refused):  # consent alone is not enough
        world.svc.attach_recording(world.teacher, rid, "s3://x/1", T0)
    _set(world, "fluency.audio_recording_enabled", Level.SCHOOL, SCHOOL, True)
    with pytest.raises(Refused):  # the school cannot switch it on without the authority
        world.svc.attach_recording(world.teacher, rid, "s3://x/1", T0)
    _audio_on(world)
    rec = world.svc.attach_recording(world.teacher, rid, "s3://x/1", T0)
    assert rec.delete_after == T0 + timedelta(days=30)
    assert world.svc.recording_ref(world.teacher, rid) == "s3://x/1"


def test_only_a_linked_parent_can_consent(world: World) -> None:
    with pytest.raises(NotFound):
        world.svc.set_audio_consent(world.parent, world.pupils[1], SCHOOL, True, T0)


def test_withdrawing_consent_deletes_recordings_at_once(world: World, session: Session) -> None:
    _audio_on(world)
    world.svc.set_audio_consent(world.parent, world.pupils[0], SCHOOL, True, T0)
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="a2")
    world.svc.attach_recording(world.teacher, r["reading_id"], "s3://x/2", T0)
    world.svc.set_audio_consent(world.parent, world.pupils[0], SCHOOL, False,
                                T0 + timedelta(hours=1))
    assert world.audio.deleted == ["s3://x/2"]
    assert world.svc.recording_ref(world.teacher, r["reading_id"]) is None
    actions = session.scalars(select(AudioConsent.action).where(
        AudioConsent.pupil_id == world.pupils[0]).order_by(AudioConsent.at)).all()
    assert actions == ["grant", "withdraw"]  # append-only history


def test_recordings_are_purged_after_retention(world: World) -> None:
    _audio_on(world)
    world.svc.set_audio_consent(world.parent, world.pupils[0], SCHOOL, True, T0)
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="a3")
    world.svc.attach_recording(world.teacher, r["reading_id"], "s3://x/3", T0)
    assert world.svc.purge_recordings(T0 + timedelta(days=29)) == 0
    assert world.svc.purge_recordings(T0 + timedelta(days=30)) == 1
    assert world.audio.deleted == ["s3://x/3"]


def test_erase_pupil_removes_readings_audio_and_consents(world: World, session: Session) -> None:
    _audio_on(world)
    world.svc.set_audio_consent(world.parent, world.pupils[0], SCHOOL, True, T0)
    r = world.svc.start(world.teacher, CLASS, world.pupils[0], Kind.WORDS, T0, client_key="e")
    world.svc.attach_recording(world.teacher, r["reading_id"], "s3://x/4", T0)
    world.svc.erase_pupil(world.pupils[0], T0 + timedelta(days=1))
    assert world.audio.deleted == ["s3://x/4"]
    for model in (Reading, Recording, AudioConsent):
        assert session.scalars(select(model).where(
            model.pupil_id == world.pupils[0])).all() == []  # type: ignore[attr-defined]


def test_reading_weeks_are_listed_opened_and_removed_only_before_they_start(world: World) -> None:
    w = world.svc.create_window(world.admin, level=Level.SCHOOL, scope_id=SCHOOL, grade=2,
                                opens_at=T0 + timedelta(days=1), closes_at=T0 + timedelta(days=6),
                                supervised=True, locked=False, client_key="week-one")
    assert [x.id for x in world.svc.weeks_at(world.admin, Level.SCHOOL, SCHOOL, T0)] == [w.id]
    with pytest.raises(Forbidden):
        world.svc.weeks_at(world.teacher, Level.SCHOOL, SCHOOL, T0)
    assert world.svc.open_weeks(world.teacher, CLASS, T0) == []
    open_at = T0 + timedelta(days=2)
    assert [x.id for x in world.svc.open_weeks(world.teacher, CLASS, open_at)] == [w.id]
    with pytest.raises(NotFound):
        world.svc.remove_week(world.teacher, w.id, T0)
    with pytest.raises(Refused):
        world.svc.remove_week(world.admin, w.id, open_at)
    world.svc.remove_week(world.admin, w.id, T0)
    assert world.svc.open_weeks(world.teacher, CLASS, open_at) == []


def test_kinds_follow_the_grade(world: World) -> None:
    assert world.svc.kinds_for(0) == [Kind.LETTER_SOUNDS]
    assert Kind.PASSAGE in world.svc.kinds_for(2)


def test_nothing_is_stored_unless_every_yes_is_given(world: World) -> None:
    pupil = world.pupils[0]
    r = world.svc.start(world.teacher, CLASS, pupil, Kind.WORDS, T0, client_key="rec-one-1")
    rid = r["reading_id"]
    with pytest.raises(Refused):
        world.svc.record(world.teacher, rid, T0, content_type="audio/webm", data=b"x")
    assert world.audio.saved == []
    assert world.svc.audio_choice(world.parent, pupil) == {"asked": False, "granted": False}
    _set(world, "fluency.audio_recording_permitted", Level.NATION, NATION, True)
    _set(world, "fluency.audio_recording_enabled", Level.SCHOOL, SCHOOL, True)
    world.svc.set_audio_consent(world.parent, pupil, SCHOOL, True, T0)
    assert world.svc.audio_choice(world.parent, pupil) == {"asked": True, "granted": True}
    world.svc.record(world.teacher, rid, T0, content_type="audio/webm", data=b"x")
    world.svc.record(world.teacher, rid, T0, content_type="audio/webm", data=b"x")
    assert len(world.audio.saved) == 1
    with pytest.raises(NotFound):
        world.svc.audio_choice(world.parent, world.pupils[1])
    world.svc.set_audio_consent(world.parent, pupil, SCHOOL, False, T0 + timedelta(minutes=5))
    assert world.audio.deleted == world.audio.saved
