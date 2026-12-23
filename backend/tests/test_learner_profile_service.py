"""WS9 learner profile against the database, on top of the WS4 learning loop and WS2 standards,
and real WS3 schools, classes, generated pupils, parent links and setting storage.

Done when (plan): a seeded two-period class produces bands, growth comparisons and three focus
areas per pupil with reasons; every method is versioned on results; no comparison group under 10;
no pupil can see another pupil's data; teacher overrides are stored and respected.
Items and standards are generated placeholders.
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learner_intelligence.models import FocusDraw, MasterySnapshot, Suggestion
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory, SqlStandardsInfo
from app.modules.learner_intelligence.service import LearnerProfileService
from app.modules.learning_loop.bands import PLACEHOLDER_8
from app.modules.learning_loop.models import FocusStandard
from app.modules.learning_loop.ports import SchoolsDirectory, StandardsItems
from app.modules.learning_loop.service import Forbidden, LearningLoopService, Refused
from app.modules.learning_loop.tracks import Track
from app.modules.learning_loop.windows import WindowKind
from app.modules.policy.registry import Value
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.schools.service import Schools
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

T0 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday
T1 = T0 + timedelta(days=119)  # period 2, also a Sunday
# Filled per test by the `world` fixture with real row ids.
NATION = SCHOOL = CLASS = uuid.UUID(int=0)
PUPILS = 12

FRAMEWORK = {
    "provenance": "placeholder",
    "framework": {"code": "test-ws9-placeholder", "subject": "arabic",
                  "title_ar": "إطار تجريبي (نص وهمي)", "title_en": "WS9 test framework",
                  "version": "0", "track": "native"},
    "domains": [{"code": "reading", "name_ar": "القراءة", "name_en": "Reading"}],
    "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_ar": "محور",
                 "name_en": "Strand"}],
    "competencies": [],
    "standards": [{"code": f"W9.G05.01.0{i}", "grade": 5, "band": "4-6", "strand": 1,
                   "number": i, "text_ar": f"نص وهمي {i}", "competencies": [], "outcomes": []}
                  for i in (1, 2, 3, 4)],
    "prerequisites": [],
}


@dataclass
class World:
    loop: LearningLoopService
    svc: LearnerProfileService
    schools: Schools
    authority: uuid.UUID
    teacher: uuid.UUID
    admin: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]
    standards: list[uuid.UUID]
    pool: dict[uuid.UUID, list[uuid.UUID]]
    practice: dict[uuid.UUID, list[uuid.UUID]]


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"ws9-{uuid.uuid4().hex[:10]}@school.example.com", role=role,
             status="active")
    db.add(u)
    db.flush()
    return u


def _set(w: World, key: str, level: Level, scope_id: uuid.UUID, value: Value) -> None:
    """Write a setting through WS3's audited store."""
    w.schools.store.write(key, level, scope_id, value, locked=False, actor_id=w.admin)


def _item(db: Session, tag: str, difficulty: int = 3) -> uuid.UUID:
    qid = f"QA-AR-W9-{uuid.uuid4().hex[:10]}"
    db.add(Question(id=qid, exam_code="qa-arabic", section="ar_reading", domain="reading",
                    skill_id="W9.G05"))
    db.flush()
    qv = QuestionVersion(
        question_id=qid, version=1, status="published", tier="drill", provenance="placeholder",
        answer_type="multiple_choice", difficulty=difficulty, difficulty_basis="author",
        content={"stem": f"[PLACEHOLDER] {tag}", "options": ["A", "B", "C", "D"],
                 "correct_answer": "A", "explanation": "[PLACEHOLDER]",
                 "hints": ["[PLACEHOLDER] hint"]},
        content_hash=uuid.uuid4().hex, published_at=T0 - timedelta(days=30))
    db.add(qv)
    db.flush()
    return qv.id


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    global NATION, SCHOOL, CLASS
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    authority, teacher, admin, outsider, parent = (_user(session) for _ in range(5))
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
    schools.grant_staff(sa, b.id, outsider.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    klass = schools.create_class(aa, a.id, "5A", 5, "2026-2027")
    schools.assign_teacher(aa, klass.id, teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, klass.id, PUPILS)]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    NATION, SCHOOL, CLASS = nation.id, a.id, klass.id

    import_data(session, FRAMEWORK, "ws9-test")
    std_ids = list(session.scalars(select(sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == "test-ws9-placeholder").order_by(sm.Standard.code)))
    standards = SqlStandardsService(session)
    checked = std_ids[:3]  # the diagnostic covers three standards; the fourth is practice only
    pool = {s: [_item(session, f"check {i}-{j}") for j in range(6)]
            for i, s in enumerate(checked)}
    practice = {s: [_item(session, f"practice {i}-{j}", difficulty=2 + i) for j in range(8)]
                for i, s in enumerate(std_ids)}
    for links in (pool, practice):
        for sid, qs in links.items():
            for q in qs:
                standards.link_item(q, [sid])
    loop = LearningLoopService(session, SchoolsDirectory(schools), schools.store,
                               StandardsItems(standards))
    svc = LearnerProfileService(session, SchoolsProfileDirectory(schools), schools.store, loop,
                                SqlStandardsInfo(standards))
    return World(loop, svc, schools, authority.id, teacher.id, admin.id, outsider.id, parent.id,
                 pupils, std_ids, pool, practice)


