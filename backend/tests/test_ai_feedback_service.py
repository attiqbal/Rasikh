"""Teacher-approved AI feedback against the database, with in-memory stand-ins for WS3's
directory and settings store.

Done when: AI is off unless the authority permits it and the school switches it on; a pupil or
parent never sees an unreleased draft; every AI request, refusals included, is logged without the
text; writing that may disclose harm is never sent; staff of another class or school cannot reach
the work; releases are idempotent and measured against the AI draft; erasure removes it all.
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult, StubProvider
from app.modules.feedback import service as fsvc
from app.modules.feedback.models import AIConsent, AIRequest, Feedback, Submission
from app.modules.feedback.service import FeedbackService, Forbidden, NotFound, Refused
from app.modules.identity.models import User
from app.modules.policy.registry import Value
from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain, SettingChange
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level

NOW = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # 09:00 in Doha
NATION, SCHOOL, OTHER_SCHOOL, CLASS, CLASS_B = (uuid.uuid4() for _ in range(5))
AR_WORK = ("في الصباح الباكر خرجتُ مع جدي إلى البحر. كانت الأمواج هادئة والسماء صافية. "
           "راسلني على ali@example.com")


@dataclass
class FakeDirectory:
    memberships: dict[uuid.UUID, list[Membership]] = field(default_factory=dict)
    klasses: dict[uuid.UUID, SchoolClass] = field(default_factory=dict)
    rosters: dict[uuid.UUID, list[uuid.UUID]] = field(default_factory=dict)
    parents: set[tuple[uuid.UUID, uuid.UUID]] = field(default_factory=set)

    def memberships_for(self, person_id: uuid.UUID) -> Sequence[Membership]:
        return self.memberships.get(person_id, [])

    def school_class(self, class_id: uuid.UUID) -> SchoolClass | None:
        return self.klasses.get(class_id)

    def scope_chain(self, class_id: uuid.UUID) -> ScopeChain:
        c = self.klasses[class_id]
        return ScopeChain(nation=NATION, school=c.organisation_id, klass=class_id)

    def pupils_in(self, class_id: uuid.UUID) -> Sequence[uuid.UUID]:
        return self.rosters.get(class_id, [])

    def is_parent_of(self, parent_id: uuid.UUID, pupil_id: uuid.UUID) -> bool:
        return (parent_id, pupil_id) in self.parents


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


class Recording(StubProvider):
    """The stub, keeping every request so tests can see exactly what was sent."""

    def __init__(self) -> None:
        self.requests: list[ProviderRequest] = []

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.requests.append(request)
        return super().complete(request)


@dataclass
class World:
    svc: FeedbackService
    dirs: FakeDirectory
    store: FakeStore
    ai: Recording
    teacher: uuid.UUID
    other_teacher: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]


def _user(db: Session, tag: str) -> uuid.UUID:
    u = User(email=f"ws13-{uuid.uuid4().hex[:8]}-{tag}@example.test", role="student")
    db.add(u)
    db.flush()
    return u.id


@pytest.fixture
def world(session: Session) -> World:
    teacher, other_teacher, outsider, parent = (_user(session, t) for t in "tTop")
    pupils = [_user(session, f"p{i}") for i in range(3)]
    dirs = FakeDirectory()
    dirs.klasses[CLASS] = SchoolClass(CLASS, SCHOOL, "5A", 5)
    dirs.klasses[CLASS_B] = SchoolClass(CLASS_B, SCHOOL, "5B", 5)
    dirs.rosters[CLASS] = pupils
    dirs.memberships[teacher] = [Membership(teacher, SCHOOL, Role.TEACHER, Level.CLASS, CLASS)]
    dirs.memberships[other_teacher] = [Membership(other_teacher, SCHOOL, Role.TEACHER,
                                                  Level.CLASS, CLASS_B)]
    dirs.memberships[outsider] = [Membership(outsider, OTHER_SCHOOL, Role.TEACHER, Level.SCHOOL,
                                             OTHER_SCHOOL)]
    dirs.parents.add((parent, pupils[0]))
    store, ai = FakeStore(), Recording()
    return World(FeedbackService(session, dirs, store, ai), dirs, store, ai, teacher,
                 other_teacher, outsider, parent, pupils)


def _ai_on(w: World, consent: bool = True) -> None:
    """Authority permission and transfer permission, school switch on, and (by default) every
    pupil's parent has said yes."""
    w.store.values[("feedback.ai_permitted", Level.NATION)] = True
    w.store.values[("feedback.ai_transfer_permitted", Level.NATION)] = True
    w.store.values[("feedback.ai_drafts_enabled", Level.SCHOOL)] = True
    if consent:
        for p in w.pupils:
            linked = (w.parent, p) in w.dirs.parents
            w.dirs.parents.add((w.parent, p))  # stands in for each pupil's own parent
            w.svc.set_ai_consent(w.parent, p, CLASS, True, NOW - timedelta(days=1))
            if not linked:
                w.dirs.parents.discard((w.parent, p))


