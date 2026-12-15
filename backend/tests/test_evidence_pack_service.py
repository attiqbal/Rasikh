"""B7 against the database, on real WS3 schools, classes, generated pupils, memberships and
setting storage, WS2 standards and WS5's self-review pack.

Done when: a teacher records supervised in-class and oral checks for their own class, results
feed the learner profile through B0's evidence contract, corrections and withdrawals keep
history and retract evidence, practice and placeholder standards never count, checks per pupil
are capped, and a school leader builds a frozen, aggregate-only evidence pack mapped to the 16
national identity criteria with the school's own levels, plan text and checklist.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.contracts import privacy
from app.modules.contracts.evidence import EvidenceEvent, EvidenceSource, record_evidence
from app.modules.evidence_pack.models import CheckResult, Pack, ProfileEvent
from app.modules.evidence_pack.outcomes import Explained, Kind, Mode, Outcome
from app.modules.evidence_pack.ports import (
    SchoolsEvidenceDirectory,
    SchoolsPupilConsent,
    SqlStandardsLookup,
)
from app.modules.evidence_pack.service import (
    EvidenceService,
    Forbidden,
    NotFound,
    Refused,
    ResultIn,
)
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.policy.registry import Value
from app.modules.reports.ports import SchoolsReportsDirectory, SqlStandards
from app.modules.reports.service import ReportsService
from app.modules.schools.service import Schools
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

T0 = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday
PUPILS = 12


def _framework(code: str, prefix: str, provenance: str, n: int) -> dict[str, object]:
    out: dict[str, object] = {
        "provenance": provenance,
        "framework": {"code": code, "subject": "arabic", "title_ar": "إطار",
                      "title_en": "B7 test", "version": "0", "track": "native"},
        "domains": [{"code": "reading", "name_ar": "القراءة", "name_en": "Reading"}],
        "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_ar": "محور",
                     "name_en": "Strand"}],
        "competencies": [],
        "standards": [{"code": f"{prefix}.G05.01.0{i}", "grade": 5, "band": "4-6",
                       "strand": 1, "number": i, "text_ar": f"نص {i}", "competencies": [],
                       "outcomes": []} for i in range(1, n + 1)],
        "prerequisites": [],
    }
    if provenance == "official":
        out["source"] = {"publisher": "Test", "year": 2026, "url": "https://example.test"}
    return out


@dataclass
class World:
    svc: EvidenceService
    schools: Schools
    org: uuid.UUID
    klass: uuid.UUID
    other_class: uuid.UUID
    teacher: uuid.UUID
    other_teacher: uuid.UUID
    leader: uuid.UUID
    admin: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]
    official: list[uuid.UUID]
    placeholder: list[uuid.UUID]


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"b7-{uuid.uuid4().hex[:10]}@school.example.com", role=role,
             status="active")
    db.add(u)
    db.flush()
    return u


def _ids(db: Session, code: str) -> list[uuid.UUID]:
    return list(db.scalars(select(sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == code).order_by(sm.Standard.code)))


@pytest.fixture(autouse=True)
def _access_log() -> Iterator[None]:
    """B0's database access log lands in B0 part 2; until then the contract's fake stands in."""
    from app.modules.contracts.testing import fake_access_log

    with fake_access_log():
        yield


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    teacher, other_teacher, leader, admin, parent = (_user(session) for _ in range(5))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Testland")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School A LLC")
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, other_teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, leader.email, Role.SCHOOL_LEADER)
    klass = schools.create_class(aa, a.id, "5A", 5, "2026-2027")
    other = schools.create_class(aa, a.id, "5B", 5, "2026-2027")
    schools.assign_teacher(aa, klass.id, teacher.email)
    schools.assign_teacher(aa, other.id, other_teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, klass.id, PUPILS)]
    schools.add_generated_pupils(aa, other.id, 2)
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    import_data(session, _framework("test-b7-official", "AR", "official", 4), "b7-test")
    import_data(session, _framework("test-b7-placeholder", "AR.PH", "placeholder", 2), "b7-ph")
    std = SqlStandardsService(session)
    reports = ReportsService(session, SchoolsReportsDirectory(schools), schools.store,
                             SqlStandards(std))
    svc = EvidenceService(session, SchoolsEvidenceDirectory(schools), schools.store,
                          SchoolsPupilConsent(session), SqlStandardsLookup(std),
                          self_review=reports)
    return World(svc, schools, a.id, klass.id, other.id, teacher.id, other_teacher.id,
                 leader.id, admin.id, parent.id, pupils, _ids(session, "test-b7-official"),
                 _ids(session, "test-b7-placeholder"))


def _set(w: World, key: str, level: Level, scope_id: uuid.UUID, value: Value) -> None:
    w.schools.store.write(key, level, scope_id, value, locked=False, actor_id=w.admin)


def _check(w: World, outcomes: dict[uuid.UUID, Outcome], *, std: uuid.UUID | None = None,
           at: datetime = T0, kind: Kind = Kind.IN_CLASS, key: str | None = None,
           **extra: object) -> dict[str, object]:
    s = std or w.official[0]
    return w.svc.record_check(
        w.teacher, w.klass, client_key=key or uuid.uuid4().hex, kind=kind,
        mode=Mode.SPOKEN if kind is Kind.ORAL else Mode.WRITTEN, conditions="closed",
        title="Exit ticket", standard_ids=[s], supervised=True,
        results=[ResultIn(p, s, o, **extra) for p, o in outcomes.items()],  # type: ignore[arg-type]
        now=at)


def test_a_teacher_records_a_supervised_check_and_it_feeds_the_profile(
        world: World, session: Session) -> None:
    w = world
    out = _check(w, {w.pupils[0]: Outcome.SECURE, w.pupils[1]: Outcome.NOT_YET,
                     w.pupils[2]: Outcome.ABSENT}, next_step=None)
    assert out["reportable"] is True and out["method_version"] == "teacher-judgement-v1"
    events = session.scalars(select(ProfileEvent).order_by(ProfileEvent.score)).all()
    assert [(e.source, e.score) for e in events] == [("supervised", 0.0), ("supervised", 1.0)]
    entries = w.svc.profile_entries(w.org, w.klass, w.pupils[0], "arabic", "pupil")
    assert entries and entries[0]["outcome"] == "secure" and entries[0]["source"] == "supervised"
    view = w.svc.class_evidence(w.teacher, w.klass)
    assert view["follow_up"] == [{"pupil_id": str(w.pupils[1]),
                                  "standard_id": str(w.official[0])}]


def test_recording_is_idempotent_on_the_key(world: World, session: Session) -> None:
    w = world
    a = _check(w, {w.pupils[0]: Outcome.SECURE}, key="same-key-123")
    b = _check(w, {w.pupils[0]: Outcome.NOT_YET}, key="same-key-123")
    assert a == b and session.scalar(select(CheckResult.outcome)) == "secure"


def test_only_the_class_teacher_records_and_only_for_its_pupils(world: World) -> None:
    w = world
    with pytest.raises(Forbidden):
        w.svc.record_check(w.other_teacher, w.klass, client_key="k" * 10, kind=Kind.IN_CLASS,
                           mode=Mode.WRITTEN, conditions="closed", title="t",
                           standard_ids=[w.official[0]], supervised=True,
                           results=[ResultIn(w.pupils[0], w.official[0], Outcome.SECURE)],
                           now=T0)
    stranger = w.schools.pupils_in(w.other_class)[0]
    with pytest.raises(Refused, match="not in this class"):
        _check(w, {stranger: Outcome.SECURE})


def test_unsupervised_work_is_refused_as_practice(world: World) -> None:
    w = world
    with pytest.raises(Refused, match="practice"):
        w.svc.record_check(w.teacher, w.klass, client_key="k" * 10, kind=Kind.IN_CLASS,
                           mode=Mode.WRITTEN, conditions="closed", title="t",
                           standard_ids=[w.official[0]], supervised=False,
                           results=[ResultIn(w.pupils[0], w.official[0], Outcome.SECURE)],
                           now=T0)


def test_placeholder_standards_are_kept_but_never_reportable(world: World) -> None:
    w = world
    out = _check(w, {w.pupils[0]: Outcome.SECURE}, std=w.placeholder[0])
    assert out["reportable"] is False


def test_oral_checks_about_work_record_whether_the_pupil_explained_it(world: World) -> None:
    w = world
    work = uuid.uuid4()
    out = _check(w, {w.pupils[0]: Outcome.DEVELOPING}, kind=Kind.ORAL,
                 work_ref_kind="writing_draft", work_ref_id=work, explained=Explained.PARTLY)
    assert out["results"][0]["explained"] == "partly"  # type: ignore[index]
    with pytest.raises(Refused, match="oral check"):
        _check(w, {w.pupils[1]: Outcome.SECURE}, explained=Explained.YES)
    with pytest.raises(Refused):
        w.svc.record_check(w.teacher, w.klass, client_key="k" * 10, kind=Kind.ORAL,
                           mode=Mode.WRITTEN, conditions="closed", title="t",
                           standard_ids=[w.official[0]], supervised=True,
                           results=[ResultIn(w.pupils[0], w.official[0], Outcome.SECURE)],
                           now=T0)


def test_checks_per_pupil_are_capped_each_week(world: World) -> None:
    w = world
    _set(w, "evidence.max_checks_per_pupil_per_week", Level.SCHOOL, w.org, 2)
    _check(w, {w.pupils[0]: Outcome.SECURE})
    _check(w, {w.pupils[0]: Outcome.SECURE}, at=T0 + timedelta(hours=1))
    with pytest.raises(Refused, match="seven days"):
        _check(w, {w.pupils[0]: Outcome.SECURE}, at=T0 + timedelta(hours=2))
    _check(w, {w.pupils[0]: Outcome.ABSENT}, at=T0 + timedelta(hours=2))  # absence is fine
    _check(w, {w.pupils[0]: Outcome.SECURE}, at=T0 + timedelta(days=8))


def test_a_correction_keeps_history_and_replaces_the_evidence(
        world: World, session: Session) -> None:
    w = world
    out = _check(w, {w.pupils[0]: Outcome.NOT_YET})
    rid = uuid.UUID(out["results"][0]["id"])  # type: ignore[index]
    new = w.svc.correct_result(w.teacher, rid, outcome=Outcome.SECURE, next_step="Read on",
                               note=None, explained=None, now=T0 + timedelta(hours=1))
    assert new["supersedes_id"] == str(rid)
    assert session.scalars(select(CheckResult)).all().__len__() == 2
    assert [e.score for e in session.scalars(select(ProfileEvent))] == [1.0]
    with pytest.raises(Refused, match="already corrected"):
        w.svc.correct_result(w.teacher, rid, outcome=Outcome.SECURE, next_step=None,
                             note=None, explained=None, now=T0 + timedelta(hours=2))
    with pytest.raises(Refused, match="14 days"):
        w.svc.correct_result(w.teacher, uuid.UUID(new["id"]), outcome=Outcome.NOT_YET,
                             next_step=None, note=None, explained=None,
                             now=T0 + timedelta(days=15))


def test_a_withdrawn_check_stops_counting(world: World, session: Session) -> None:
    w = world
    out = _check(w, {w.pupils[0]: Outcome.SECURE})
    w.svc.void_check(w.teacher, uuid.UUID(str(out["check_id"])), "wrong class", T0)
    assert session.scalars(select(ProfileEvent)).all() == []
    assert w.svc.class_evidence(w.teacher, w.klass)["latest"] == {}


def test_staff_notes_never_reach_pupils_or_parents(world: World) -> None:
    w = world
    _check(w, {w.pupils[0]: Outcome.DEVELOPING}, note="private", next_step="Practise long vowels")
    pupil = w.svc.profile_entries(w.org, w.klass, w.pupils[0], "arabic", "pupil")
    assert pupil and pupil[0]["next_step"] == "Practise long vowels"
    assert "private" not in str(pupil)
    assert w.svc.profile_entries(w.org, w.klass, w.pupils[0], "arabic", "parent") is None
    _set(w, "evidence.parents_see_teacher_evidence", Level.SCHOOL, w.org, True)
    parent = w.svc.profile_entries(w.org, w.klass, w.pupils[0], "arabic", "parent")
    assert parent and "private" not in str(parent)


def test_practice_evidence_never_reaches_the_profile_as_reported(world: World) -> None:
    w = world
    record_evidence(w.svc.db, [EvidenceEvent(w.pupils[0], "AR.G05.01.01",
                                             EvidenceSource.PRACTICE, 0.2, T0)])
    assert w.svc.profile_entries(w.org, w.klass, w.pupils[0], "arabic", "pupil") == []


def test_the_pack_is_built_by_leaders_frozen_and_aggregate_only(
        world: World, session: Session) -> None:
    w = world
    for i, p in enumerate(w.pupils):
        _check(w, {p: Outcome.SECURE if i % 2 else Outcome.NOT_YET})
    _check(w, {w.pupils[0]: Outcome.SECURE}, at=T0 + timedelta(days=3))
    record_evidence(session, [EvidenceEvent(p, "AR.G05.01.02", EvidenceSource.PRACTICE, 0.5,
                                            T0) for p in w.pupils])
    with pytest.raises(Forbidden):
        w.svc.build_pack(w.teacher, w.org, 2026, client_key="pack-key-1", now=T0)
    w.svc.save_entry(w.leader, w.org, 2026, kind="criterion_level", code="3.2", level=3,
                     status=None, text=None, revision=0, now=T0)
    w.svc.save_entry(w.leader, w.org, 2026, kind="plan_section", code="10", level=None,
                     status=None, text="Our assessment policy", revision=0, now=T0)
    w.svc.save_entry(w.leader, w.org, 2026, kind="checklist", code="S1", level=None,
                     status="in_place", text=None, revision=0, now=T0)
    out = w.svc.build_pack(w.leader, w.org, 2026, client_key="pack-key-1",
                           now=T0 + timedelta(days=5))
    c = out["content"]
    assert c["criteria_count"] == 16 and "1.1" in c["gaps"]
    assert next(x for x in c["criteria"] if x["code"] == "3.2")["school_level"] == 3
    oc = c["sections"]["supervised_outcomes"][0]
    assert oc["pupils"] == PUPILS and oc["shares"]["not_yet"] == round(5 / 12, 3)
    assert c["sections"]["follow_up"] == {"hidden": "too_few_pupils"}  # 6 gaps, minimum 10
    _set(w, "evidence.pack_min_pupils", Level.SCHOOL, w.org, 5)
    fu = w.svc.readiness_tracker(w.leader, w.org, 2026, T0)  # live view, same rules
    assert fu["criteria_count"] == 16
    c5 = w.svc.build_pack(w.leader, w.org, 2026, client_key="pack-key-5", now=T0)["content"]
    assert c5["sections"]["follow_up"]["moved_on"] == 1
    rbs = c["sections"]["reported_by_source"][0]
    assert "practice" not in rbs["by_source"] and rbs["by_source"]["supervised"] == PUPILS + 1
    plan10 = next(s for s in c["school_plan"]["sections"] if s["code"] == "10")
    assert plan10["school_text"] == "Our assessment policy" and plan10["rasikh_facts"]
    s1 = c["regulatory_checklist"]["areas"][0]["items"][0]
    assert s1["status"] == "in_place"
    text = str(c)
    assert all(str(p) not in text for p in w.pupils) and str(w.teacher) not in text
    again = w.svc.build_pack(w.leader, w.org, 2026, client_key="pack-key-1", now=T0)
    assert again["pack_id"] == out["pack_id"]
    second = w.svc.build_pack(w.leader, w.org, 2026, client_key="pack-key-2", now=T0)
    assert second["version"] == 3
    row = session.get(Pack, uuid.UUID(out["pack_id"]))
    assert row is not None and len(row.sha256) == 64
    assert w.svc.pack_csv(w.leader, uuid.UUID(out["pack_id"]))[0][0] == "section"
    with pytest.raises(NotFound):
        w.svc.pack(w.teacher, uuid.UUID(out["pack_id"]))


def test_the_live_tracker_shows_all_criteria_without_storing(
        world: World, session: Session) -> None:
    w = world
    t = w.svc.readiness_tracker(w.leader, w.org, 2026, T0)
    assert t["live"] and t["criteria_count"] == 16 and t["school_rating"]["overall"] is None
    assert session.scalars(select(Pack)).all() == []


def test_school_entries_are_leaders_only_and_guard_against_overwrites(world: World) -> None:
    w = world
    with pytest.raises(Forbidden):
        w.svc.save_entry(w.teacher, w.org, 2026, kind="criterion_level", code="1.1", level=2,
                         status=None, text=None, revision=0, now=T0)
    w.svc.save_entry(w.leader, w.org, 2026, kind="criterion_level", code="1.1", level=2,
                     status=None, text=None, revision=0, now=T0)
    with pytest.raises(Refused, match="someone else"):
        w.svc.save_entry(w.leader, w.org, 2026, kind="criterion_level", code="1.1", level=3,
                         status=None, text=None, revision=0, now=T0)
    with pytest.raises(Refused):
        w.svc.save_entry(w.leader, w.org, 2026, kind="criterion_level", code="1.1", level=5,
                         status=None, text=None, revision=1, now=T0)
    with pytest.raises(NotFound):
        w.svc.save_entry(w.leader, w.org, 2026, kind="criterion_level", code="9.9", level=2,
                         status=None, text=None, revision=0, now=T0)


def test_pupil_tables_are_registered_for_export_and_erase() -> None:
    tables = {e.table for e in privacy.registered()}
    assert {"evidence_check_results", "evidence_profile_events"} <= tables
    for t in ("evidence_checks", "evidence_check_results", "evidence_profile_events",
              "evidence_school_entries", "evidence_packs"):
        assert privacy.classification_of(t) is not None
    assert privacy.classification_of("evidence_check_results").level == "C3"  # type: ignore[union-attr]


def test_staff_views_of_pupil_evidence_are_access_logged(world: World) -> None:
    from app.modules.contracts.testing import fake_access_log

    w = world
    out = _check(w, {w.pupils[0]: Outcome.SECURE})
    with fake_access_log() as seen:
        w.svc.class_evidence(w.teacher, w.klass)
        w.svc.check(w.teacher, uuid.UUID(str(out["check_id"])))
    assert [s.what for s in seen] == ["b7.class_evidence", "b7.check"]
    assert all(s.pupil_ids == (w.pupils[0],) for s in seen)


def test_a_teacher_sees_the_grade_standards_with_placeholders_labelled(world: World) -> None:
    w = world
    out = w.svc.class_standards(w.teacher, w.klass, "arabic")
    official = [s for s in out if not s["placeholder"]]
    assert [s["standard_id"] for s in official][:4] == [str(i) for i in w.official]
    assert {s["standard_id"] for s in out if s["placeholder"]} >= {str(i) for i in w.placeholder}
    with pytest.raises(Forbidden):
        w.svc.class_standards(w.other_teacher, w.klass, "arabic")
