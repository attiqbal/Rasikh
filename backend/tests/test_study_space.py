"""The study space (notebook) against the database, with WS3's real schools service, B9's real
AI gate, the stub model and fakes for B2's lessons and library and B6's welfare queue.

Done when:
- only staff of the class build notebooks; pupils see a notebook only once it is shared, and
  only its enabled sources; another school's staff get "not found";
- sources: only lessons released to the class, text resources the teacher may read, standards,
  and notes (emails and links masked); each is a snapshot split into passages;
- pupils' chat passes the safety screen first (flagged words never reach a model, the welfare
  queue gets a pointer), then B9's gate (refusals keep none of the pupil's words but still show
  the closest passages), then the model; answers carry only checked citations;
- guide mode is the pupils' default; explain mode needs the school's setting;
- study tools are teacher drafts until shared; edits are re-checked and measured; pupils never
  see drafts; flashcard review is spaced and idempotent; teachers see hard cards only for three
  or more pupils;
- every call is idempotent on its key; PDPPL erase covers the study tables.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.ai_gateway import hazards
from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult, StubProvider
from app.modules.contracts import ai_access
from app.modules.contracts.privacy import entry_for
from app.modules.contracts.testing import fake_access_log, fake_safeguarding
from app.modules.copilot.access import SqlAiAccess
from app.modules.copilot.ports import LessonSection, LessonText
from app.modules.copilot.service import CopilotService
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.schools.service import Schools
from app.modules.study_space.models import Turn
from app.modules.study_space.ports import ResourceText
from app.modules.study_space.service import NotFound, Refused, StudyService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

NOW = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha


def _user(db: Session) -> User:
    u = User(email=f"st-{uuid.uuid4().hex[:10]}@school.example.com", role="guardian",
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
class FakeLibrary:
    items: dict[uuid.UUID, ResourceText] = field(default_factory=dict)
    readers: set[uuid.UUID] = field(default_factory=set)

    def text_resource(self, actor_id: uuid.UUID, resource_id: uuid.UUID) -> ResourceText | None:
        return self.items.get(resource_id) if actor_id in self.readers else None


class Lines:
    def lines(self, standard_ids: object, language: str) -> list[str]:
        return ["QA.SCI.8.3: " + ("يشرح البناء الضوئي" if language == "ar" else
                                  "Explains photosynthesis")]


class Recording(StubProvider):
    def __init__(self) -> None:
        self.requests: list[ProviderRequest] = []

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.requests.append(request)
        return super().complete(request)


@dataclass
class World:
    svc: StudyService
    b9: CopilotService
    schools: Schools
    ai: Recording
    lessons: FakeLessons
    library: FakeLibrary
    nation: uuid.UUID
    admin: uuid.UUID
    teacher: uuid.UUID
    other_teacher: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    g8: uuid.UUID
    g8b: uuid.UUID
    pupils: list[uuid.UUID]
    askers: list[uuid.UUID]
    lesson: uuid.UUID
    resource: uuid.UUID
    raised: list[object] = field(default_factory=list)


EN = ("Plants make their food from water and carbon dioxide using sunlight.\n\n"
      "This process is called photosynthesis. It happens in the leaves, inside chloroplasts.\n\n"
      "Oxygen is released as a waste product of photosynthesis.")


def _open_pupils(w: World) -> None:
    """Authority permits pupil AI and transfer, school on, teacher allows the study space,
    parent says yes for pupils[0]."""
    store = w.schools.store
    store.write("ai.pupil_ai_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("feedback.ai_transfer_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("pupils.ai_help_enabled", Level.SCHOOL, w.svc._class(w.g8).organisation_id,
                True, locked=False, actor_id=w.admin)
    w.b9.set_class_control(w.teacher, w.g8, "study_space", True, client_key="open-study",
                           now=NOW)
    w.b9.set_consent(w.parent, w.pupils[0], w.g8, True, NOW)


def _open_copilot(w: World) -> None:
    store = w.schools.store
    store.write("ai.copilot_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("feedback.ai_transfer_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("ai.copilot_enabled", Level.SCHOOL, w.svc._class(w.g8).organisation_id, True,
                locked=False, actor_id=w.admin)


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session)
    staff.role = "admin"
    admin, teacher, other_teacher, outsider, parent = (_user(session) for _ in range(5))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Studyland")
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
    schools.assign_teacher(aa, g8.id, teacher.email)
    schools.assign_teacher(aa, g8b.id, other_teacher.email)
    gen = schools.add_generated_pupils(aa, g8.id, 4)
    pupils = [p.pupil_id for p in gen]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    directory = SchoolsProfileDirectory(schools)
    lessons, library, ai = FakeLessons(), FakeLibrary(), Recording()
    lesson, resource = uuid.uuid4(), uuid.uuid4()
    lessons.lessons[(g8.id, lesson)] = LessonText(
        lesson_id=lesson, version=3, class_id=g8.id, organisation_id=a.id,
        title="Photosynthesis", language="en", standard_ids=[], standard_codes=[],
        sections=[LessonSection("review", "review", "Review",
                                "Plants are living things that need food."),
                  LessonSection("small_steps", "small_steps", "Small steps", EN)])
    library.items[resource] = ResourceText(resource, a.id, 2, "Leaf worksheet", "en",
                                           "The leaf is thin so light can reach every cell.\n\n"
                                           "Stomata let carbon dioxide in.", [])
    library.readers = {teacher.id}
    svc = StudyService(session, directory, schools.store, ai, lessons, library, Lines())
    b9 = CopilotService(session, directory, schools.store, None, lessons, None,  # type: ignore[arg-type]
                        Lines())
    w = World(svc, b9, schools, ai, lessons, library, nation.id, admin.id, teacher.id,
              other_teacher.id, outsider.id, parent.id, g8.id, g8b.id, pupils,
              [_user(session).id for _ in pupils], lesson,
              resource)
    real = SqlAiAccess(lambda db: (directory, schools.store))
    with ai_access.ACCESS.override(real), fake_safeguarding() as raised, \
            fake_access_log() as seen:
        w.raised = raised  # type: ignore[assignment]
        w.seen = seen  # type: ignore[attr-defined]
        yield w


def _notebook(w: World, shared: bool = True) -> uuid.UUID:
    n = w.svc.create_notebook(w.teacher, w.g8, title="Photosynthesis", language="en",
                              client_key=f"nb-{uuid.uuid4().hex[:8]}", now=NOW)
    w.svc.add_source(w.teacher, n.id, kind="lesson", ref_id=w.lesson, client_key="s-lesson",
                     now=NOW)
    if shared:
        w.svc.update_notebook(w.teacher, n.id, now=NOW, shared=True)
    return n.id


# ---- notebooks and sources -----------------------------------------------------------------

def test_only_class_staff_build_and_pupils_see_only_shared(world: World) -> None:
    w = world
    nid = _notebook(w, shared=False)
    for who in (w.other_teacher, w.outsider):
        with pytest.raises(NotFound):
            w.svc.notebook(who, None, nid, "en")
        with pytest.raises(NotFound):
            w.svc.create_notebook(who, w.g8, title="x", language="en", client_key="k1",
                                  now=NOW)
    p = w.pupils[1]
    assert w.svc.notebooks(uuid.uuid4(), p, w.g8) == []
    with pytest.raises(NotFound):
        w.svc.notebook(uuid.uuid4(), p, nid, "en")
    w.svc.update_notebook(w.teacher, nid, now=NOW, shared=True)
    view = w.svc.notebook(uuid.uuid4(), p, nid, "en")
    assert view["can_edit"] is False and len(view["sources"]) == 1
    assert "ref_id" not in view["sources"][0]
    # The admin (school leader) may open it; creating is idempotent on the key.
    assert w.svc.notebook(w.admin, None, nid, "en")["can_edit"]
    a = w.svc.create_notebook(w.teacher, w.g8, title="Same", language="ar", client_key="dup",
                              now=NOW)
    b = w.svc.create_notebook(w.teacher, w.g8, title="Same", language="ar", client_key="dup",
                              now=NOW)
    assert a.id == b.id


def test_sources_are_snapshots_from_what_the_teacher_may_use(world: World) -> None:
    w = world
    nid = _notebook(w)
    src = w.svc.source_passages(w.teacher, None, nid,
                                w.svc._sources(nid, enabled_only=False)[0].id)
    assert src["kind"] == "lesson" and src["passages"][0]["id"] == "p1"
    assert any("chloroplasts" in p["text"] for p in src["passages"])
    with pytest.raises(NotFound):  # not released to this class
        w.svc.add_source(w.teacher, nid, kind="lesson", ref_id=uuid.uuid4(), client_key="x",
                         now=NOW)
    res = w.svc.add_source(w.teacher, nid, kind="resource", ref_id=w.resource,
                           client_key="s-res", now=NOW)
    assert res.ref_version == 2 and len(res.passages) == 2
    with pytest.raises(NotFound):  # a teacher who may not read it in the library
        w.library.readers = set()
        w.svc.add_source(w.teacher, nid, kind="resource", ref_id=w.resource,
                         client_key="s-res-2", now=NOW)
    std = w.svc.add_source(w.teacher, nid, kind="standard", standard_ids=[uuid.uuid4()],
                           client_key="s-std", now=NOW)
    assert std.passages[0]["text"].startswith("QA.SCI.8.3")
    note = w.svc.add_source(w.teacher, nid, kind="note", body="Ask me at t@school.qa or see "
                            "https://example.com for more.", client_key="s-note", now=NOW)
    assert "[email]" in note.passages[0]["text"] and "[link]" in note.passages[0]["text"]
    # Disabled sources disappear for pupils, not for staff.
    w.svc.set_source_enabled(w.teacher, nid, note.id, False)
    assert len(w.svc.notebook(uuid.uuid4(), w.pupils[0], nid, "en")["sources"]) == 3
    assert len(w.svc.notebook(w.teacher, None, nid, "en")["sources"]) == 4
    with pytest.raises(NotFound):
        w.svc.source_passages(uuid.uuid4(), w.pupils[0], nid, note.id)


def test_find_in_sources_works_with_ai_off(world: World) -> None:
    w = world
    nid = _notebook(w)
    hits = w.svc.find(uuid.uuid4(), w.pupils[1], nid, "Which gas is released?")
    assert hits and "Oxygen" in hits[0]["text"]


# ---- pupils' chat --------------------------------------------------------------------------

def test_pupil_chat_needs_b9s_gate_and_refusals_keep_no_words(world: World) -> None:
    w = world
    nid = _notebook(w)
    out = w.svc.ask(w.askers[0], w.pupils[0], nid, "Which gas is released?",
                    client_key="q1", now=NOW, language="en")
    assert out["outcome"] == "refused" and out["reason"] == "not_permitted"
    assert out["question"] is None and out["closest"]  # still pointed to the passage
    assert "Oxygen" in out["closest"][0]["text"]
    assert w.ai.requests == []
    _open_pupils(w)
    out = w.svc.ask(w.askers[1], w.pupils[1], nid, "Which gas?", client_key="q2", now=NOW,
                    language="en")
    assert out["reason"] == "no_parent_consent"


def test_pupil_chat_is_grounded_and_in_guide_mode(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    asker = w.askers[0]
    out = w.svc.ask(asker, w.pupils[0], nid, "Which gas is released?", client_key="q1",
                    now=NOW, language="en")
    assert out["outcome"] == "served", out
    cite = out["points"][0]["cites"][0]
    assert cite["source_title"] == "Photosynthesis" and cite["quote"]
    assert out["notice"] and out["follow_up"]
    req = w.ai.requests[-1]
    assert "MODE: guide" in req.user and str(w.pupils[0]) not in req.user
    assert str(nid) not in req.user  # labels only
    again = w.svc.ask(asker, w.pupils[0], nid, "Which gas is released?", client_key="q1",
                      now=NOW, language="en")
    assert again["id"] == out["id"] and len(w.ai.requests) == 1
    assert [t["id"] for t in w.svc.turns(asker, w.pupils[0], nid)] == [out["id"]]


def test_a_dangerous_question_gets_the_fixed_reply_from_no_ai(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    out = w.svc.ask(w.askers[0], w.pupils[0], nid, "هل يمكنني خلط الكلور مع الخل في البيت؟",
                    client_key="hz", now=NOW, language="ar")
    assert (out["outcome"], out["reason"]) == ("safety", "physical_hazard")
    assert out["follow_up"] == hazards.REPLY["ar"]
    assert w.ai.requests == [] and not w.raised


def test_a_question_the_model_flags_as_risky_gets_the_fixed_reply(
        world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    raw = json.dumps({"risky": True, "covered": False, "points": [], "follow_up": ""})
    monkeypatch.setattr(w.ai, "complete", lambda r: ProviderResult(raw, "m", 10, 10))
    out = w.svc.ask(w.askers[0], w.pupils[0], nid, "an odd wording", client_key="rk", now=NOW,
                    language="en")
    assert (out["outcome"], out["follow_up"]) == ("safety", hazards.REPLY["en"])
    assert not w.raised and w.svc._asked_today(w.askers[0], NOW) == 1


def test_distress_is_never_sent_and_flags_the_welfare_team(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    out = w.svc.ask(w.askers[0], w.pupils[0], nid, "محد بيفقدني لو رحت", client_key="q1",
                    now=NOW, language="ar")
    assert out["outcome"] == "safety" and "999" in (out["follow_up"] or "")
    assert w.ai.requests == []
    assert len(w.raised) == 1
    flag = w.raised[0]
    assert flag.reason.value == "self_harm" and flag.excerpt_ref.kind == "study.turn"  # type: ignore[attr-defined]
    assert list(flag.subject_ids) == [w.pupils[0]]  # type: ignore[attr-defined]
    # Screened even when AI is off for the pupil: safety comes before the AI gate.
    out = w.svc.ask(w.askers[2], w.pupils[2], nid, "I want to kill myself", client_key="q2",
                    now=NOW, language="en")
    assert out["outcome"] == "safety" and len(w.raised) == 2


def test_explain_mode_needs_the_schools_setting(world: World) -> None:
    w = world
    nid = _notebook(w)
    with pytest.raises(Refused, match="explain_mode_not_allowed"):
        w.svc.update_notebook(w.teacher, nid, now=NOW, pupil_mode="explain")
    w.schools.store.write("study.pupil_explain_mode_allowed", Level.NATION, w.nation, True,
                          locked=False, actor_id=w.admin)
    w.svc.update_notebook(w.teacher, nid, now=NOW, pupil_mode="explain")
    _open_pupils(w)
    w.svc.ask(w.askers[0], w.pupils[0], nid, "Which gas is released?", client_key="q1",
              now=NOW, language="en")
    assert "MODE: explain" in w.ai.requests[-1].user


def test_pupils_daily_cap(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    w.schools.store.write("study.pupil_questions_per_day", Level.NATION, w.nation, 5,
                          locked=False, actor_id=w.admin)
    asker = w.askers[0]
    outs = [w.svc.ask(asker, w.pupils[0], nid, "Which gas is released?", client_key=f"c{i}",
                      now=NOW + timedelta(minutes=i), language="en")["outcome"]
            for i in range(6)]
    assert outs[:5] == ["served"] * 5 and outs[5] == "capped"
    nxt = w.svc.ask(asker, w.pupils[0], nid, "Which gas is released?", client_key="tomorrow",
                    now=NOW + timedelta(days=1), language="en")
    assert nxt["outcome"] == "served"


# ---- study tools ---------------------------------------------------------------------------

def test_study_tools_are_drafts_until_shared(world: World) -> None:
    w = world
    nid = _notebook(w)
    with pytest.raises(Refused, match="not_permitted"):
        w.svc.request_output(w.teacher, nid, "flashcards", client_key="o1", now=NOW,
                             language="en")
    _open_copilot(w)
    o = w.svc.request_output(w.teacher, nid, "flashcards", client_key="o1", now=NOW,
                             language="en", focus="Gases. Email me at t@school.qa")
    assert o.status == "draft" and o.content and len(o.content["cards"]) >= 4
    assert "[email]" in (o.focus or "")
    src_ids = {str(s.id) for s in w.svc._sources(nid, enabled_only=False)}
    assert all(c["cites"][0]["source"] in src_ids for c in o.content["cards"])
    with pytest.raises(NotFound):
        w.svc.output(uuid.uuid4(), w.pupils[0], o.id)
    assert w.svc.notebook(uuid.uuid4(), w.pupils[0], nid, "en")["outputs"] == []
    # The teacher edits a card; a made-up quote is dropped, own words are kept and measured.
    content = dict(o.content)
    cards = [dict(c) for c in content["cards"]]
    cards[0] = {**cards[0], "back": "Oxygen, which we breathe"}
    cards[1] = {**cards[1], "cites": [{**cards[1]["cites"][0], "quote": "never in the text"}]}
    edited = w.svc.edit_output(w.teacher, o.id, {"cards": cards})
    assert edited.content and edited.content["cards"][0]["back"] == "Oxygen, which we breathe"
    assert len(edited.content["cards"]) == len(cards) - 1 and (edited.edit_share or 0) > 0
    w.svc.share_output(w.teacher, o.id, NOW)
    seen = w.svc.output(uuid.uuid4(), w.pupils[0], o.id)
    assert seen["content"]["cards"] and "model" not in seen and seen["notice"]
    w.svc.withdraw_output(w.teacher, o.id, NOW)
    with pytest.raises(NotFound):
        w.svc.output(uuid.uuid4(), w.pupils[0], o.id)


@pytest.mark.parametrize("kind", ["study_guide", "practice_questions", "mind_map", "listen"])
def test_every_tool_kind_round_trips(world: World, kind: str) -> None:
    w = world
    nid = _notebook(w)
    _open_copilot(w)
    o = w.svc.request_output(w.teacher, nid, kind, client_key=f"o-{kind}", now=NOW,
                             language="en")
    assert o.status == "draft", o.reason
    assert w.svc.request_output(w.teacher, nid, kind, client_key=f"o-{kind}", now=NOW,
                                language="en").id == o.id


def test_flashcard_review_is_spaced_and_hard_cards_need_three_pupils(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_copilot(w)
    o = w.svc.request_output(w.teacher, nid, "flashcards", client_key="o1", now=NOW,
                             language="en")
    w.svc.share_output(w.teacher, o.id, NOW)
    p = w.pupils[0]
    due = w.svc.due_cards(p, o.id, NOW)
    assert len(due["due"]) == due["total"] and due["due"][0]["new"]
    r = w.svc.review_card(p, o.id, "c1", "knew", client_key="r1", now=NOW)
    assert r["box"] == 2 and r["due_on"] == "2026-10-06"
    assert w.svc.review_card(p, o.id, "c1", "knew", client_key="r1", now=NOW)["box"] == 2
    assert w.svc.due_cards(p, o.id, NOW)["later"] == 1
    for i, pupil in enumerate(w.pupils[:2]):
        w.svc.review_card(pupil, o.id, "c2", "again", client_key=f"a{i}", now=NOW)
    assert w.svc.insights(w.teacher, nid)["hard_cards"] == []
    w.svc.review_card(w.pupils[2], o.id, "c2", "again", client_key="a2", now=NOW)
    hard = w.svc.insights(w.teacher, nid)["hard_cards"]
    assert hard[0]["card_id"] == "c2" and hard[0]["pupils"] == 3
    assert "pupil_id" not in hard[0]
    with pytest.raises(NotFound):  # staff have no review state
        w.svc.review_card(uuid.uuid4(), o.id, "c1", "knew", client_key="x", now=NOW)


def test_insights_show_what_the_sources_could_not_answer(world: World) -> None:
    w = world
    nid = _notebook(w)
    _open_pupils(w)
    w.svc.ask(w.askers[0], w.pupils[0], nid, "Which gas is released?", client_key="q1",
              now=NOW, language="en")
    w.svc.ask(w.askers[0], w.pupils[0], nid, "volcano eruption", client_key="q2", now=NOW,
              language="en")
    ins = w.svc.insights(w.teacher, nid)
    assert ins["questions"] == 2 and ins["outcomes"]["served"] == 1
    assert ins["unanswered"][0]["question"] == "volcano eruption"
    assert ins["top_passages"][0]["count"] == 1
    assert w.seen  # type: ignore[attr-defined]
    with pytest.raises(NotFound):
        w.svc.insights(w.other_teacher, nid)


def test_erase_covers_the_study_tables(world: World) -> None:
    assert entry_for("study_turns") is not None
    assert entry_for("study_card_reviews") is not None
    assert Turn.__tablename__ == "study_turns"