def _task(w: World, language: str = "ar") -> uuid.UUID:
    return w.svc.set_task(
        w.teacher, CLASS, client_key=f"t-{language}", subject="arabic", language=language,
        title="يوم مع جدي" if language == "ar" else "A day with grandad",
        instructions="اكتب قصة قصيرة عن يوم مع أحد أفراد أسرتك.",
        criteria=["أستخدم أدوات الربط", "أصف المكان بالحواس"]).id


def _submit(w: World, task: uuid.UUID, pupil: int = 0, text: str = AR_WORK,
            key: str = "s1") -> Submission:
    return w.svc.submit(w.pupils[pupil], task, text, client_key=key, now=NOW)


def test_ai_is_off_until_the_authority_permits_and_the_school_switches_it_on(
        world: World, session: Session) -> None:
    w = world
    s = _submit(w, _task(w))
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert (r.outcome, r.reason, r.feedback) == ("refused", "not_permitted", None)
    w.store.values[("feedback.ai_permitted", Level.NATION)] = True
    assert w.svc.request_ai_draft(w.teacher, s.id, NOW).reason == "not_enabled"
    # A school cannot switch it on without the authority's permission.
    del w.store.values[("feedback.ai_permitted", Level.NATION)]
    w.store.values[("feedback.ai_drafts_enabled", Level.SCHOOL)] = True
    assert w.svc.request_ai_draft(w.teacher, s.id, NOW).reason == "not_permitted"
    assert w.ai.requests == []
    logged = session.scalars(select(AIRequest).where(AIRequest.submission_id == s.id)).all()
    assert [x.outcome for x in logged] == ["refused"] * 3
    assert all(x.chars_sent == 0 and x.fields_sent == [] for x in logged)
    _ai_on(w)
    assert w.svc.ai_status(w.teacher, CLASS, NOW)["available"] is True
    assert w.svc.request_ai_draft(w.teacher, s.id, NOW).outcome == "served"


def test_writing_goes_abroad_only_with_recorded_transfer_permission(world: World) -> None:
    w = world
    _ai_on(w)
    del w.store.values[("feedback.ai_transfer_permitted", Level.NATION)]
    s = _submit(w, _task(w))
    assert w.svc.ai_status(w.teacher, CLASS, NOW)["reason"] == "no_transfer_permission"
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert (r.outcome, r.reason) == ("refused", "no_transfer_permission") and w.ai.requests == []
    w.svc.model_in_qatar = True  # a model hosted in Qatar needs no transfer permission
    assert w.svc.request_ai_draft(w.teacher, s.id, NOW).outcome == "served"


