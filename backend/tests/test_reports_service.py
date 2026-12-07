"""WS5 reports against the database: a seeded two-semester dataset run through the real WS4 loop.

Done when (execution plan): a seeded two-term dataset produces all reports, totals reconcile with
raw results, and placeholder content never appears in an export. Standards, items and the band
profile here are test fixtures marked official so that results are reportable; a second test
shows that real placeholder data never reaches a report or an export.
"""

import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.learning_loop import bands
from app.modules.learning_loop.models import Attainment, Sitting
from app.modules.learning_loop.ports import StandardsItems
from app.modules.learning_loop.service import LearningLoopService
from app.modules.learning_loop.windows import WindowKind
from app.modules.policy.registry import Value
from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain, SettingChange
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.reports import exports
from app.modules.reports.models import SnapshotCell, SnapshotPupil, SupportEvent
from app.modules.reports.ports import SqlStandards
from app.modules.reports.service import Forbidden, Refused, ReportsService
from app.modules.schools.service import Organisation, SchoolClass, SchoolType
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.provenance import PlaceholderInEvidence, Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level

NATION, SCHOOL, OTHER, C5A, C5B = (uuid.uuid4() for _ in range(5))
S1 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)  # semester 1 diagnostic opens (09:00 Doha)
S2 = datetime(2027, 2, 7, 6, 0, tzinfo=UTC)  # semester 2 diagnostic opens
AFTER_S1 = datetime(2027, 1, 23, 6, 0, tzinfo=UTC)  # semester 1 ended on 22 Jan
AFTER_S2 = datetime(2027, 6, 26, 6, 0, tzinfo=UTC)
OFFICIAL = bands.BandProfile(
    key="test-official-8-v1", provenance=Provenance.OFFICIAL,
    cuts=(0.90, 0.85, 0.80, 0.75, 0.65, 0.45, 0.20), minimum_band=6, focus_from_band=5,
    note="Test fixture marked official.")


def _framework(code: str, provenance: str) -> dict[str, object]:
    return {
        "provenance": provenance,
        **({"source": {"publisher": "Test", "year": 2026, "url": "https://example.test"}}
           if provenance == "official" else {}),
        "framework": {"code": code, "subject": "arabic", "title_ar": "إطار اختبار",
                      "title_en": "Test framework", "version": "0", "track": "native"},
        "domains": [{"code": "reading", "name_ar": "القراءة", "name_en": "Reading"}],
        "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_ar": "محور",
                     "name_en": "Strand"}],
        "competencies": [],
        "standards": [{"code": f"{code[:4].upper()}.G05.01.0{i}", "grade": 5, "band": "4-6",
                       "strand": 1, "number": i, "text_ar": f"نص {i}", "competencies": [],
                       "outcomes": []} for i in (1, 2, 3)],
        "prerequisites": [],
    }


