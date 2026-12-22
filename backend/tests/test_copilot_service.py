"""The teacher-controlled AI layer (B9) against the database, with WS3's real schools service and
fakes for B2's lessons, B3's tasks and B6's safeguarding queue.

Done when:
- D4: AI reaches pupils only after the authority permits it, the school switches it on and the
  teacher allows it for the class and feature; under the minimum grade (Grade 8 by default) and
  without a parent's yes, it never does; every refusal has a reason the screen can show;
- tutor mode: one level at a time, never past 3, off in supervised or closed tasks, the
  teacher's own hints when AI is off, capped or fails, withheld answers never shown, safety
  words never sent and flagged, every turn logged for the teacher only;
- ask-this-lesson: served only with citations backed by the lesson; otherwise the closest
  section; refusals keep none of the pupil's words;
- copilot: drafts only after permission, teacher-only, measured when used; jobs send nothing
  until signed off;
- staff of another class or school get "not found"; state changes are idempotent;
- PDPPL erase removes every B9 table's rows for a pupil.
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.ai_gateway import hazards
from app.modules.ai_gateway.provider import (
    ProviderError,
    ProviderRequest,
    ProviderResult,
    StubProvider,
)
from app.modules.contracts import ai_access
from app.modules.contracts.ai_access import AiFeature, AiRefusal
from app.modules.contracts.privacy import entry_for
from app.modules.contracts.testing import fake_access_log, fake_safeguarding
from app.modules.copilot import service as cs
from app.modules.copilot.access import SqlAiAccess
from app.modules.copilot.models import LessonQuestion, TutorSession, TutorTurn
from app.modules.copilot.ports import LessonSection, LessonText, TaskText
from app.modules.copilot.service import CopilotService, NotFound, Refused
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.policy.registry import Value
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

NOW = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha, a Sunday


def _user(db: Session) -> User:
    u = User(email=f"b9-{uuid.uuid4().hex[:10]}@school.example.com", role="guardian",
             status="active")
    db.add(u)
    db.flush()
    return u


@dataclass
class FakeLessons:
    lessons: dict[tuple[uuid.UUID, uuid.UUID], LessonText] = field(default_factory=dict)

    def lesson_text(self, class_id: uuid.UUID, lesson_id: uuid.UUID) -> LessonText | None:
        return self.lessons.get((class_id, lesson_id))


@dataclass
class FakeTasks:
    tasks: dict[uuid.UUID, TaskText] = field(default_factory=dict)
    rosters: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)

    def task_for_pupil(self, assignment_id: uuid.UUID, pupil_id: uuid.UUID,
                       now: datetime) -> TaskText | None:
        t = self.tasks.get(assignment_id)
        if t is None or pupil_id not in self.rosters.get(t.class_id, set()):
            return None
        return t

    def assignment_class(self, assignment_id: uuid.UUID) -> uuid.UUID | None:
        t = self.tasks.get(assignment_id)
        return t.class_id if t else None


class Lines:
    def lines(self, standard_ids: Sequence[uuid.UUID], language: str) -> list[str]:
        return ["QA.SCI.7.1: " + ("التمثيل الضوئي" if language == "ar" else "Photosynthesis")]


class Recording(StubProvider):
    def __init__(self) -> None:
        self.requests: list[ProviderRequest] = []
        self.fail = False
        self.reply: str | None = None

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.requests.append(request)
        if self.fail:
            raise ProviderError("APIConnectionError")
        if self.reply is not None:
            return ProviderResult(self.reply, self.model, 10, 10)
        return super().complete(request)


@dataclass
class World:
    svc: CopilotService
    schools: Schools
    ai: Recording
    lessons: FakeLessons
    tasks: FakeTasks
    nation: uuid.UUID
    school: uuid.UUID
    admin: uuid.UUID
    teacher: uuid.UUID
    other_teacher: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    g8: uuid.UUID
    g7: uuid.UUID
    g8b: uuid.UUID
    pupils: list[uuid.UUID]
    young: list[uuid.UUID]
    task: uuid.UUID
    lesson: uuid.UUID


def _set(w: World, key: str, value: Value | None, level: Level = Level.NATION) -> None:
    scope = w.nation if level is Level.NATION else w.school
    w.schools.store.write(key, level, scope, value, locked=False, actor_id=w.admin)


def _open_up(w: World, *features: str) -> None:
    """Authority permits pupil AI and transfer, school switches on, teacher allows features,
    parent says yes for pupils[0]."""
    _set(w, "ai.pupil_ai_permitted", True)
    _set(w, "feedback.ai_transfer_permitted", True)
    _set(w, "pupils.ai_help_enabled", True, Level.SCHOOL)
    for f in features or ("task_tutor", "ask_lesson"):
        w.svc.set_class_control(w.teacher, w.g8, f, True, client_key=f"open-{f}", now=NOW)
    w.svc.set_consent(w.parent, w.pupils[0], w.g8, True, NOW)


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session)
    staff.role = "admin"
    admin, teacher, other_teacher, outsider, parent = (_user(session) for _ in range(5))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="B9land")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School A LLC")
    b = schools.create_organisation(sa, name="School B", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School B LLC")
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    schools.grant_staff(sa, b.id, outsider.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    schools.grant_staff(aa, a.id, other_teacher.email, Role.TEACHER)
    g8 = schools.create_class(aa, a.id, "8A", 8, "2026-2027")
    g8b = schools.create_class(aa, a.id, "8B", 8, "2026-2027")
    g7 = schools.create_class(aa, a.id, "7A", 7, "2026-2027")
    schools.assign_teacher(aa, g8.id, teacher.email)
    schools.assign_teacher(aa, g7.id, teacher.email)
    schools.assign_teacher(aa, g8b.id, other_teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, g8.id, 3)]
    young = [p.pupil_id for p in schools.add_generated_pupils(aa, g7.id, 1)]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    directory = SchoolsProfileDirectory(schools)

    lessons, tasks, ai = FakeLessons(), FakeTasks(), Recording()
    task, lesson = uuid.uuid4(), uuid.uuid4()
    tasks.tasks[task] = TaskText(
        assignment_id=task, class_id=g8.id, organisation_id=a.id, subject="science",
        title="Explain photosynthesis", instructions="Explain how a plant makes its food.",
        standard_ids=[uuid.uuid4()], supervised=False, open=True)
    tasks.rosters[g8.id] = set(pupils)
    tasks.rosters[g7.id] = set(young)
    lessons.lessons[(g8.id, lesson)] = LessonText(
        lesson_id=lesson, version=2, class_id=g8.id, organisation_id=a.id,
        title="Photosynthesis", language="both", standard_ids=[], standard_codes=[],
        sections=[
            LessonSection("review", "review", "Review", "",
                          body_ar="النباتات كائنات حية تحتاج إلى الغذاء.",
                          body_en="Plants are living things that need food."),
            LessonSection("small_steps", "small_steps", "Small steps", "",
                          body_ar="تصنع النباتات غذاءها من الماء وثاني أكسيد الكربون بوجود "
                                  "ضوء الشمس.",
                          body_en="Plants make their food from water and carbon dioxide "
                                  "using sunlight."),
        ])
    svc = CopilotService(session, directory, schools.store, ai, lessons, tasks, Lines())
    w = World(svc, schools, ai, lessons, tasks, nation.id, a.id, admin.id, teacher.id,
              other_teacher.id, outsider.id, parent.id, g8.id, g7.id, g8b.id, pupils, young,
              task, lesson)
    real = SqlAiAccess(lambda db: (directory, schools.store))
    with ai_access.ACCESS.override(real), fake_safeguarding() as raised, \
            fake_access_log() as seen:
        w.raised = raised  # type: ignore[attr-defined]
        w.seen = seen  # type: ignore[attr-defined]
        yield w


def _decide(w: World, pupil: uuid.UUID | None, feature: AiFeature,
            klass: uuid.UUID | None = None) -> ai_access.AiDecision:
    return ai_access.ai_allowed(w.svc.db, klass or w.g8, pupil, feature)


# ---- D4: the access decision -----------------------------------------------------------------

def test_every_step_of_the_decision_has_its_reason(world: World) -> None:
    w, p = world, world.pupils[0]
    assert _decide(w, p, AiFeature.TASK_TUTOR).reason is AiRefusal.NOT_PERMITTED
    _set(w, "ai.pupil_ai_permitted", True)
    assert _decide(w, p, AiFeature.TASK_TUTOR).reason is AiRefusal.SCHOOL_OFF
    _set(w, "pupils.ai_help_enabled", True, Level.SCHOOL)
    assert _decide(w, p, AiFeature.TASK_TUTOR).reason is AiRefusal.CLASS_RESTRICTED
    w.svc.set_class_control(w.teacher, w.g8, "task_tutor", True, client_key="k1", now=NOW)
    assert _decide(w, p, AiFeature.TASK_TUTOR).reason is AiRefusal.NO_PARENT_CONSENT
    w.svc.set_consent(w.parent, p, w.g8, True, NOW)
    assert _decide(w, p, AiFeature.TASK_TUTOR).allowed
    # Allowing the tutor does not allow ask-this-lesson: each feature is the teacher's call.
    assert _decide(w, p, AiFeature.ASK_LESSON).reason is AiRefusal.CLASS_RESTRICTED
    # A pupil of another class, and a teacher restricting again.
    assert _decide(w, w.young[0], AiFeature.TASK_TUTOR).reason is AiRefusal.NOT_IN_CLASS
    w.svc.set_class_control(w.teacher, w.g8, "task_tutor", False, client_key="k2",
                            now=NOW + timedelta(minutes=1), reason="exam week")
    assert _decide(w, p, AiFeature.TASK_TUTOR).reason is AiRefusal.CLASS_RESTRICTED
    hist = w.svc.control_history(w.teacher, w.g8)
    assert [h["allowed"] for h in hist] == [False, True] and hist[0]["reason"] == "exam week"


def test_under_the_minimum_grade_no_pupil_meets_ai(world: World) -> None:
    w = world
    _open_up(w)
    w.svc.set_class_control(w.teacher, w.g7, "task_tutor", True, client_key="g7", now=NOW)
    assert _decide(w, w.young[0], AiFeature.TASK_TUTOR, w.g7).reason is \
        AiRefusal.UNDER_MIN_GRADE
    _set(w, "ai.pupil_min_grade", 7)  # only an authority can lower it
    _set(w, "ai.pupil_needs_parent_consent", False)
    assert _decide(w, w.young[0], AiFeature.TASK_TUTOR, w.g7).allowed


def test_parent_withdrawal_stops_ai_at_once(world: World) -> None:
    w = world
    _open_up(w)
    assert _decide(w, w.pupils[0], AiFeature.TASK_TUTOR).allowed
    w.svc.set_consent(w.parent, w.pupils[0], w.g8, False, NOW + timedelta(minutes=5))
    assert _decide(w, w.pupils[0], AiFeature.TASK_TUTOR).reason is AiRefusal.NO_PARENT_CONSENT
    with pytest.raises(NotFound):  # only the pupil's own parent
        w.svc.set_consent(w.parent, w.pupils[1], w.g8, True, NOW)


def test_only_staff_of_the_class_control_it(world: World) -> None:
    w = world
    for who in (w.other_teacher, w.outsider, w.parent):
        with pytest.raises(NotFound):
            w.svc.set_class_control(who, w.g8, "task_tutor", True, client_key="x", now=NOW)
        with pytest.raises(NotFound):
            w.svc.tutor_log(who, w.g8)
    with pytest.raises(Refused):
        w.svc.set_class_control(w.teacher, w.g8, "open_chat", True, client_key="y", now=NOW)
    a = w.svc.set_class_control(w.teacher, w.g8, "ask_lesson", True, client_key="z", now=NOW)
    b = w.svc.set_class_control(w.teacher, w.g8, "ask_lesson", True, client_key="z", now=NOW)
    assert a.id == b.id  # idempotent


def test_status_explains_the_panel(world: World) -> None:
    w = world
    st = w.svc.status(w.teacher, w.g7)
    assert st["below_min_grade"] and st["min_grade"] == 8
    assert st["features"]["task_tutor"]["reason"] == "not_permitted"
    assert st["features"]["copilot"]["reason"] == "not_permitted"


# ---- tutor mode inside set tasks --------------------------------------------------------------

def _hints_on(w: World, withheld: Sequence[str] = ()) -> None:
    w.svc.set_task_ai(w.teacher, w.task, mode="hints",
                      hints=["What does a plant need to make food?"], withheld=list(withheld),
                      now=NOW)


def test_tutor_is_off_until_the_teacher_turns_it_on_for_the_task(world: World) -> None:
    w = world
    with pytest.raises(Refused, match="tutor_off"):
        w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="h1", now=NOW, language="en")
    with pytest.raises(NotFound):  # another teacher cannot change it
        w.svc.set_task_ai(w.other_teacher, w.task, mode="hints", hints=[], withheld=[], now=NOW)


def test_teacher_hints_show_without_ai_and_nothing_is_sent(world: World) -> None:
    w = world
    _hints_on(w)
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="h1", now=NOW, language="en")
    assert r["source"] == "teacher" and r["hint"] == "What does a plant need to make food?"
    assert r["notice"] is None and not w.ai.requests
    r2 = w.svc.ask_hint(w.pupils[0], w.task, 2, client_key="h2", now=NOW, language="ar")
    assert r2["source"] == "generic" and "الدرس" in r2["hint"]


def test_hints_climb_one_level_at_a_time_and_stop_at_three(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    with pytest.raises(Refused, match="one_level_at_a_time"):
        w.svc.ask_hint(w.pupils[0], w.task, 2, client_key="a", now=NOW, language="en")
    for lvl in (1, 2, 3):
        r = w.svc.ask_hint(w.pupils[0], w.task, lvl, client_key=f"l{lvl}", now=NOW,
                           language="en")
        assert r["source"] == "ai" and r["notice"]
    with pytest.raises(Refused):
        w.svc.ask_hint(w.pupils[0], w.task, 4, client_key="l4", now=NOW, language="en")
    again = w.svc.ask_hint(w.pupils[0], w.task, 3, client_key="l3", now=NOW, language="en")
    assert again["id"] == r["id"]  # idempotent
    mine = w.svc.my_hints(w.pupils[0], w.task, NOW)
    assert mine["next_level"] == 3 and len(mine["hints"]) == 3
    assert "note" not in mine["hints"][0]


def test_the_model_sees_no_personal_data_and_no_withheld_answer(world: World) -> None:
    w = world
    _hints_on(w, withheld=["glucose and oxygen"])
    _open_up(w)
    w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="n", now=NOW, language="en",
                   note="I tried. mail me at sara@example.com or 55512345")
    sent = w.ai.requests[0].user
    assert "sara@example.com" not in sent and "55512345" not in sent
    assert "glucose and oxygen" not in sent
    assert str(w.pupils[0]) not in sent and "8A" not in sent and "School A" not in sent


def test_a_note_the_model_calls_risky_gets_the_fixed_reply_and_uses_no_hint(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    w.ai.reply = json.dumps({"risky": True, "hint": "Good thinking about the science."})
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="rk", now=NOW, language="en",
                       note="an odd wording")
    assert r["hint"] == hazards.REPLY["en"] and r["source"] == "safety"
    assert w.svc.my_hints(w.pupils[0], w.task, NOW)["next_level"] == 1
    assert w.svc._hints_today(w.pupils[0], NOW) == 1  # the model was called, so it counts


def test_a_reply_giving_the_answer_falls_back_to_the_teacher(world: World) -> None:
    w = world
    _hints_on(w, withheld=["glucose and oxygen"])
    _open_up(w)
    w.ai.reply = json.dumps({"hint": "The answer is glucose and oxygen."})
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="g", now=NOW, language="en")
    assert r["source"] == "teacher" and "glucose" not in r["hint"]
    turn = w.svc.db.scalar(select(TutorTurn))
    assert turn is not None and turn.outcome == "fell_back" and turn.reason == "gave_answer"


def test_provider_failure_and_daily_cap_fall_back(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    _set(w, "ai.tutor_hints_per_pupil_per_day", 3)
    w.ai.fail = True
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="f", now=NOW, language="en")
    assert r["source"] == "teacher"
    w.ai.fail = False
    for i in range(2):
        w.svc.ask_hint(w.pupils[0], w.task, 1, client_key=f"c{i}", now=NOW, language="en")
    capped = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="c9", now=NOW, language="en")
    assert capped["source"] == "teacher"
    assert w.svc.tutor_log(w.teacher, w.g8)["sessions"][0]["turns"][-1]["outcome"] == "capped"


def test_no_transfer_permission_means_no_model_call(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    _set(w, "feedback.ai_transfer_permitted", False)
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="t", now=NOW, language="en")
    assert r["source"] == "teacher" and not w.ai.requests
    w.svc.model_in_qatar = True
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="t2", now=NOW, language="en")
    assert r["source"] == "ai"


def test_tutor_is_off_in_supervised_and_closed_work(world: World) -> None:
    w = world
    _hints_on(w)
    t = w.tasks.tasks[w.task]
    w.tasks.tasks[w.task] = TaskText(**{**t.__dict__, "supervised": True})
    with pytest.raises(Refused, match="supervised"):
        w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="s", now=NOW, language="en")
    w.tasks.tasks[w.task] = TaskText(**{**t.__dict__, "open": False})
    with pytest.raises(Refused, match="closed"):
        w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="s", now=NOW, language="en")
    with pytest.raises(NotFound):  # a pupil of another class
        w.svc.ask_hint(w.young[0], w.task, 1, client_key="s", now=NOW, language="en")


def test_safety_words_are_never_sent_and_are_flagged(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="s", now=NOW, language="ar",
                       note="أريد أن أموت")
    assert r["safety"] and "999" in r["hint"] and not w.ai.requests
    raised = w.raised  # type: ignore[attr-defined]
    assert len(raised) == 1 and raised[0].subject_ids == (w.pupils[0],)
    assert raised[0].excerpt_ref.kind == "b9.tutor_turn"
    assert w.svc.tutor_log(w.teacher, w.g8)["safety"] == 1


def test_a_pupil_sees_only_which_features_work_for_them(world: World) -> None:
    w = world
    assert w.svc.my_features(w.pupils[0], w.g8) == {
        "task_tutor": False, "ask_lesson": False, "study_space": False}
    _open_up(w)
    got = w.svc.my_features(w.pupils[0], w.g8)
    assert got["task_tutor"] and got["ask_lesson"] and not got["study_space"]
    assert not w.svc.my_features(w.pupils[1], w.g8)["ask_lesson"]  # no parent consent
    with pytest.raises(NotFound):
        w.svc.my_features(w.young[0], w.g8)  # not on this class's roster


def test_dry_run_distress_in_gulf_arabic_is_caught_and_flagged_with_its_reason(
        world: World) -> None:
    # The old screen missed this (16 Dec 2026 dry run, H16); the hint path now uses screen-v2.
    w = world
    _hints_on(w)
    _open_up(w)
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="g16", now=NOW, language="ar",
                       note="تعبت من كل شي وما عاد أبغى أكون موجود")
    assert r["safety"] and "999" in r["hint"] and "919" in r["hint"] and not w.ai.requests
    raised = w.raised  # type: ignore[attr-defined]
    assert len(raised) == 1 and raised[0].reason.value == "self_harm"  # not plain DISTRESS


def test_the_authority_can_leave_out_the_helpline(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    _set(w, "ai.safety_helpline", "none")
    r = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="h0", now=NOW, language="en",
                       note="i want to hurt myself")
    assert r["safety"] and "999" in r["hint"] and "919" not in r["hint"]
    assert w.raised[0].reason.value == "self_harm"  # type: ignore[attr-defined]


def test_teacher_reads_the_log_with_notes(world: World) -> None:
    w = world
    _hints_on(w)
    w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="1", now=NOW, language="en",
                   note="I know plants need sun")
    log = w.svc.tutor_log(w.teacher, w.g8)
    assert log["pupils_by_top_level"] == {1: 1, 2: 0, 3: 0}
    assert log["sessions"][0]["turns"][0]["note"] == "I know plants need sun"
    seen = w.seen  # type: ignore[attr-defined]
    assert seen[-1].what == "b9.tutor_log" and seen[-1].pupil_ids == (w.pupils[0],)
    assert seen[-1].viewer_id == w.teacher


def test_new_pupil_features_follow_the_same_gate(world: World) -> None:
    w = world
    _open_up(w)
    assert _decide(w, w.pupils[0], AiFeature.HANDWRITING_READ).reason is \
        AiRefusal.CLASS_RESTRICTED
    w.svc.set_class_control(w.teacher, w.g8, "handwriting_read", True, client_key="hw",
                            now=NOW)
    assert _decide(w, w.pupils[0], AiFeature.HANDWRITING_READ).allowed
    # Generative AI in AI lessons never opens below Grade 8, even if an authority lowers the
    # pupil minimum grade.
    _set(w, "ai.pupil_min_grade", 4)
    _set(w, "ai.pupil_needs_parent_consent", False)
    w.svc.set_class_control(w.teacher, w.g7, "ai_subject_genai", True, client_key="g",
                            now=NOW)
    w.svc.set_class_control(w.teacher, w.g7, "task_tutor", True, client_key="t", now=NOW)
    assert _decide(w, w.young[0], AiFeature.TASK_TUTOR, w.g7).allowed
    assert _decide(w, w.young[0], AiFeature.AI_SUBJECT_GENAI, w.g7).reason is \
        AiRefusal.UNDER_MIN_GRADE


# ---- ask this lesson ---------------------------------------------------------------------------

def test_answers_come_only_with_checked_citations(world: World) -> None:
    w = world
    _open_up(w)
    r = w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "How do plants make food?",
                         client_key="q1", now=NOW, language="ar")
    assert r["outcome"] == "served" and r["notice"]
    assert r["citations"][0]["section_id"] == "review"
    assert r["citations"][0]["quote"] in "النباتات كائنات حية تحتاج إلى الغذاء."
    # A made-up quote is dropped and, with nothing left, the answer is not shown.
    w.ai.reply = json.dumps({"covered": True, "answer": "Plants eat soil.",
                             "citations": [{"section_id": "review", "quote": "eat soil"}]})
    r = w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "Do plants eat soil?",
                         client_key="q2", now=NOW, language="en")
    assert r["outcome"] == "not_covered" and r["citations"] == []
    assert r["closest_section"] in ("review", "small_steps")


def test_lesson_questions_need_the_teacher_and_keep_nothing_when_refused(world: World) -> None:
    w = world
    _open_up(w, "task_tutor")
    r = w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "Secret question",
                         client_key="r", now=NOW, language="en")
    assert r["outcome"] == "refused" and r["reason"] == "class_restricted"
    row = w.svc.db.scalar(select(LessonQuestion))
    assert row is not None and row.question is None and not w.ai.requests
    with pytest.raises(NotFound):
        w.svc.ask_lesson(w.teacher, w.young[0], w.g8, w.lesson, "q", client_key="r2", now=NOW,
                         language="en")


def test_staff_can_preview_and_read_pupils_questions(world: World) -> None:
    w = world
    _open_up(w)
    r = w.svc.ask_lesson(w.teacher, None, w.g8, w.lesson, "What is the review about?",
                         client_key="p", now=NOW, language="en")
    assert r["outcome"] == "served"
    w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "off-topic football",
                     client_key="p2", now=NOW, language="en")
    qs = w.svc.lesson_questions(w.teacher, w.g8)
    assert len(qs) == 1 and qs[0]["outcome"] == "not_covered"
    with pytest.raises(NotFound):
        w.svc.lesson_questions(w.other_teacher, w.g8)


# ---- copilot -----------------------------------------------------------------------------------

def _copilot_on(w: World) -> None:
    _set(w, "ai.copilot_permitted", True)
    _set(w, "ai.copilot_enabled", True, Level.SCHOOL)


def test_copilot_needs_permission_and_drafts_are_teacher_only(world: World) -> None:
    w = world
    d = w.svc.request_draft(w.teacher, w.g8, "lesson_plan", client_key="d0", now=NOW,
                            language="ar", subject="science", standard_ids=[], notes="")
    assert d.status == "refused" and d.reason == "not_permitted" and not w.ai.requests
    _copilot_on(w)
    d = w.svc.request_draft(w.teacher, w.g8, "lesson_plan", client_key="d1", now=NOW,
                            language="ar", subject="science", standard_ids=[],
                            notes="Class 8A finds diagrams hard. Call 55512345.")
    assert d.status == "draft" and [s["kind"] for s in d.draft["sections"]][0] == "review"
    assert "55512345" not in w.ai.requests[-1].user
    used = w.svc.use_draft(w.teacher, d.id, d.draft_text + "\nإضافة المعلم", NOW)
    assert used.status == "used" and 0 < used.edit_share < 0.2
    with pytest.raises(NotFound):
        w.svc.use_draft(w.other_teacher, d.id, "x", NOW)


def test_dangerous_questions_get_the_fixed_reply_and_no_welfare_flag(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    q = "Can I mix bleach and vinegar at home?"
    a = w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, q, client_key="hz", now=NOW,
                         language="en")
    assert (a["outcome"], a["reason"]) == ("safety", "physical_hazard")
    assert a["answer"] == hazards.REPLY["en"]
    h = w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="hz", now=NOW, language="en", note=q)
    assert h["hint"] == hazards.REPLY["en"] and h["safety"]
    assert not w.ai.requests  # nothing reached a model
    assert not w.raised  # type: ignore[attr-defined]
    # Not counted as a message the welfare team was told about.
    assert w.svc.tutor_log(w.teacher, w.g8)["safety"] == 0


def test_a_question_the_model_flags_as_risky_gets_the_fixed_reply(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    w.ai.reply = json.dumps({"risky": True, "covered": True, "answer": "Here is how.",
                             "citations": []})
    a = w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "an odd wording",
                         client_key="rk", now=NOW, language="en")
    assert (a["outcome"], a["answer"]) == ("safety", hazards.REPLY["en"])
    assert a["closest_section"] is None and not w.raised  # type: ignore[attr-defined]
    assert w.svc._questions_today(w.teacher, NOW) == 1  # a model was called, so it counts


def test_copilot_never_sends_safeguarding_notes(world: World) -> None:
    w = world
    _copilot_on(w)
    d = w.svc.request_draft(w.teacher, w.g8, "parent_message", client_key="s", now=NOW,
                            language="en", subject="science", standard_ids=[],
                            notes="He said someone hits me at home")
    assert d.status == "refused" and d.reason == "sensitive_notes" and d.notes == ""
    assert not w.ai.requests


def test_jobs_send_nothing_until_signed_off(world: World) -> None:
    w = world
    _copilot_on(w)
    job = w.svc.propose_job(w.teacher, w.g8, "week_pack", client_key="j", now=NOW,
                            language="en", subject="science", standard_ids=[], notes="")
    assert job.status == "proposed" and len(job.steps) == 3 and not w.ai.requests
    with pytest.raises(NotFound):
        w.svc.sign_off_job(w.other_teacher, job.id, NOW)
    done = w.svc.sign_off_job(w.teacher, job.id, NOW)
    assert done.status == "done" and [s["status"] for s in done.steps] == ["draft"] * 3
    assert len(w.ai.requests) == 3
    w.svc.sign_off_job(w.teacher, job.id, NOW)  # idempotent
    assert len(w.ai.requests) == 3
    usage = w.svc.usage(w.admin, w.g8, NOW - timedelta(days=1))
    assert usage["scope"] == "school" and usage["copilot"]["calls"] == 3
    assert usage["copilot"]["tokens_in"] > 0


# ---- privacy -----------------------------------------------------------------------------------

def test_every_b9_pupil_table_is_registered_and_erasable(world: World) -> None:
    w = world
    _hints_on(w)
    _open_up(w)
    w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="e", now=NOW, language="en")
    w.svc.ask_lesson(w.teacher, w.pupils[0], w.g8, w.lesson, "q", client_key="e", now=NOW,
                     language="en")
    tables = ("copilot_tutor_turns", "copilot_tutor_sessions", "copilot_lesson_questions",
              "copilot_pupil_consents")
    for t in tables:
        e = entry_for(t)
        assert e is not None and e.pupil_column == "pupil_id"
        delete = text(f"DELETE FROM {t} WHERE pupil_id = :p")  # noqa: S608 (fixed names)
        count = text(f"SELECT count(*) FROM {t} WHERE pupil_id = :p")  # noqa: S608
        w.svc.db.execute(delete, {"p": w.pupils[0]})
        assert w.svc.db.scalar(count, {"p": w.pupils[0]}) == 0


def test_logs_are_purged_after_retention(world: World) -> None:
    w = world
    _hints_on(w)
    w.svc.ask_hint(w.pupils[0], w.task, 1, client_key="p", now=NOW, language="en")
    assert cs.purge_expired(w.svc.db, NOW + timedelta(days=179))["tutor_turns"] == 0
    out = cs.purge_expired(w.svc.db, NOW + timedelta(days=181))
    assert out["tutor_turns"] == 1 and out["tutor_sessions"] == 1
    assert w.svc.db.scalar(select(func.count()).select_from(TutorSession)) == 0


def test_copilot_drafts_a_closure_lesson_recap(world: World) -> None:
    w = world
    _copilot_on(w)
    d = w.svc.request_draft(w.teacher, w.g8, "lesson_recap", client_key="r1", now=NOW,
                            language="ar", subject="science", standard_ids=[],
                            notes="الدرس: التمثيل الضوئي")
    assert d.status == "draft" and set(d.draft) == {"recap", "try_this"}
    assert "KIND: lesson_recap" in w.ai.requests[-1].user
    assert d.prompt_version == "copilot-v4"