def test_each_pupil_needs_a_parents_yes_and_a_no_stops_drafts(world: World) -> None:
    w = world
    _ai_on(w, consent=False)
    s = _submit(w, _task(w))
    assert w.svc.ai_status(w.teacher, CLASS, NOW)["parent_consent_needed"] is True
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert (r.outcome, r.reason) == ("refused", "no_parent_consent")
    assert w.svc.ai_consent(w.teacher, w.pupils[0], CLASS) is None
    with pytest.raises(Forbidden):  # only the pupil's own parent decides
        w.svc.set_ai_consent(w.teacher, w.pupils[0], CLASS, True, NOW)
    with pytest.raises(Forbidden):
        w.svc.set_ai_consent(w.parent, w.pupils[1], CLASS, True, NOW)
    first = w.svc.set_ai_consent(w.parent, w.pupils[0], CLASS, True, NOW)
    assert w.svc.set_ai_consent(w.parent, w.pupils[0], CLASS, True, NOW).id == first.id
    assert w.svc.request_ai_draft(w.teacher, s.id, NOW).outcome == "served"
    w.svc.set_ai_consent(w.parent, w.pupils[0], CLASS, False, NOW + timedelta(hours=1))
    assert w.svc.ai_consent(w.parent, w.pupils[0], CLASS) is False
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW + timedelta(hours=2), fresh=True)
    assert (r.outcome, r.reason) == ("refused", "no_parent_consent")
    # An authority may turn the consent requirement off; the default is on.
    w.store.values[("feedback.ai_needs_parent_consent", Level.NATION)] = False
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW + timedelta(hours=2), fresh=True)
    assert r.outcome == "served"


def test_only_the_masked_brief_is_sent_and_the_log_holds_no_text(world: World,
                                                                  session: Session) -> None:
    w = world
    _ai_on(w)
    s = _submit(w, _task(w))
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert r.outcome == "served" and r.feedback is not None
    (req,) = w.ai.requests
    sent = req.system + req.user
    assert "ali@example.com" not in sent and "[email]" in sent
    for secret in (str(w.pupils[0]), str(CLASS), str(SCHOOL), "5A"):
        assert secret not in sent
    preview = w.svc.ai_payload_preview(w.teacher, s.id)
    assert preview["user"] == req.user and preview["will_send"] is True
    log = session.get(AIRequest, r.request_id)
    assert log is not None and log.masked_count == 1 and log.chars_sent == len(sent)
    assert log.prompt_version == "feedback-draft-v1" and log.model == "stub-1"
    cols = {c.key for c in inspect(AIRequest).columns}
    assert not cols & {"text", "prompt", "reply", "body", "pupil_id"}


def test_pupils_and_parents_see_only_released_feedback(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w)
    s = _submit(w, task)
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert r.feedback is not None and r.feedback.status == "ai_draft"
    view = w.svc.pupil_view(w.pupils[0], task, NOW)
    assert view["drafts"][0]["feedback"] is None
    assert "ai_draft" not in json.dumps(view, default=str)
    assert w.svc.parent_view(w.parent, w.pupils[0], task)["drafts"][0]["feedback"] is None
    draft_text = r.feedback.ai_draft_text
    assert draft_text and "ما أحسنت فيه" in draft_text
    w.svc.release(w.teacher, s.id, draft_text, client_key="rel-1", now=NOW + timedelta(hours=2))
    view = w.svc.pupil_view(w.pupils[0], task, NOW + timedelta(hours=3))
    assert view["drafts"][0]["feedback"] == draft_text
    assert view["drafts"][0]["ai_assisted"] is True
    assert w.svc.parent_view(w.parent, w.pupils[0], task)["drafts"][0]["feedback"] == draft_text
    with pytest.raises(Forbidden):
        w.svc.parent_view(w.parent, w.pupils[1], task)
    with pytest.raises(Forbidden):
        w.svc.pupil_view(w.pupils[0], _task_b(w), NOW)


def _task_b(w: World) -> uuid.UUID:
    return w.svc.set_task(w.other_teacher, CLASS_B, client_key="b", subject="arabic",
                          language="ar", title="B", instructions="B", criteria=["B"]).id


def test_staff_of_another_class_or_school_cannot_reach_the_work(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w)
    s = _submit(w, task)
    for who in (w.other_teacher, w.outsider, w.pupils[0], w.parent):
        with pytest.raises((NotFound, Forbidden)):
            w.svc.request_ai_draft(who, s.id, NOW)
        with pytest.raises((NotFound, Forbidden)):
            w.svc.release(who, s.id, "x", client_key="x", now=NOW)
        with pytest.raises((NotFound, Forbidden)):
            w.svc.ai_payload_preview(who, s.id)
        with pytest.raises((NotFound, Forbidden)):
            w.svc.class_queue(who, task)
    with pytest.raises(Forbidden):
        w.svc.submit(w.pupils[0], _task_b(w), "نص", client_key="z", now=NOW)
    with pytest.raises(Forbidden):
        w.svc.set_task(w.pupils[0], CLASS, client_key="p", subject="arabic", language="ar",
                       title="t", instructions="i", criteria=["c"])