@dataclass
class FakeDirectory:
    memberships: dict[uuid.UUID, list[Membership]] = field(default_factory=dict)
    classes_: dict[uuid.UUID, SchoolClass] = field(default_factory=dict)
    rosters: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)
    teachers: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)
    children: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)
    people: dict[uuid.UUID, str] = field(default_factory=dict)

    def memberships_for(self, person_id: uuid.UUID) -> Sequence[Membership]:
        return self.memberships.get(person_id, [])

    def organisation(self, organisation_id: uuid.UUID) -> Organisation | None:
        return Organisation(organisation_id, "Test school", None, "national",
                            SchoolType.PRIVATE, False)

    def classes(self, organisation_id: uuid.UUID) -> Sequence[SchoolClass]:
        return [c for c in self.classes_.values() if c.organisation_id == organisation_id]

    def school_class(self, class_id: uuid.UUID) -> SchoolClass | None:
        return self.classes_.get(class_id)

    def scope_chain(self, class_id: uuid.UUID) -> ScopeChain:
        c = self.classes_[class_id]
        return ScopeChain(nation=NATION, school=c.organisation_id, klass=class_id)

    def school_chain(self, organisation_id: uuid.UUID) -> ScopeChain:
        return ScopeChain(nation=NATION, school=organisation_id)

    def pupils_in(self, class_id: uuid.UUID) -> Sequence[uuid.UUID]:
        return self.rosters.get(class_id, [])

    def teachers_of(self, class_id: uuid.UUID) -> Sequence[uuid.UUID]:
        return self.teachers.get(class_id, [])

    def children_of(self, parent_id: uuid.UUID) -> Sequence[uuid.UUID]:
        return self.children.get(parent_id, [])

    def names(self, person_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
        return {p: self.people.get(p, "") for p in person_ids}


@dataclass
class FakeStore:
    values: dict[tuple[str, Level], Value] = field(default_factory=dict)

    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]:
        return [SettingRecord(lvl, sid, value=self.values[(key, lvl)])
                for lvl, sid in chain.ids().items() if (key, lvl) in self.values]

    def write(self, key: str, level: Level, scope_id: uuid.UUID, value: Value | None, *,
              locked: bool, actor_id: uuid.UUID, reason: str | None = None) -> SettingChange:
        raise NotImplementedError

    def history(self, key: str, level: Level, scope_id: uuid.UUID) -> Sequence[SettingChange]:
        return []


@dataclass
class World:
    loop: LearningLoopService
    rep: ReportsService
    dirs: FakeDirectory
    store: FakeStore
    authority: uuid.UUID
    leader: uuid.UUID
    admin: uuid.UUID
    welfare: uuid.UUID
    t_a: uuid.UUID
    t_b: uuid.UUID
    parent: uuid.UUID
    pupils: dict[uuid.UUID, list[uuid.UUID]]
    standards: list[uuid.UUID]
    set_key: str


def _user(db: Session, tag: str) -> uuid.UUID:
    u = User(email=f"rep-{uuid.uuid4().hex[:8]}-{tag}@example.test", role="student")
    db.add(u)
    db.flush()
    return u.id


def _item(db: Session, tag: str) -> uuid.UUID:
    qid = f"QA-AR-T-{uuid.uuid4().hex[:10]}"
    db.add(Question(id=qid, exam_code="qa-arabic", section="ar_reading", domain="reading",
                    skill_id="T.G05"))
    db.flush()
    qv = QuestionVersion(
        question_id=qid, version=1, status="published", tier="drill", provenance="placeholder",
        answer_type="multiple_choice", difficulty=3, difficulty_basis="author",
        content={"stem": f"[TEST] {tag}", "options": ["A", "B", "C", "D"], "correct_answer": "A",
                 "explanation": "[TEST]", "hints": ["[TEST] hint"]},
        content_hash=uuid.uuid4().hex, published_at=S1 - timedelta(days=30))
    db.add(qv)
    db.flush()
    return qv.id