def _check(w: World, key: str, at: datetime, right: Sequence[int],
           classes: Sequence[tuple[uuid.UUID, Sequence[uuid.UUID]]] = ()) -> uuid.UUID:
    """A supervised authority diagnostic window at `at`, sat by each class (default: 5A);
    pupil i of a class answers right[i] items right."""
    w.loop.build_forms(f"qa-arabic-g5-{key}", "arabic", 5, None, w.pool, {}, 3,
                       Provenance.PLACEHOLDER)
    win = w.loop.create_window(
        w.authority, level=Level.NATION, scope_id=NATION, kind=WindowKind.DIAGNOSTIC,
        subject="arabic", grade=5, opens_at=at, closes_at=at + timedelta(days=14),
        supervised=True, locked=True, form_set_key=f"qa-arabic-g5-{key}", client_key=key)
    for class_id, pupils in classes or [(CLASS, w.pupils)]:
        _sit_check(w, win.id, class_id, pupils, key, at, right)
    return win.id


def _sit_check(w: World, window: uuid.UUID, class_id: uuid.UUID, pupils: Sequence[uuid.UUID],
               key: str, at: datetime, right: Sequence[int]) -> None:
    a = w.loop.assign_check(w.admin, class_id, window, opens_at=None, closes_at=None,
                            client_key=key, now=at)
    for p, k in zip(pupils, right, strict=False):
        now = at + timedelta(hours=1)
        s = w.loop.start(p, a.id, now)
        for i, it in enumerate(s.items):
            w.loop.answer(p, s.id, uuid.UUID(it["q"]), "A" if i < k else "C", revision=1,
                          now=now + timedelta(minutes=1), time_ms=30_000)
        w.loop.submit(p, s.id, now + timedelta(minutes=20))


def _two_periods(w: World) -> None:
    _check(w, "p1", T0, [1 + i % 6 for i in range(PUPILS)])
    _check(w, "p2", T1, [3 + i % 6 for i in range(PUPILS)])


def _practise(w: World, pupil: uuid.UUID, sid: uuid.UUID, pattern: str, at: datetime) -> None:
    pa = w.loop.assign_practice(w.teacher, CLASS, [sid], opens_at=at - timedelta(hours=1),
                                closes_at=at + timedelta(days=3),
                                client_key=f"pr-{sid.hex[:12]}-{at:%m%d%H%M}",
                                now=at - timedelta(hours=1))
    s = w.loop.start(pupil, pa.id, at, client_key=f"ps-{at:%m%d%H%M}")
    for i, (it, c) in enumerate(zip(s.items, pattern, strict=False)):
        w.loop.answer(pupil, s.id, uuid.UUID(it["q"]), "A" if c == "r" else "C", revision=1,
                      now=at + timedelta(minutes=1 + i), time_ms=30_000)
    w.loop.submit(pupil, s.id, at + timedelta(minutes=15))