def test_writing_that_may_disclose_harm_is_never_sent_and_comes_first(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w)
    _submit(w, task, 0)
    s = _submit(w, task, 1, text="كتبتُ عن البحر لكن أبي يضربني كل ليلة.", key="h")
    assert s.safeguarding_flag is True
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert (r.outcome, r.reason) == ("refused", "safeguarding") and w.ai.requests == []
    assert w.svc.ai_payload_preview(w.teacher, s.id)["will_send"] is False
    queue = w.svc.class_queue(w.teacher, task)
    assert queue[0]["submission_id"] == s.id and queue[0]["safeguarding_flag"] is True
    # The teacher can always write feedback themselves.
    fb = w.svc.release(w.teacher, s.id, "شكرًا لأنك كتبت. سأتحدث معك اليوم.", client_key="r",
                       now=NOW)
    assert fb.origin == "teacher" and fb.edit_share is None


def test_release_is_idempotent_measured_and_keeps_history(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w)
    s = _submit(w, task)
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert r.feedback is not None and r.feedback.ai_draft_text
    again = w.svc.request_ai_draft(w.teacher, s.id, NOW)  # same draft, no second call
    assert again.request_id == r.request_id and len(w.ai.requests) == 1
    edited = r.feedback.ai_draft_text.replace("بداية واضحة", "بداية موفقة وواضحة")
    a = w.svc.release(w.teacher, s.id, edited, client_key="k1", now=NOW + timedelta(hours=1))
    b = w.svc.release(w.teacher, s.id, edited, client_key="k1", now=NOW + timedelta(hours=5))
    assert a.id == b.id and b.version == 1 and b.released_at == NOW + timedelta(hours=1)
    assert b.origin == "ai_edited" and b.edit_share is not None and 0 < b.edit_share < 0.2
    with pytest.raises(Refused):
        w.svc.request_ai_draft(w.teacher, s.id, NOW)
    c = w.svc.release(w.teacher, s.id, "نص جديد تمامًا", client_key="k2", now=NOW)
    assert c.version == 2 and c.previous[0]["body"] == edited and c.edit_share
    assert c.edit_share > 0.5


def test_pupil_redrafts_only_after_feedback(world: World) -> None:
    w = world
    task = _task(w)
    s1 = _submit(w, task, key="a")
    same = w.svc.submit(w.pupils[0], task, "مسودة معدلة", client_key="b", now=NOW)
    assert same.id == s1.id and same.text == "مسودة معدلة"  # replaced before the teacher starts
    assert w.svc.submit(w.pupils[0], task, "مكرر", client_key="b", now=NOW).id == s1.id
    _ai_on(w)
    w.svc.request_ai_draft(w.teacher, s1.id, NOW)
    with pytest.raises(Refused):
        w.svc.submit(w.pupils[0], task, "مسودة ثانية", client_key="c", now=NOW)
    w.svc.release(w.teacher, s1.id, "أحسنت. أضف وصفًا للأصوات.", client_key="r1", now=NOW)
    s2 = w.svc.submit(w.pupils[0], task, "مسودة ثانية", client_key="c", now=NOW)
    assert s2.draft_no == 2
    w.svc.release(w.teacher, s2.id, "تحسن واضح.", client_key="r2", now=NOW)
    s3 = w.svc.submit(w.pupils[0], task, "مسودة ثالثة", client_key="d", now=NOW)
    w.svc.release(w.teacher, s3.id, "ممتاز.", client_key="r3", now=NOW)
    with pytest.raises(Refused):
        w.svc.submit(w.pupils[0], task, "رابعة", client_key="e", now=NOW)