def _build(session: Session, monkeypatch: pytest.MonkeyPatch, *, official: bool) -> World:
    monkeypatch.setitem(bands.PROFILES, OFFICIAL.key, OFFICIAL)
    prov = "official" if official else "placeholder"
    code = f"t{uuid.uuid4().hex[:6]}-{prov}"
    import_data(session, _framework(code, prov), "reports-test")
    stds = list(session.scalars(select(sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == code).order_by(sm.Standard.code)))
    std_svc = SqlStandardsService(session)
    names = ["authority", "leader", "admin", "welfare", "t_a", "t_b", "parent"]
    ids = {n: _user(session, n) for n in names}
    dirs = FakeDirectory()
    dirs.people = {ids["t_a"]: "Teacher Zaid", ids["t_b"]: "Teacher Amal"}
    pupils: dict[uuid.UUID, list[uuid.UUID]] = {}
    for cid, cname, teacher in ((C5A, "5A", ids["t_a"]), (C5B, "5B", ids["t_b"])):
        dirs.classes_[cid] = SchoolClass(cid, SCHOOL, cname, 5)
        pupils[cid] = [_user(session, f"{cname}-{i}") for i in range(8)]
        dirs.rosters[cid] = pupils[cid]
        dirs.teachers[cid] = [teacher]
        dirs.memberships[teacher] = [Membership(teacher, SCHOOL, Role.TEACHER, Level.CLASS, cid)]
        for i, p in enumerate(pupils[cid]):
            dirs.people[p] = f"{cname} pupil {i}"
    dirs.memberships[ids["authority"]] = [Membership(ids["authority"], NATION,
                                                     Role.AUTHORITY_ADMIN, Level.NATION, NATION)]
    for role, who in ((Role.SCHOOL_LEADER, "leader"), (Role.SCHOOL_ADMIN, "admin"),
                      (Role.WELFARE_TEAM, "welfare")):
        dirs.memberships[ids[who]] = [Membership(ids[who], SCHOOL, role, Level.SCHOOL, SCHOOL)]
    dirs.memberships[ids["parent"]] = [Membership(ids["parent"], SCHOOL, Role.PARENT,
                                                  Level.SCHOOL, SCHOOL)]
    dirs.children[ids["parent"]] = [pupils[C5A][0]]
    pool = {s: [_item(session, f"s{i}-{j}") for j in range(6)] for i, s in enumerate(stds)}
    practice = {s: [_item(session, f"p{i}-{j}") for j in range(4)] for i, s in enumerate(stds)}
    for links in (pool, practice):
        for sid, qs in links.items():
            for q in qs:
                std_svc.link_item(q, [sid])
    store = FakeStore()
    loop = LearningLoopService(session, dirs, store, StandardsItems(std_svc))  # type: ignore[arg-type]
    set_key = f"rep-{code}"
    loop.build_forms(set_key, "arabic", 5, None, pool, {}, 3,
                     Provenance.OFFICIAL if official else Provenance.PLACEHOLDER)
    rep = ReportsService(session, dirs, store, SqlStandards(std_svc))
    loop.periods_for(ids["t_a"], C5A, 2026)  # generated: two semesters
    return World(loop, rep, dirs, store, ids["authority"], ids["leader"], ids["admin"],
                 ids["welfare"], ids["t_a"], ids["t_b"], ids["parent"], pupils, stds, set_key)


@pytest.fixture
def world(session: Session, monkeypatch: pytest.MonkeyPatch) -> World:
    return _build(session, monkeypatch, official=True)


def _window(w: World, opens: datetime, key: str, profile: str = OFFICIAL.key) -> uuid.UUID:
    win = w.loop.create_window(
        w.authority, level=Level.NATION, scope_id=NATION, kind=WindowKind.DIAGNOSTIC,
        subject="arabic", grade=5, opens_at=opens, closes_at=opens + timedelta(days=14),
        supervised=True, locked=True, form_set_key=w.set_key, client_key=key,
        measurement_profile=profile)
    return win.id


def _sit(w: World, pupil: uuid.UUID, assignment: uuid.UUID, right: int, now: datetime) -> Sitting:
    s = w.loop.start(pupil, assignment, now)
    for i, it in enumerate(s.items):
        w.loop.answer(pupil, s.id, uuid.UUID(it["q"]), "A" if i < right else "C", revision=1,
                      now=now + timedelta(minutes=1), time_ms=30_000 + 1000 * i)
    return w.loop.submit(pupil, s.id, now + timedelta(minutes=20))


def _semester(w: World, opens: datetime, key: str, gain: int = 0) -> list[Sitting]:
    win = _window(w, opens, key)
    out = []
    for cid, pupils in w.pupils.items():
        a = w.loop.assign_check(w.t_a if cid == C5A else w.t_b, cid, win, opens_at=None,
                                closes_at=None, client_key=key, now=opens)
        for i, p in enumerate(pupils):
            out.append(_sit(w, p, a.id, right=min(9, 1 + i + gain), now=opens + timedelta(hours=1)))
    return out


