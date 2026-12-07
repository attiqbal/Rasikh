"""WS4 learning loop against the database: real WS2 standards and item links, with in-memory
stand-ins for WS3's directory and settings store (until WS3 lands).

Done when (execution plan): a generated class can take the diagnostic in a window and results are
stored per standard with the method version. Items and standards here are generated placeholders.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.learning_loop import periods
from app.modules.learning_loop.models import (
    Answer,
    AnswerDetail,
    Attainment,
    FocusStandard,
    FormItem,
    Sitting,
    TrackChange,
)
from app.modules.learning_loop.ports import StandardsItems
from app.modules.learning_loop.service import (
    Forbidden,
    LearningLoopService,
    NotFound,
    Refused,
    SessionEnded,
)
from app.modules.learning_loop.tracks import Track
from app.modules.learning_loop.windows import WindowKind
from app.modules.policy.registry import Value
from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain, SettingChange
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.schools.service import SchoolClass
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level

T0 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday
NATION, SCHOOL, OTHER_SCHOOL, CLASS = (uuid.uuid4() for _ in range(4))
STANDARDS: list[uuid.UUID] = []  # filled per test by the `world` fixture (real standard rows)

# A placeholder framework with three grade 5 standards (fake text), imported through WS2.
FRAMEWORK = {
    "provenance": "placeholder",
    "framework": {"code": "test-loop-placeholder", "subject": "arabic",
                  "title_ar": "إطار تجريبي (نص وهمي)", "title_en": "Loop test framework",
                  "version": "0", "track": "native"},
    "domains": [{"code": "reading", "name_ar": "القراءة", "name_en": "Reading"}],
    "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_ar": "محور",
                 "name_en": "Strand"}],
    "competencies": [],
    "standards": [{"code": f"TL.G05.01.0{i}", "grade": 5, "band": "4-6", "strand": 1,
                   "number": i, "text_ar": f"نص وهمي {i}", "competencies": [], "outcomes": []}
                  for i in (1, 2, 3)],
    "prerequisites": [],
}


@dataclass
class FakeDirectory:
    memberships: dict[uuid.UUID, list[Membership]] = field(default_factory=dict)
    classes: dict[uuid.UUID, SchoolClass] = field(default_factory=dict)
    rosters: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)

    def memberships_for(self, person_id: uuid.UUID) -> Sequence[Membership]:
        return self.memberships.get(person_id, [])

    def school_class(self, class_id: uuid.UUID) -> SchoolClass | None:
        return self.classes.get(class_id)

    def scope_chain(self, class_id: uuid.UUID) -> ScopeChain:
        c = self.classes[class_id]
        return ScopeChain(nation=NATION, school=c.organisation_id, klass=class_id)

    def pupils_in(self, class_id: uuid.UUID) -> Sequence[uuid.UUID]:
        return self.rosters.get(class_id, [])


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
    svc: LearningLoopService
    dirs: FakeDirectory
    store: FakeStore
    authority: uuid.UUID
    teacher: uuid.UUID
    admin: uuid.UUID
    pupils: list[uuid.UUID]
    pool: dict[uuid.UUID, list[uuid.UUID]]
    anchors: dict[uuid.UUID, list[uuid.UUID]]
    practice: dict[uuid.UUID, list[uuid.UUID]]


def _user(db: Session, n: int) -> uuid.UUID:
    u = User(email=f"loop-{uuid.uuid4().hex[:8]}-{n}@example.test", role="student")
    db.add(u)
    db.flush()
    return u.id


def _item(db: Session, tag: str) -> uuid.UUID:
    qid = f"QA-AR-PH-{uuid.uuid4().hex[:10]}"
    # Fixture only: WS2 widens the question section list for Arabic.
    db.add(Question(id=qid, exam_code="qa-arabic", section="ar_reading",
                    domain="reading", skill_id="TL.G05"))
    db.flush()
    qv = QuestionVersion(
        question_id=qid, version=1, status="published", tier="drill", provenance="placeholder",
        answer_type="multiple_choice", difficulty=3, difficulty_basis="author",
        content={"stem": f"[PLACEHOLDER] {tag}", "options": ["A", "B", "C", "D"],
                 "correct_answer": "A", "explanation": "[PLACEHOLDER]",
                 "hints": ["[PLACEHOLDER] hint 1", "[PLACEHOLDER] hint 2"]},
        content_hash=uuid.uuid4().hex, published_at=T0 - timedelta(days=30))
    db.add(qv)
    db.flush()
    return qv.id


@pytest.fixture
def world(session: Session) -> World:
    authority, teacher, admin, outsider = (_user(session, i) for i in range(4))
    pupils = [_user(session, 10 + i) for i in range(6)]
    import_data(session, FRAMEWORK, "loop-test")
    STANDARDS[:] = list(session.scalars(select(sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == "test-loop-placeholder").order_by(sm.Standard.code)))
    standards = SqlStandardsService(session)
    dirs = FakeDirectory()
    dirs.classes[CLASS] = SchoolClass(CLASS, SCHOOL, "5A", 5)
    dirs.rosters[CLASS] = pupils
    dirs.memberships[authority] = [Membership(authority, NATION, Role.AUTHORITY_ADMIN,
                                              Level.NATION, NATION)]
    dirs.memberships[teacher] = [Membership(teacher, SCHOOL, Role.TEACHER, Level.CLASS, CLASS)]
    dirs.memberships[admin] = [Membership(admin, SCHOOL, Role.SCHOOL_ADMIN, Level.SCHOOL, SCHOOL)]
    dirs.memberships[outsider] = [Membership(outsider, OTHER_SCHOOL, Role.TEACHER, Level.SCHOOL,
                                             OTHER_SCHOOL)]
    pool = {s: [_item(session, f"s{i} item {j}") for j in range(6)]
            for i, s in enumerate(STANDARDS)}
    anchors = {STANDARDS[0]: [_item(session, "anchor 0")],
               STANDARDS[1]: [_item(session, "anchor 1")]}
    practice = {s: [_item(session, f"practice {i}-{j}") for j in range(6)]
                for i, s in enumerate(STANDARDS)}
    # Every item is linked to its standard, anchors and check items included: the loop must
    # still keep check items and anchors out of practice.
    for links in (pool, anchors, practice):
        for sid, qs in links.items():
            for q in qs:
                standards.link_item(q, [sid])
    store = FakeStore()
    svc = LearningLoopService(session, dirs, store, StandardsItems(standards))
    return World(svc, dirs, store, authority, teacher, admin, pupils, pool, anchors, practice)


def _diagnostic(w: World, locked: bool = True, key: str = "diag-s1") -> uuid.UUID:
    for s, qs in w.anchors.items():
        for q in qs:
            w.svc.add_anchor(w.authority, Level.NATION, NATION, q, s, "arabic", 5,
                             Provenance.PLACEHOLDER)
    w.svc.build_forms("qa-arabic-g5-diag-ph1", "arabic", 5, None, w.pool,
                      w.svc.anchors_for(ScopeChain(nation=NATION), "arabic", 5), 3,
                      Provenance.PLACEHOLDER)
    win = w.svc.create_window(
        w.authority, level=Level.NATION, scope_id=NATION, kind=WindowKind.DIAGNOSTIC,
        subject="arabic", grade=5, opens_at=T0, closes_at=T0 + timedelta(days=14),
        supervised=True, locked=locked, form_set_key="qa-arabic-g5-diag-ph1", client_key=key)
    return win.id


def _sit(w: World, pupil: uuid.UUID, assignment: uuid.UUID, right: int, now: datetime,
         time_ms: int = 30_000) -> Sitting:
    """The pupil answers the first `right` questions correctly and the rest wrongly."""
    s = w.svc.start(pupil, assignment, now)
    for i, it in enumerate(s.items):
        w.svc.answer(pupil, s.id, uuid.UUID(it["q"]), "A" if i < right else "C", revision=1,
                     now=now + timedelta(minutes=1), time_ms=time_ms)
    return w.svc.submit(pupil, s.id, now + timedelta(minutes=20))


def test_a_generated_class_takes_the_diagnostic_and_results_are_stored_per_standard(
        world: World, session: Session) -> None:
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    for i, p in enumerate(w.pupils):
        s = _sit(w, p, a.id, right=2 + i, now=T0 + timedelta(hours=1))
        assert s.status == "submitted" and s.tier == "national_check"
        assert len(s.items) == 9 and s.integrity and s.integrity["answered"] == 9
    rows = list(session.scalars(select(Attainment).where(Attainment.window_id == win)))
    assert len(rows) == 6 * 3
    assert {r.method_version for r in rows} == {"attainment-v1"}
    assert {r.profile_key for r in rows} == {"placeholder-8-v1"}
    assert all(r.n == 3 and r.lower is not None and r.upper is not None for r in rows)
    # Placeholder bands and forms: stored, shown, never reportable.
    assert not any(r.reportable for r in rows)
    # Rasikh suggested focus standards for pupils who need them.
    focus = session.scalars(select(FocusStandard).where(FocusStandard.status == "active"))
    assert {f.pupil_id for f in focus} >= {w.pupils[0]}
    pic = w.svc.class_picture(w.teacher, CLASS, win)
    assert pic["sat"] == pic["roster"] == 6 and pic["placeholder_note"]
    assert pic["reportable"] is False and w.pupils[0].hex in "".join(pic["needs_recheck"]).replace(
        "-", "")
    assert all(sum(v.values()) == 6 for v in pic["bands_by_standard"].values())


def test_check_answers_are_hidden_until_results_and_saves_are_idempotent(world: World,
                                                                         session: Session) -> None:
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    p = w.pupils[0]
    now = T0 + timedelta(hours=1)
    s = w.svc.start(p, a.id, now)
    assert w.svc.start(p, a.id, now).id == s.id  # one sitting per pupil per check
    view = w.svc.view(p, s.id)
    assert all("correct_answer" not in q for q in view["questions"])
    q = uuid.UUID(s.items[0]["q"])
    saved = w.svc.answer(p, s.id, q, "C", revision=1, now=now, time_ms=20_000)
    assert saved.is_correct is None and saved.feedback is None
    w.svc.answer(p, s.id, q, "A", revision=2, now=now, time_ms=5_000)
    w.svc.answer(p, s.id, q, "B", revision=2, now=now)  # same revision again: ignored
    w.svc.answer(p, s.id, q, "D", revision=1, now=now)  # stale: ignored
    ans = session.scalar(select(Answer).where(Answer.sitting_id == s.id))
    assert ans is not None and (ans.answer, ans.revision, ans.wrong_to_right) == ("A", 2, 1)
    detail = session.scalar(select(AnswerDetail).where(AnswerDetail.answer_id == ans.id))
    assert detail is not None and detail.time_ms == 25_000
    with pytest.raises(Refused):
        w.svc.results(p, s.id)
    with pytest.raises(Refused, match="practice"):
        w.svc.hint(p, s.id, q, now)
    w.svc.submit(p, s.id, now + timedelta(minutes=5))
    first = w.svc.results(p, s.id)
    w.svc.submit(p, s.id, now + timedelta(minutes=6))  # idempotent
    assert w.svc.results(p, s.id) == first
    assert all(r["placeholder_note"] for r in first["standards"])


def test_server_clock_decides_window_and_close(world: World, session: Session) -> None:
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    with pytest.raises(Refused, match="not open"):
        w.svc.start(w.pupils[0], a.id, T0 - timedelta(minutes=1))
    s = w.svc.start(w.pupils[0], a.id, T0 + timedelta(days=13))
    late = T0 + timedelta(days=14)
    with pytest.raises(Refused, match="closed"):
        w.svc.answer(w.pupils[0], s.id, uuid.UUID(s.items[0]["q"]), "A", revision=1, now=late)
    assert w.svc.close_expired(late) == 1
    session.refresh(s)
    assert s.status == "closed"
    # Unanswered items count as not correct.
    rows = list(session.scalars(select(Attainment).where(Attainment.sitting_id == s.id)))
    assert rows and all(r.correct == 0 for r in rows)


def test_locked_authority_window_cannot_be_moved_by_the_school(world: World) -> None:
    w = world
    win = _diagnostic(w, locked=True)
    with pytest.raises(Refused, match="locked"):
        w.svc.assign_check(w.teacher, CLASS, win, opens_at=T0 + timedelta(days=1),
                           closes_at=T0 + timedelta(days=2), client_key="x", now=T0)
    with pytest.raises(Forbidden):
        w.svc.delete_window(w.admin, win, Level.NATION, NATION, T0 - timedelta(days=1))
    with pytest.raises(Refused, match="locked"):
        w.svc.delete_window(w.admin, win, Level.SCHOOL, SCHOOL, T0 - timedelta(days=1))
    w.svc.delete_window(w.authority, win, Level.NATION, NATION, T0 - timedelta(days=1))
    with pytest.raises(NotFound):
        w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="y", now=T0)


def test_school_window_is_school_evidence_and_only_admins_create_it(world: World) -> None:
    w = world
    _diagnostic(w)
    with pytest.raises(Forbidden):
        w.svc.create_window(w.teacher, level=Level.SCHOOL, scope_id=SCHOOL,
                            kind=WindowKind.DIAGNOSTIC, subject="arabic", grade=5, opens_at=T0,
                            closes_at=T0 + timedelta(days=3), supervised=True, locked=False,
                            form_set_key="qa-arabic-g5-diag-ph1", client_key="s")
    win = w.svc.create_window(w.admin, level=Level.SCHOOL, scope_id=SCHOOL,
                              kind=WindowKind.DIAGNOSTIC, subject="arabic", grade=5, opens_at=T0,
                              closes_at=T0 + timedelta(days=3), supervised=True, locked=False,
                              form_set_key="qa-arabic-g5-diag-ph1", client_key="s")
    a = w.svc.assign_check(w.teacher, CLASS, win.id, opens_at=T0 + timedelta(hours=1),
                           closes_at=T0 + timedelta(hours=3), client_key="own", now=T0)
    s = w.svc.start(w.pupils[0], a.id, T0 + timedelta(hours=2))
    assert s.tier == "school_check"


def test_anchor_items_are_on_both_forms_and_never_in_practice(world: World,
                                                             session: Session) -> None:
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    seen_forms = set()
    anchors = {str(q) for qs in w.anchors.values() for q in qs}
    for p in w.pupils:
        s = w.svc.start(p, a.id, T0 + timedelta(hours=1))
        seen_forms.add(s.form_id)
        assert anchors <= {it["q"] for it in s.items}
    assert len(seen_forms) == 2  # the class sat both parallel forms
    with pytest.raises(Refused):
        w.svc.add_anchor(w.admin, Level.SCHOOL, SCHOOL, uuid.uuid4(), STANDARDS[0], "arabic", 5,
                         Provenance.PLACEHOLDER)
    pa = w.svc.assign_practice(w.teacher, CLASS, [STANDARDS[0]], opens_at=T0,
                               closes_at=T0 + timedelta(days=7), client_key="p1", now=T0)
    ps = w.svc.start(w.pupils[0], pa.id, T0 + timedelta(hours=2), client_key="ps1")
    check_items = {str(q) for q in session.scalars(select(FormItem.question_version_id))}
    assert ps.items and not (anchors | check_items) & {it["q"] for it in ps.items}


def test_practice_gives_feedback_hints_and_is_never_evidence(world: World,
                                                             session: Session) -> None:
    w = world
    pa = w.svc.assign_practice(w.teacher, CLASS, [STANDARDS[1]], opens_at=T0,
                               closes_at=T0 + timedelta(days=7), client_key="p1", now=T0)
    p = w.pupils[1]
    now = T0 + timedelta(hours=1)
    s = w.svc.start(p, pa.id, now, client_key="ps1")
    assert s.tier == "practice" and w.svc.view(p, s.id)["ask_confidence"] is True
    q = uuid.UUID(s.items[0]["q"])
    h1 = w.svc.hint(p, s.id, q, now)
    w.svc.hint(p, s.id, q, now)
    assert h1["hint"] and w.svc.hint(p, s.id, q, now)["hint"] is None
    saved = w.svc.answer(p, s.id, q, "B", revision=1, now=now, time_ms=1_000,
                         confidence="guess")
    assert saved.is_correct is False and saved.feedback and saved.feedback["correct_answer"]
    assert w.svc.answer(p, s.id, q, "B", revision=1, now=now).is_correct is False  # idempotent
    with pytest.raises(Refused, match="already"):
        w.svc.answer(p, s.id, q, "A", revision=2, now=now)
    ans = session.scalar(select(Answer).where(Answer.sitting_id == s.id))
    assert ans is not None
    d = session.scalar(select(AnswerDetail).where(AnswerDetail.answer_id == ans.id))
    assert d is not None and (d.hints_used, d.confidence, d.rapid_guess) == (2, "guess", True)
    w.svc.submit(p, s.id, now + timedelta(minutes=5))
    assert session.scalar(select(Attainment).where(Attainment.sitting_id == s.id)) is None
    # The database itself refuses a reportable practice result.
    session.add(Attainment(organisation_id=SCHOOL, pupil_id=p, sitting_id=s.id,
                           standard_id=STANDARDS[1], tier="practice", reportable=True, n=1,
                           correct=1, excluded=0, below_minimum=False, low_n=True,
                           method_version="x", profile_key="x", settings_fingerprint="x"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_practice_session_cap_ends_the_session_and_asks_for_a_break(world: World) -> None:
    w = world
    w.store.values[("wellbeing.practice_session_cap_minutes", Level.SCHOOL)] = 10
    w.store.values[("loop.session_length_guide_minutes", Level.CLASS)] = 5
    pa = w.svc.assign_practice(w.teacher, CLASS, [STANDARDS[2]], opens_at=T0,
                               closes_at=T0 + timedelta(days=7), client_key="p1", now=T0)
    p = w.pupils[2]
    start = T0 + timedelta(hours=1)
    s = w.svc.start(p, pa.id, start, client_key="a")
    q1, q2 = (uuid.UUID(i["q"]) for i in s.items[:2])
    assert w.svc.answer(p, s.id, q1, "A", revision=1, now=start + timedelta(minutes=9),
                        time_ms=9_000).suggest_break  # past the 5-minute guide
    with pytest.raises(SessionEnded):
        w.svc.answer(p, s.id, q2, "A", revision=1, now=start + timedelta(minutes=10))
    with pytest.raises(SessionEnded, match="break"):
        w.svc.start(p, pa.id, start + timedelta(minutes=12), client_key="b")
    w.svc.start(p, pa.id, start + timedelta(minutes=21), client_key="c")


def test_assignment_notices_wait_for_quiet_hours_to_end(world: World) -> None:
    w = world
    evening = datetime(2026, 9, 6, 18, 0, tzinfo=UTC)  # 21:00 in Doha
    pa = w.svc.assign_practice(w.teacher, CLASS, [STANDARDS[0]], opens_at=evening,
                               closes_at=evening + timedelta(days=2), client_key="p", now=evening)
    assert pa.notify_at == datetime(2026, 9, 7, 4, 0, tzinfo=UTC)  # 07:00 Doha


def test_recheck_uses_the_other_form_on_focus_standards_and_marks_focus_met(
        world: World, session: Session) -> None:
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    weak = w.pupils[0]
    first = _sit(w, weak, a.id, right=0, now=T0 + timedelta(hours=1))
    for p in w.pupils[1:]:
        _sit(w, p, a.id, right=9, now=T0 + timedelta(hours=1))
    re_win = w.svc.create_window(
        w.authority, level=Level.NATION, scope_id=NATION, kind=WindowKind.RECHECK,
        subject="arabic", grade=5, opens_at=T0 + timedelta(days=20),
        closes_at=T0 + timedelta(days=27), supervised=True, locked=True,
        form_set_key="qa-arabic-g5-diag-ph1", client_key="re-s1")
    ra = w.svc.assign_check(w.teacher, CLASS, re_win.id, opens_at=None, closes_at=None,
                            client_key="re", now=T0 + timedelta(days=19))
    assert list(ra.detail["pupils"]) == [str(weak)]  # only the pupil below the minimum
    with pytest.raises(Refused, match="not set for you"):
        w.svc.start(w.pupils[1], ra.id, T0 + timedelta(days=21))
    rs = w.svc.start(weak, ra.id, T0 + timedelta(days=21))
    assert rs.form_id != first.form_id and len(rs.items) <= 12
    for it in rs.items:
        w.svc.answer(weak, rs.id, uuid.UUID(it["q"]), "A", revision=1,
                     now=T0 + timedelta(days=21, minutes=1), time_ms=30_000)
    w.svc.submit(weak, rs.id, T0 + timedelta(days=21, minutes=15))
    statuses = {f.status for f in session.scalars(
        select(FocusStandard).where(FocusStandard.pupil_id == weak))}
    assert "met" in statuses


def test_teacher_decides_focus_and_rasikh_does_not_override(world: World,
                                                            session: Session) -> None:
    w = world
    p = w.pupils[3]
    chosen = w.svc.set_focus(w.teacher, CLASS, p, [STANDARDS[2]], T0)
    assert [f.reason for f in chosen] == ["teacher"]
    assert w.svc.set_focus(w.teacher, CLASS, p, [STANDARDS[2]], T0)[0].id == chosen[0].id
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    _sit(w, p, a.id, right=0, now=T0 + timedelta(hours=1))
    assert [f.standard_id for f in w.svc.my_focus(p, CLASS, "arabic")] == [STANDARDS[2]]


def test_other_schools_and_other_pupils_are_refused(world: World) -> None:
    w = world
    outsider = next(k for k, v in w.dirs.memberships.items()
                    if v[0].organisation_id == OTHER_SCHOOL)
    win = _diagnostic(w)
    with pytest.raises(Forbidden):
        w.svc.assign_check(outsider, CLASS, win, opens_at=None, closes_at=None, client_key="x",
                           now=T0)
    with pytest.raises(Forbidden):
        w.svc.class_picture(outsider, CLASS, win)
    a = w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    s = w.svc.start(w.pupils[0], a.id, T0 + timedelta(hours=1))
    with pytest.raises(NotFound):
        w.svc.view(w.pupils[1], s.id)
    with pytest.raises(Forbidden):
        w.svc.start(outsider, a.id, T0 + timedelta(hours=1))


def test_diagnostic_can_be_switched_off_by_the_school(world: World) -> None:
    w = world
    w.store.values[("loop.start_of_period_diagnostic", Level.SCHOOL)] = False
    win = _diagnostic(w)
    with pytest.raises(Refused, match="switched off"):
        w.svc.assign_check(w.teacher, CLASS, win, opens_at=None, closes_at=None,
                           client_key="d", now=T0)


def test_tracks_record_who_when_and_why(world: World, session: Session) -> None:
    w = world
    p = w.pupils[4]
    t = w.svc.set_track(w.teacher, CLASS, p, "arabic", Track.ADDITIONAL, "New to Arabic this year",
                    T0)
    assert w.svc.set_track(w.teacher, CLASS, p, "arabic", Track.ADDITIONAL, "again",
                       T0 + timedelta(days=1)).id == t.id
    w.svc.set_track(w.teacher, CLASS, p, "arabic", Track.NATIVE, "Placement review with parents",
                    T0 + timedelta(days=2))
    hist = list(session.scalars(select(TrackChange).where(TrackChange.pupil_id == p)))
    assert len(hist) == 2 and all(h.set_by == w.teacher and h.reason for h in hist)
    current = w.svc.current_track(SCHOOL, p, "arabic")
    assert current is not None and current.track == "native"
    w.store.values[("loop.arabic_tracks_offered", Level.SCHOOL)] = "native"
    with pytest.raises(Refused):
        w.svc.set_track(w.teacher, CLASS, p, "arabic", Track.ADDITIONAL, "Not offered here",
                    T0 + timedelta(days=3))


def test_periods_generate_from_the_setting_and_custom_dates_are_checked(world: World) -> None:
    w = world
    ps = w.svc.periods_for(w.teacher, CLASS, 2026)
    assert [p.seq for p in ps] == [1, 2] and ps[0].source == "generated"
    custom = [periods.Period(1, "Term 1", "الفصل الأول", date(2027, 8, 25), date(2027, 12, 10)),
              periods.Period(2, "Term 2", "الفصل الثاني", date(2028, 1, 3), date(2028, 6, 20))]
    rows = w.svc.set_custom_periods(w.admin, SCHOOL, 2027, custom, today=date(2027, 6, 1))
    assert [r.source for r in rows] == ["custom", "custom"]
    with pytest.raises(Forbidden):
        w.svc.set_custom_periods(w.teacher, SCHOOL, 2027, custom, today=date(2027, 6, 1))
    w.store.values[("loop.assessment_periods", Level.SCHOOL)] = "custom"
    with pytest.raises(Refused, match="custom"):
        w.svc.periods_for(w.teacher, CLASS, 2028)