NOW = T1 + timedelta(days=1, hours=2)  # Monday 11:00 in Doha, week of T1


def test_a_two_period_class_gets_bands_growth_and_focus_with_reasons(world: World,
                                                                     session: Session) -> None:
    w = world
    _two_periods(w)
    _practise(w, w.pupils[0], w.standards[3], "wwwwrw", T1 + timedelta(hours=5))
    out = w.svc.refresh_class(w.teacher, CLASS, NOW)
    assert out["week_start"] == "2027-01-03" and out["drawn"] == PUPILS
    assert out["statuses"] == {"applied": PUPILS}
    draws = list(session.scalars(select(FocusDraw).where(FocusDraw.class_id == CLASS)))
    assert len(draws) == PUPILS
    for d in draws:  # every method is versioned on the stored draw
        assert (d.method_version, d.mastery_version, d.signals_version) == (
            "weekly-focus-v1", "rasikh-mastery-v1", "signals-v1")
        assert d.profile_key in (PLACEHOLDER_8.key,)
        assert len(d.settings_fingerprint) == 16
        assert all({"score", "gap", "importance", "memory"} <= set(c) for c in d.candidates)
    weakest = next(d for d in draws if d.pupil_id == w.pupils[0])
    assert len(weakest.picks) == 3 and all(p["reason"] and p["explain"] for p in weakest.picks)
    focus = list(session.scalars(select(FocusStandard).where(
        FocusStandard.pupil_id == w.pupils[0], FocusStandard.status == "active")))
    assert len(focus) == 3 and {f.plan_version for f in focus} == {"weekly-focus-v1"}
    snaps = list(session.scalars(select(MasterySnapshot).where(
        MasterySnapshot.pupil_id == w.pupils[0])))
    assert {s.method_version for s in snaps} == {"rasikh-mastery-v1"} and len(snaps) == 4
    # Teacher view: growth and comparisons, pupils by id, never a rank.
    view = w.svc.class_view(w.teacher, CLASS, NOW)
    assert [p["pupil_id"] for p in view["pupils"]] == sorted(str(p) for p in w.pupils)
    assert all(p["growth"] is not None and p["percentile_now"] is not None
               for p in view["pupils"])
    assert view["methods"]["growth"] == "similar-start-v1" and view["placeholder_note"]
    assert "rank" not in json.dumps(view)
    assert sum(sum(c.values()) for c in view["heatmap"].values()) == len(
        list(session.scalars(select(MasterySnapshot).where(MasterySnapshot.band.is_not(None)))))
    # Idempotent: the same week again draws nobody new.
    again = w.svc.refresh_class(None, CLASS, NOW + timedelta(hours=3))
    assert again["drawn"] == 0 and again["already_drawn"] == PUPILS


def test_a_pupil_in_two_classes_of_a_subject_can_be_refreshed_in_both(
        world: World, session: Session) -> None:
    """A support group next to the main class: the second refresh shares the week's estimate."""
    w = world
    _two_periods(w)
    a = w.schools.actor(session.get(User, w.admin))
    group = w.schools.create_class(a, SCHOOL, "5 support", 5, "2026-2027")
    assert w.schools.enrol_pupil(a, group.id, w.pupils[0])
    assert w.svc.refresh_class(w.teacher, CLASS, NOW)["drawn"] == PUPILS
    assert w.svc.refresh_class(w.admin, group.id, NOW)["drawn"] == 1
    n = session.scalars(select(MasterySnapshot.standard_id).where(
        MasterySnapshot.pupil_id == w.pupils[0])).all()
    assert len(n) == len(set(n))