def test_two_semesters_produce_every_report_and_totals_reconcile(world: World,
                                                                 session: Session) -> None:
    w = world
    s1 = _semester(w, S1, "s1")
    # Integrity cases in semester 1: an unsupervised school window, and a retake.
    own = w.loop.create_window(
        w.admin, level=Level.SCHOOL, scope_id=SCHOOL, kind=WindowKind.DIAGNOSTIC,
        subject="arabic", grade=5, opens_at=S1 + timedelta(days=1),
        closes_at=S1 + timedelta(days=3), supervised=False, locked=False,
        form_set_key=w.set_key, client_key="own", measurement_profile=OFFICIAL.key)
    oa = w.loop.assign_check(w.t_a, C5A, own.id, opens_at=None, closes_at=None,
                             client_key="own", now=S1)
    _sit(w, w.pupils[C5A][1], oa.id, right=9, now=S1 + timedelta(days=1, hours=1))
    again = w.loop.assign_check(w.t_a, C5A, _window(w, S1, "s1"), opens_at=None, closes_at=None,
                                client_key="again", now=S1)
    _sit(w, w.pupils[C5A][0], again.id, right=9, now=S1 + timedelta(hours=3))

    with pytest.raises(Refused, match="ended"):
        w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026, period_seq=1,
                            client_key="snap-s1", now=S1 + timedelta(days=30))
    snap1 = w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                                period_seq=1, client_key="snap-s1", now=AFTER_S1)
    assert w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                               period_seq=1, client_key="snap-s1", now=AFTER_S1).id == snap1.id
    integ = snap1.integrity
    assert integ["unsupervised_sittings"] == 1 and integ["retakes"] == 1
    assert integ["median_time_per_item_ms"] is not None
    assert snap1.evidence == "reported" and snap1.profile_keys == [OFFICIAL.key]
    assert snap1.settings_fingerprint and not snap1.locally_configured

    # Totals reconcile with the raw WS4 results of the sittings the snapshot used: the first
    # sitting of each pupil in the national window.
    used = [s.id for s in s1]
    raw = session.execute(select(func.sum(Attainment.n), func.sum(Attainment.correct))
                          .where(Attainment.sitting_id.in_(used))).one()
    school = session.scalar(select(SnapshotCell).where(
        SnapshotCell.snapshot_id == snap1.id, SnapshotCell.level == "school",
        SnapshotCell.tier_scope == "reported"))
    assert school is not None and (school.answers, school.correct) == tuple(raw)
    assert (school.roster, school.sat, school.pupils_with_result) == (16, 16, 16)
    frozen = session.execute(select(func.sum(SnapshotPupil.n), func.sum(SnapshotPupil.correct))
                             .where(SnapshotPupil.snapshot_id == snap1.id)).one()
    assert tuple(frozen) == tuple(raw)
    class_sum = session.execute(select(func.sum(SnapshotCell.answers)).where(
        SnapshotCell.snapshot_id == snap1.id, SnapshotCell.level == "class",
        SnapshotCell.tier_scope == "reported", SnapshotCell.standard_id.is_(None))).scalar()
    assert class_sum == raw[0]
    # National cells hold the locked national check-in only, as aggregates.
    nat = session.scalar(select(SnapshotCell).where(
        SnapshotCell.snapshot_id == snap1.id, SnapshotCell.level == "school",
        SnapshotCell.tier_scope == "national"))
    assert nat is not None and nat.answers == raw[0]

    # Semester 2: everyone does better. One sitting is excluded by the school.
    s2 = _semester(w, S2, "s2", gain=3)
    w.rep.exclude(w.leader, s2[3].id, "absent_or_ill", AFTER_S2)
    with pytest.raises(Forbidden):
        w.rep.exclude(w.t_a, s2[4].id, "other", AFTER_S2)
    snap2 = w.rep.take_snapshot(w.admin, SCHOOL, subject="arabic", school_year=2026,
                                period_seq=2, client_key="snap-s2", now=AFTER_S2)
    assert snap2.integrity["excluded_by_school"] == {"absent_or_ill": 1}

    # Leader summary: both periods, coverage, progress with the adjustment.
    summary = w.rep.leader_summary(w.leader, SCHOOL, "arabic", 2026)
    assert [p["period"]["seq"] for p in summary["periods"]] == [1, 2]
    p2 = summary["periods"][1]
    assert p2["school"]["sat"] == 15
    assert p2["grades"][0]["coverage"] == {"standards_with_results": 3, "standards_in_grade": 3}
    prog = p2["progress"]
    assert prog["matched_pupils"] == 15 and prog["mean_gain"] > 0
    assert prog["range"][0] is not None and "adjusted_gain_for_those_below" in prog

    # Teacher's class report: their class only, below-minimum list by name, never ranked.
    rep_a = w.rep.class_report(w.t_a, C5A, snap2.id, AFTER_S2)
    assert rep_a["whole_class"]["roster"] == 8
    names = [b["name"] for b in rep_a["below_minimum"]]
    assert names == sorted(names)
    with pytest.raises(Forbidden):
        w.rep.class_report(w.t_a, C5B, snap2.id, AFTER_S2)

    # Evidence pack: CSV and print page from a reported snapshot.
    pack = w.rep.evidence_pack(w.t_a, C5A, snap2.id, AFTER_S2)
    page = exports.pack_html(pack)
    assert "5A" in page and 'dir="rtl"' in page and "pupil 0" not in page  # no names
    rows = w.rep.evidence_pack_rows(w.t_a, C5A, snap2.id, AFTER_S2)
    csv_text = exports.pack_csv(rows, pack)
    assert len(rows) == session.scalar(select(func.count()).select_from(SnapshotPupil).where(
        SnapshotPupil.snapshot_id == snap2.id, SnapshotPupil.class_id == C5A))
    assert snap2.settings_fingerprint in csv_text

    # Readiness view and self-review pack, labelled unofficial, no judgement written by Rasikh.
    ready = w.rep.readiness_view(w.leader, SCHOOL, 2026)
    assert "Unofficial" in ready["label_en"] and ready["criterion"] == "3.2"
    subj = {s["code"]: s for s in ready["subjects"]}
    assert len(subj["arabic"]["periods"]) == 2 and subj["islamic"]["in_rasikh"] is False
    pack_sr = w.rep.self_review_pack(w.leader, SCHOOL, 2026)
    crit = {c["code"]: c for d in pack_sr["domains"] for c in d["criteria"]}
    assert crit["3.2"]["rasikh_evidence"] and crit["3.2"]["judgement"] == ""
    assert crit["1.1"]["no_rasikh_evidence"]
    note = w.rep.save_self_review(w.leader, SCHOOL, 2026, "3.2", judgement="Mostly secure.",
                                  actions="Grade 5 reading catch-up.", revision=0,
                                  now=AFTER_S2)
    assert note.revision == 1
    with pytest.raises(Refused, match="someone else"):
        w.rep.save_self_review(w.leader, SCHOOL, 2026, "3.2", judgement="x", actions="y",
                               revision=0, now=AFTER_S2)

    # Parent report: own child only, in the school's languages, never a rank.
    child = w.pupils[C5A][0]
    pr = w.rep.parent_report(w.parent, child, snap2.id)
    assert pr["languages"] == ["ar", "en"] and pr["standards"]
    assert not {"rank", "percentile", "position"} & set(pr)
    with pytest.raises(Forbidden):
        w.rep.parent_report(w.parent, w.pupils[C5A][1], snap2.id)
    w.store.values[("reports.parent_report_languages", Level.SCHOOL)] = "ar"
    html = exports.parent_html(w.rep.parent_report(w.parent, child, snap2.id))
    assert 'dir="rtl"' in html and "Report for parents" not in html