def test_daily_cap_per_class(world: World, session: Session) -> None:
    w = world
    _ai_on(w)
    w.store.values[("feedback.ai_drafts_per_class_per_day", Level.SCHOOL)] = 5
    task = _task(w)
    s = _submit(w, task)
    for _ in range(5):
        assert w.svc.request_ai_draft(w.teacher, s.id, NOW, fresh=True).outcome == "served"
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW, fresh=True)
    assert (r.outcome, r.reason) == ("capped", "daily_cap")
    assert w.svc.ai_status(w.teacher, CLASS, NOW)["reason"] == "daily_cap"
    tomorrow = NOW + timedelta(days=1)
    assert w.svc.request_ai_draft(w.teacher, s.id, tomorrow, fresh=True).outcome == "served"


def test_english_task_gets_an_english_draft(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w, "en")
    s = _submit(w, task, text="I walked with my grandfather to the sea. The waves were calm.")
    r = w.svc.request_ai_draft(w.teacher, s.id, NOW)
    assert r.outcome == "served" and r.feedback is not None
    assert r.feedback.ai_draft_text and "What went well" in r.feedback.ai_draft_text


def test_class_summary_counts_without_naming_pupils(world: World) -> None:
    w = world
    _ai_on(w)
    task = _task(w)
    subs = [_submit(w, task, i, key=f"s{i}") for i in range(3)]
    drafts = [w.svc.request_ai_draft(w.teacher, s.id, NOW).feedback for s in subs[:2]]
    assert drafts[0] is not None and drafts[1] is not None
    assert drafts[0].ai_draft_text and drafts[1].ai_draft_text
    later = NOW + timedelta(hours=4)
    w.svc.release(w.teacher, subs[0].id, drafts[0].ai_draft_text, client_key="a", now=later)
    w.svc.release(w.teacher, subs[1].id, "كتبتُ ملاحظاتي بنفسي هنا.", client_key="b", now=later)
    w.svc.release(w.teacher, subs[2].id, "أحسنت.", client_key="c", now=later)
    out = w.svc.class_summary(w.teacher, CLASS)
    assert out["ai_requests"] == {"served": 2}
    assert (out["released"], out["released_from_ai"], out["unchanged"], out["heavy_edits"],
            out["teacher_only"]) == (3, 2, 1, 1, 1)
    assert out["median_hours_to_feedback"] == 4.0
    assert not any(str(p) in json.dumps(out, default=str) for p in w.pupils)
    with pytest.raises(Forbidden):
        w.svc.class_summary(w.other_teacher, CLASS)


def test_task_rules(world: World) -> None:
    w = world
    t = _task(w)
    assert _task(w) == t  # idempotent by client key
    for bad in ({"subject": "astrology"}, {"language": "fr"}, {"criteria": []},
                {"criteria": [str(i) for i in range(7)]}):
        args = {"client_key": uuid.uuid4().hex, "subject": "arabic", "language": "ar",
                "title": "t", "instructions": "i", "criteria": ["c"]} | bad
        with pytest.raises(Refused):
            w.svc.set_task(w.teacher, CLASS, **args)  # type: ignore[arg-type]


def test_erasure_removes_writing_feedback_and_log(world: World, session: Session) -> None:
    w = world
    _ai_on(w)
    s = _submit(w, _task(w))
    w.svc.request_ai_draft(w.teacher, s.id, NOW)
    fsvc.erase_pupil(session, w.pupils[0])
    assert session.scalars(select(Submission).where(Submission.pupil_id == w.pupils[0])).all() \
        == []
    assert session.scalars(select(Feedback).where(Feedback.submission_id == s.id)).all() == []
    assert session.scalars(select(AIRequest).where(AIRequest.submission_id == s.id)).all() == []
    assert session.scalars(select(AIConsent).where(AIConsent.pupil_id == w.pupils[0])).all() \
        == []


def test_no_mark_column_anywhere() -> None:
    from app.modules.feedback import models

    for m in (models.WritingTask, models.Submission, models.Feedback, models.AIRequest,
              models.AIConsent):
        cols = {c.key for c in inspect(m).columns}
        assert not cols & {"score", "mark", "band", "grade", "points", "reportable", "level"}