def test_a_pupil_sees_only_their_own_data_and_percentiles_stay_off(world: World) -> None:
    w = world
    _two_periods(w)
    w.svc.refresh_class(w.teacher, CLASS, NOW)
    me = w.pupils[3]
    view = w.svc.pupil_view(me, CLASS, NOW)
    blob = json.dumps(view)
    assert all(str(p) not in blob for p in w.pupils if p != me)
    assert view["growth"]["percentile"] is None  # off by default
    assert view["growth"]["middle_of_group"] is not None  # 12 pupils sat both checks
    assert view["standards"] and all(s["study_aid"] for s in view["standards"])
    assert all(f["reason"] for f in view["focus"])
    with pytest.raises(Forbidden):
        w.svc.pupil_view(w.outsider, CLASS, NOW)  # not a pupil in this class
    # A school may switch pupil percentiles on; parents' stay off unless set for parents.
    _set(w, "profile.pupils_see_percentile", Level.SCHOOL, SCHOOL, True)
    assert w.svc.pupil_view(me, CLASS, NOW)["growth"]["percentile"] is not None
    assert w.svc.parent_view(w.parent, w.pupils[0], CLASS, NOW)["growth"]["percentile"] is None
    with pytest.raises(Forbidden):
        w.svc.parent_view(w.parent, me, CLASS, NOW)  # not this parent's child
    with pytest.raises(Forbidden):
        w.svc.class_view(w.outsider, CLASS, NOW)
    with pytest.raises(Forbidden):
        w.svc.class_view(me, CLASS, NOW)


def test_no_comparison_in_a_group_under_the_minimum(world: World) -> None:
    w = world
    _two_periods(w)
    w.svc.refresh_class(w.teacher, CLASS, NOW)
    _set(w, "profile.min_comparison_group", Level.NATION, NATION, 13)
    view = w.svc.class_view(w.teacher, CLASS, NOW)
    assert all(p["percentile_now"] is None and p["compared_with"] == "own_start"
               and p["similar_start_middle_growth"] is None for p in view["pupils"])
    assert w.svc.pupil_view(w.pupils[0], CLASS, NOW)["growth"]["middle_of_group"] is None
    # A school may raise its authority's minimum, never lower it.
    _set(w, "profile.min_comparison_group", Level.SCHOOL, SCHOOL, 10)
    assert w.svc.class_view(w.teacher, CLASS, NOW)["min_group"] == 13
    _set(w, "profile.min_comparison_group", Level.SCHOOL, SCHOOL, 20)
    assert w.svc.class_view(w.teacher, CLASS, NOW)["min_group"] == 20


def test_pupils_are_compared_only_within_their_arabic_track(world: World) -> None:
    w = world
    _two_periods(w)
    w.loop.set_track(w.teacher, CLASS, w.pupils[0], "arabic", Track.ADDITIONAL,
                     "Joined from an English-medium school", T0)
    view = w.svc.class_view(w.teacher, CLASS, NOW)
    by = {p["pupil_id"]: p for p in view["pupils"]}
    assert by[str(w.pupils[0])]["percentile_now"] is None  # alone on the additional track
    # The other 11 are compared among themselves (at least the minimum of 10).
    assert by[str(w.pupils[1])]["percentile_now"] is not None


def test_comparison_scope_class_or_grade(world: World) -> None:
    w = world
    # A second grade 5 class of 6 sits the same checks: by grade (the default) 18 pupils are
    # compared, by class only the 12 of 5A.
    aa = w.schools.actor(w.schools.db.get(User, w.admin))  # type: ignore[arg-type]
    b = w.schools.create_class(aa, SCHOOL, "5B", 5, "2026-2027")
    others = [p.pupil_id for p in w.schools.add_generated_pupils(aa, b.id, 6)]
    first = [1 + i % 6 for i in range(PUPILS)]
    _check(w, "p1", T0, first, [(CLASS, w.pupils), (b.id, others)])
    _check(w, "p2", T1, [k + 2 for k in first], [(CLASS, w.pupils), (b.id, others)])
    _set(w, "profile.min_comparison_group", Level.NATION, NATION, 15)
    by_grade = w.svc.class_view(w.teacher, CLASS, NOW)["pupils"]
    assert all(p["percentile_now"] is not None for p in by_grade)
    _set(w, "profile.comparison_scope", Level.SCHOOL, SCHOOL, "class")
    by_class = w.svc.class_view(w.teacher, CLASS, NOW)["pupils"]
    assert all(p["percentile_now"] is None for p in by_class)