def test_teacher_results_are_off_by_default_then_teacher_first_and_never_ranked(
        world: World) -> None:
    w = world
    _semester(w, S1, "s1")
    snap = w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                               period_seq=1, client_key="snap", now=AFTER_S1)
    with pytest.raises(Refused, match="off"):
        w.rep.teacher_results(w.leader, SCHOOL, snap.id, AFTER_S1)
    w.store.values[("reports.leaders_see_teacher_results", Level.SCHOOL)] = True
    w.store.values[("reports.teacher_results_min_pupils", Level.SCHOOL)] = 5
    with pytest.raises(Forbidden):
        w.rep.teacher_results(w.t_a, SCHOOL, snap.id, AFTER_S1)
    first = w.rep.teacher_results(w.leader, SCHOOL, snap.id, AFTER_S1)
    assert {t["status"] for t in first["teachers"]} == {"waiting_for_teacher"}
    w.rep.class_report(w.t_b, C5B, snap.id, AFTER_S1)  # teacher B sees their pack first
    later = w.rep.teacher_results(w.leader, SCHOOL, snap.id, AFTER_S1)
    by = {t["name"]: t for t in later["teachers"]}
    assert by["Teacher Amal"]["status"] == "shown" and by["Teacher Zaid"]["status"] == \
        "waiting_for_teacher"
    assert [t["name"] for t in later["teachers"]] == ["Teacher Amal", "Teacher Zaid"]
    assert not any("rank" in k for t in later["teachers"] for k in t)
    week = w.rep.teacher_results(w.leader, SCHOOL, snap.id, AFTER_S1 + timedelta(days=8))
    assert {t["status"] for t in week["teachers"]} == {"shown"}
    w.store.values[("reports.teacher_results_min_pupils", Level.SCHOOL)] = 10
    few = w.rep.teacher_results(w.leader, SCHOOL, snap.id, AFTER_S1 + timedelta(days=8))
    assert {t["status"] for t in few["teachers"]} == {"too_few_pupils"}