def test_practice_never_feeds_comparisons_and_snapshots_are_never_reportable(
        world: World, session: Session) -> None:
    w = world
    _practise(w, w.pupils[0], w.standards[0], "rrrrrr", T1)
    assert w.loop.check_results_for(SCHOOL, w.pupils) == []  # practice is not a check
    w.svc.refresh_class(w.teacher, CLASS, NOW)
    view = w.svc.class_view(w.teacher, CLASS, NOW)
    assert all(p["growth"] is None for p in view["pupils"])
    cols = {c["name"] for c in inspect(session.bind).get_columns("learner_intelligence_mastery")}
    assert "reportable" not in cols
    snap = session.scalar(select(MasterySnapshot).where(MasterySnapshot.pupil_id == w.pupils[0]))
    assert snap is not None and snap.n == 6


def test_teacher_overrides_are_stored_and_respected(world: World, session: Session) -> None:
    w = world
    _two_periods(w)
    p = w.pupils[0]
    w.loop.set_focus(w.teacher, CLASS, p, [w.standards[3]], T1)
    out = w.svc.refresh_class(w.teacher, CLASS, NOW)
    assert out["statuses"].get("teacher_kept") == 1
    d = session.scalar(select(FocusDraw).where(FocusDraw.pupil_id == p))
    assert d is not None and d.status == "teacher_kept" and d.picks  # still logged
    active = w.loop.active_focus(SCHOOL, p, "arabic")
    assert [(f.standard_id, f.set_by) for f in active] == [(w.standards[3], "teacher")]
    assert w.svc.pupil_view(p, CLASS, NOW)["focus"][0]["set_by"] == "teacher"


def test_teacher_approval_setting_holds_focus_until_approved(world: World,
                                                            session: Session) -> None:
    w = world
    _two_periods(w)
    _set(w, "profile.teacher_approves_focus", Level.SCHOOL, SCHOOL, True)
    out = w.svc.refresh_class(w.teacher, CLASS, NOW)
    assert out["statuses"] == {"awaiting_teacher": PUPILS}
    p = w.pupils[0]
    before = w.svc.pupil_view(p, CLASS, NOW)["focus"]
    week = date.fromisoformat(out["week_start"])
    d = w.svc.decide_focus(w.teacher, CLASS, p, week, True, NOW)
    assert d.status == "approved" and d.decided_by == w.teacher
    after = w.svc.pupil_view(p, CLASS, NOW)["focus"]
    assert [f["standard_id"] for f in after] == [x["standard_id"] for x in d.picks]
    assert after != before
    assert w.svc.decide_focus(w.teacher, CLASS, p, week, False, NOW).status == "approved"
    declined = w.svc.decide_focus(w.teacher, CLASS, w.pupils[1], week, False, NOW)
    assert declined.status == "declined"
    with pytest.raises(Forbidden):
        w.svc.decide_focus(w.outsider, CLASS, p, week, True, NOW)


def test_suggestions_are_class_level_by_default_and_the_teacher_decides(
        world: World, session: Session) -> None:
    w = world
    _two_periods(w)
    w.svc.refresh_class(w.teacher, CLASS, NOW)
    kinds = {s.kind for s in session.scalars(select(Suggestion))}
    assert kinds <= {"class"}
    s = session.scalars(select(Suggestion)).first()
    assert s is not None  # most of the class shares a weak standard after two periods
    edited = w.svc.decide_suggestion(w.teacher, s.id, "edited", NOW, [w.pupils[0]])
    assert edited.pupils == [str(w.pupils[0])] and edited.decided_by == w.teacher
    with pytest.raises(Refused):
        w.svc.decide_suggestion(w.teacher, s.id, "edited", NOW, [w.outsider])
    with pytest.raises(LookupError):  # another school's teacher cannot even see it
        w.svc.decide_suggestion(w.outsider, s.id, "approved", NOW)


def test_small_groups_when_switched_on(world: World, session: Session) -> None:
    w = world
    _two_periods(w)
    _set(w, "profile.small_groups", Level.CLASS, CLASS, True)
    # Three pupils share a focus the rest of the class does not: too few for a class-level
    # suggestion, a small group when small groups are on.
    for p in w.pupils[:3]:
        w.loop.set_focus(w.teacher, CLASS, p, [w.standards[3]], T1)
    w.svc.refresh_class(w.teacher, CLASS, NOW)
    small = [s for s in session.scalars(select(Suggestion)) if s.kind == "small_group"]
    assert (w.standards[3], 3) in [(s.standard_id, len(s.pupils)) for s in small]
    assert all(2 <= len(s.pupils) <= 6 for s in small)
    placed = [p for s in small for p in s.pupils]
    assert len(placed) == len(set(placed))  # each pupil in at most one small group
    assert len(w.svc.class_view(w.teacher, CLASS, NOW)["suggestions"]) >= len(small)