def test_authority_roles_see_no_pupil_level_report(world: World) -> None:
    w = world
    _semester(w, S1, "s1")
    snap = w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                               period_seq=1, client_key="snap", now=AFTER_S1)
    for call in (lambda: w.rep.leader_summary(w.authority, SCHOOL, "arabic", 2026),
                 lambda: w.rep.class_report(w.authority, C5A, snap.id, AFTER_S1),
                 lambda: w.rep.welfare_view(w.authority, SCHOOL, AFTER_S1),
                 lambda: w.rep.self_review_pack(w.authority, SCHOOL, 2026),
                 lambda: w.rep.take_snapshot(w.authority, SCHOOL, subject="arabic",
                                             school_year=2026, period_seq=1, client_key="x",
                                             now=AFTER_S1),
                 lambda: w.rep.parent_report(w.authority, w.pupils[C5A][0], snap.id)):
        with pytest.raises(Forbidden):
            call()
    with pytest.raises(Forbidden):  # a teacher is not a leader
        w.rep.leader_summary(w.t_a, SCHOOL, "arabic", 2026)


def test_placeholder_data_never_reaches_a_report_or_export(session: Session,
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    w = _build(session, monkeypatch, official=False)
    win = _window(w, S1, "s1", profile="placeholder-8-v1")
    a = w.loop.assign_check(w.t_a, C5A, win, opens_at=None, closes_at=None, client_key="s1",
                            now=S1)
    for i, p in enumerate(w.pupils[C5A]):
        _sit(w, p, a.id, right=i + 1, now=S1 + timedelta(hours=1))
    snap = w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                               period_seq=1, client_key="snap", now=AFTER_S1)
    assert session.scalar(select(func.count()).select_from(SnapshotPupil).where(
        SnapshotPupil.snapshot_id == snap.id)) == 0
    assert snap.integrity["placeholder_rows_left_out"] > 0
    # A preview shows the shape of the reports for demos, labelled, and is never exported.
    prev = w.rep.take_snapshot(w.leader, SCHOOL, subject="arabic", school_year=2026,
                               period_seq=1, client_key="preview", now=S1 + timedelta(days=2),
                               preview=True)
    report = w.rep.class_report(w.t_a, C5A, prev.id, AFTER_S1)
    assert report["placeholder_note"] and report["by_standard"]
    with pytest.raises(PlaceholderInEvidence):
        w.rep.evidence_pack(w.t_a, C5A, prev.id, AFTER_S1)
    with pytest.raises(PlaceholderInEvidence):
        w.rep.evidence_pack_rows(w.t_a, C5A, prev.id, AFTER_S1)
    with pytest.raises(Refused, match="placeholder"):
        w.rep.parent_report(w.parent, w.pupils[C5A][0], prev.id)
    # Reports skip previews unless asked; previews never count as an earlier period.
    assert w.rep.leader_summary(w.leader, SCHOOL, "arabic", 2026)["periods"][0]["evidence"] \
        == "reported"