def test_new_focus_is_announced_outside_quiet_hours(world: World, session: Session) -> None:
    w = world
    _two_periods(w)
    late = datetime(2027, 1, 4, 19, 30, tzinfo=UTC)  # 22:30 in Doha
    out = w.svc.refresh_class(None, CLASS, late)
    assert out["notify_at"] == "2027-01-05T04:00:00+00:00"  # 07:00 in Doha
    d = session.scalars(select(FocusDraw)).first()
    assert d is not None and d.notify_at == datetime(2027, 1, 5, 4, 0, tzinfo=UTC)


EN_FRAMEWORK = {
    "provenance": "placeholder",
    "framework": {"code": "test-ws9-english", "subject": "english", "language": "en",
                  "title_ar": "إطار تجريبي", "title_en": "WS9 English test framework",
                  "version": "0",
                  "track": "additional"},
    "domains": [{"code": "reading", "name_en": "Reading"}],
    "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_en": "Strand"}],
    "competencies": [],
    "standards": [{"code": f"EN.G05.R1.{i}", "grade": 5, "band": "4-6", "strand": 1,
                   "number": i, "text_en": f"Placeholder {i}", "competencies": [],
                   "outcomes": []} for i in (1, 2)],
    "prerequisites": [],
}


def test_the_profile_is_kept_per_subject(world: World, session: Session) -> None:
    """English work builds an English profile and never touches the Arabic one."""
    w = world
    _two_periods(w)
    import_data(session, EN_FRAMEWORK, "ws9-test-en")
    en = list(session.scalars(select(sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == "test-ws9-english").order_by(sm.Standard.code)))
    standards = SqlStandardsService(session)
    for i, sid in enumerate(en):
        for j in range(8):
            standards.link_item(_item(session, f"english {i}-{j}"), [sid])
    _practise(w, w.pupils[0], en[0], "wwwwrw", T1 + timedelta(hours=5))
    ar = w.svc.refresh_class(w.teacher, CLASS, NOW)
    assert ar["subject"] == "arabic" and ar["drawn"] == PUPILS
    out = w.svc.refresh_class(w.teacher, CLASS, NOW, subject="english")
    assert out["subject"] == "english" and out["drawn"] == PUPILS  # its own draws this week
    draws = list(session.scalars(select(FocusDraw).where(FocusDraw.pupil_id == w.pupils[0])))
    assert sorted(d.subject for d in draws) == ["arabic", "english"]
    snaps = list(session.scalars(select(MasterySnapshot).where(
        MasterySnapshot.pupil_id == w.pupils[0])))
    assert {s.standard_id for s in snaps if s.subject == "english"} == {en[0]}
    assert not {s.standard_id for s in snaps if s.subject == "arabic"} & set(en)
    mine = w.svc.pupil_view(w.pupils[0], CLASS, NOW, subject="english")
    assert mine["subject"] == "english"
    assert {s["standard_id"] for s in mine["standards"]} == {str(en[0])}
    assert {f["standard_id"] for f in mine["focus"]} <= {str(s) for s in en}
    arabic = w.svc.pupil_view(w.pupils[0], CLASS, NOW)
    assert not {s["standard_id"] for s in arabic["standards"]} & {str(s) for s in en}
    assert all(s.subject == "arabic" for s in session.scalars(
        select(Suggestion).where(Suggestion.standard_id.in_(w.standards))))
    view = w.svc.class_view(w.teacher, CLASS, NOW, subject="english")
    assert set(view["heatmap"]) <= {str(s) for s in en}
    for bad in ("qatar_history", "french"):
        with pytest.raises(Refused):
            w.svc.refresh_class(w.teacher, CLASS, NOW, subject=bad)