def test_support_plans_follow_tiers_and_the_welfare_view_stays_in_school(
        world: World, session: Session) -> None:
    w = world
    p, q = w.pupils[C5A][0], w.pupils[C5A][1]
    now = S1 + timedelta(days=10)
    plan = w.rep.open_plan(w.t_a, C5A, p, subject="arabic", level=1, standard_ids=w.standards[:1],
                           actions="Small group reading twice a week.",
                           review_on=date(2026, 10, 15), client_key="p1", now=now)
    assert w.rep.open_plan(w.t_a, C5A, p, subject="arabic", level=1, standard_ids=[],
                           actions="again", review_on=date(2026, 10, 15), client_key="p1",
                           now=now).id == plan.id
    with pytest.raises(Forbidden):
        w.rep.open_plan(w.t_a, C5A, q, subject="arabic", level=2, standard_ids=[],
                        actions="Individual plan.", review_on=date(2026, 10, 15),
                        client_key="p2", now=now)
    with pytest.raises(Forbidden):
        w.rep.change_level(w.t_a, plan.id, 2, now)
    w.rep.change_level(w.welfare, plan.id, 2, now)
    assert w.rep.plans_for_class(w.t_a, C5A)[0]["awaiting_parent_agreement"] is True
    w.rep.record_parent_agreement(w.welfare, plan.id, date(2026, 9, 20), now)
    with pytest.raises(Forbidden):
        w.rep.plans_for_class(w.t_b, C5A)
    kinds = [e["kind"] for e in w.rep.plan_history(w.welfare, plan.id)]
    assert kinds == ["opened", "level_changed", "parent_agreed"]
    with pytest.raises(Forbidden):
        w.rep.plan_history(w.t_a, plan.id)
    # Practice for one pupil: they are not listed as having stopped practising.
    pa = w.loop.assign_practice(w.t_a, C5A, w.standards[:1], opens_at=now - timedelta(days=1),
                                closes_at=now + timedelta(days=7), client_key="pr", now=now)
    w.loop.start(q, pa.id, now, client_key="ps")
    view = w.rep.welfare_view(w.welfare, SCHOOL, now + timedelta(days=1))
    assert [x["pupil_id"] for x in view["individual_plans"]] == [str(p)]
    quiet = {x["pupil_id"] for x in view["no_recent_practice"]}
    assert str(q) not in quiet and str(p) in quiet
    assert view["wellbeing_checkin"]["enabled"] is False
    later = w.rep.welfare_view(w.leader, SCHOOL, datetime(2026, 10, 16, 6, tzinfo=UTC))
    assert [x["pupil_id"] for x in later["reviews_due"]] == [str(p)]
    with pytest.raises(Forbidden):
        w.rep.welfare_view(w.t_a, SCHOOL, now)
    w.rep.close_plan(w.welfare, plan.id, "met", now)
    assert session.scalar(select(func.count()).select_from(SupportEvent).where(
        SupportEvent.plan_id == plan.id)) == 4
