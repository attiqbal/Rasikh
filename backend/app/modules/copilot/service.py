"""The teacher-controlled AI layer (Rasikh 2031, B9): the only way the API uses it.

Rules kept by code, each with a test (tests/test_copilot_*.py):
- D4: AI reaches pupils only where the authority permits it, the school switches it on and the
  class's teacher allows it for that feature; pupils below the minimum grade (Grade 8 by default,
  so no one under 13) and pupils without a parent's yes never meet it.
- Design rule 7: pupils meet AI only inside a set task, one hint at a time (levels 1 to 3, one
  level up at a time), never the answer; the tutor is off in supervised work and closed tasks;
  the teacher's own hints are shown when AI is off, capped or fails; every turn is logged for
  the teacher.
- Ask-this-lesson answers only from the released lesson, and only with citations code has
  checked against the lesson.
- Design rule 6: copilot output is a draft; nothing reaches a pupil or parent until the teacher
  uses it, and we measure how much they changed.
- Safeguarding: words that may disclose harm are never sent to an AI; the pupil sees a safe
  message and a flag goes to the welfare queue (contracts.safeguarding) with a pointer, not a
  copy.
- MCIT AI principles: every AI output carries its notice, every call is logged with model,
  prompt version and tokens (compute report), and every feature has a named owner (features.py).

Every call names the acting person and is authorised by memberships and rosters (invariant 7).
State changes carry a client key and are idempotent (invariant 6). `now` is the server's.
"""

import difflib
import statistics
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import copilot_drafts as cd
from app.modules.ai_gateway import hazards, safety_screen
from app.modules.ai_gateway import lesson_answers as la
from app.modules.ai_gateway import task_hints as th
from app.modules.ai_gateway.feedback_drafts import mask_work, mentions_harm
from app.modules.ai_gateway.provider import AIProvider
from app.modules.contracts import safeguarding as sg
from app.modules.contracts.ai_access import AiDecision, AiFeature, ai_allowed
from app.modules.contracts.privacy import log_access
from app.modules.copilot import access
from app.modules.copilot import settings as cs
from app.modules.copilot.features import notice
from app.modules.copilot.models import (
    ClassControl,
    CopilotDraft,
    CopilotJob,
    LessonQuestion,
    PupilAiConsent,
    TaskAiSetting,
    TutorSession,
    TutorTurn,
)
from app.modules.copilot.ports import (
    Directory,
    LessonSource,
    LessonText,
    StandardLines,
    TaskSource,
)
from app.modules.policy.registry import Value
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
DOHA = timezone(timedelta(hours=3))
LANGS = ("ar", "en")
MAX_HINTS = 3
MAX_WITHHELD = 10
MAX_NOTE = th.MAX_NOTE_CHARS
MAX_QUESTION = la.MAX_QUESTION_CHARS
LIGHT_EDIT = 0.2
AI_OUTCOMES = ("served", "fell_back")  # turns where a model was called
# Multi-step copilot jobs: fixed templates (code decides the steps, never a model).
JOB_TEMPLATES: dict[str, tuple[str, ...]] = {
    "lesson_and_task": ("lesson_plan", "differentiated_task"),
    "week_pack": ("lesson_plan", "differentiated_task", "parent_message"),
    "parent_week": ("parent_message",),
}

# Shown instead of any AI reply when a pupil's words may disclose harm. One wording for every
# pupil-facing AI feature, kept in ai_gateway.safety_screen; the helpline line is the authority
# setting `ai.safety_helpline`. The welfare team is told through the safeguarding queue.
SAFETY = safety_screen.SAFETY_REPLY


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _today_start(now: datetime) -> datetime:
    local = now.astimezone(DOHA)
    return local.replace(hour=0, minute=0, second=0, microsecond=0)


@dataclass
class CopilotService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    provider: AIProvider | None
    lessons: LessonSource
    tasks: TaskSource
    standards: StandardLines
    # True only when the configured model is hosted in Qatar (deployment config). Otherwise
    # pupil words go to a model only once the authority records the PDPPL transfer permission.
    model_in_qatar: bool = False
    _chains: dict[UUID, ScopeChain] = field(default_factory=dict)

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _chain(self, class_id: UUID) -> ScopeChain:
        if class_id not in self._chains:
            self._chains[class_id] = self.directory.scope_chain(class_id)
        return self._chains[class_id]

    def _is_staff(self, actor_id: UUID, c: SchoolClass, roles: Sequence[Role] = STAFF) -> bool:
        """Staff of this class: a teacher assigned to it (class scope), or a school leader or
        admin. A teacher of the school who does not teach the class is not (D4: "their
        class")."""
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in roles:
                continue
            if m.scope_level is Level.CLASS and m.scope_id == c.id:
                return True
            if m.scope_level is Level.SCHOOL and m.role in LEADERS:
                return True
        return False

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if not self._is_staff(actor_id, c):
            raise NotFound("class")  # do not reveal classes the actor cannot see
        return c

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("class")
        return c

    def setting(self, key: str, class_id: UUID) -> Value:
        return access.setting(self.settings_store, key, self._chain(class_id))

    def _int(self, key: str, class_id: UUID) -> int:
        v = self.setting(key, class_id)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _model_ok(self, class_id: UUID) -> str | None:
        """Why no model may be called for this class, or None."""
        if self.provider is None:
            return "no_provider"
        if not self.model_in_qatar and \
                self.setting(cs.TRANSFER_PERMITTED_KEY, class_id) is not True:
            return "no_transfer_permission"
        return None

    def _decide(self, class_id: UUID, pupil_id: UUID | None, feature: AiFeature) -> AiDecision:
        return ai_allowed(self.db, class_id, pupil_id, feature)

    def _expires(self, class_id: UUID, now: datetime) -> datetime:
        return now + timedelta(days=self._int(cs.LOG_DAYS.key, class_id))

    # ---- teacher controls (D4) -------------------------------------------------------------

    def status(self, actor_id: UUID, class_id: UUID) -> dict[str, Any]:
        """What the teacher's AI panel shows for a class: each feature's state and why."""
        c = self._require_staff(actor_id, class_id)
        out: dict[str, Any] = {"class_id": str(class_id), "grade": c.grade,
                               "min_grade": self._int(cs.PUPIL_MIN_GRADE.key, class_id),
                               "parent_consent_needed":
                                   self.setting(cs.PUPIL_PARENT_CONSENT.key, class_id) is True,
                               "model": self._model_ok(class_id) or "ok", "features": {}}
        for f in (*access.CLASS_FEATURES, AiFeature.COPILOT):
            d = self._decide(class_id, None, f)
            ctl = (access.class_control(self.db, c.organisation_id, class_id, f.value)
                   if f in access.CLASS_FEATURES else None)
            out["features"][f.value] = {
                "available": d.allowed, "reason": d.reason.value if d.reason else None,
                "teacher_allowed": None if f not in access.CLASS_FEATURES else
                bool(ctl and ctl.allowed),
                "set_at": ctl.set_at if ctl else None}
        if c.grade < out["min_grade"]:
            out["below_min_grade"] = True
        return out

    def set_class_control(self, actor_id: UUID, class_id: UUID, feature: str, allowed: bool, *,
                          client_key: str, now: datetime, reason: str | None = None
                          ) -> ClassControl:
        c = self._require_staff(actor_id, class_id)
        if feature not in {f.value for f in access.CLASS_FEATURES}:
            raise Refused("feature must be one of " + ", ".join(
                f.value for f in access.CLASS_FEATURES))
        old = self.db.scalar(select(ClassControl).where(
            ClassControl.class_id == class_id, ClassControl.client_key == client_key))
        if old is not None:
            return old
        row = ClassControl(organisation_id=c.organisation_id, class_id=class_id,
                           feature=feature, allowed=allowed,
                           reason=(reason or "").strip()[:300] or None, set_by=actor_id,
                           set_at=now, client_key=client_key)
        self.db.add(row)
        self.db.flush()
        return row

    def control_history(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self._require_staff(actor_id, class_id)
        rows = self.db.scalars(scoped(select(ClassControl).where(
            ClassControl.class_id == class_id), ClassControl.organisation_id,
            [c.organisation_id]).order_by(ClassControl.set_at.desc()))
        return [{"feature": r.feature, "allowed": r.allowed, "reason": r.reason,
                 "set_by": str(r.set_by), "set_at": r.set_at} for r in rows]

    def set_task_ai(self, actor_id: UUID, assignment_id: UUID, *, mode: str,
                    hints: Sequence[str], withheld: Sequence[str], now: datetime
                    ) -> TaskAiSetting:
        """The teacher's tutor setting for one set task (idempotent: a full replace)."""
        class_id = self.tasks.assignment_class(assignment_id)
        if class_id is None:
            raise NotFound("assignment")
        c = self._require_staff(actor_id, class_id)
        if mode not in ("off", "hints"):
            raise Refused("mode must be off or hints")
        hs = [h.strip()[:300] for h in hints if h.strip()][:MAX_HINTS]
        wh = [w.strip()[:500] for w in withheld if w.strip()][:MAX_WITHHELD]
        row = self.db.scalar(select(TaskAiSetting).where(
            TaskAiSetting.assignment_id == assignment_id))
        if row is None:
            row = TaskAiSetting(organisation_id=c.organisation_id, class_id=class_id,
                                assignment_id=assignment_id, set_by=actor_id)
            self.db.add(row)
        row.mode, row.hints, row.withheld = mode, hs, wh
        row.set_by, row.updated_at = actor_id, now
        self.db.flush()
        return row

    def task_ai(self, actor_id: UUID, assignment_id: UUID) -> dict[str, Any]:
        class_id = self.tasks.assignment_class(assignment_id)
        if class_id is None:
            raise NotFound("assignment")
        self._require_staff(actor_id, class_id)
        row = self.db.scalar(select(TaskAiSetting).where(
            TaskAiSetting.assignment_id == assignment_id))
        return {"assignment_id": str(assignment_id), "mode": row.mode if row else "off",
                "hints": row.hints if row else [], "withheld": row.withheld if row else []}

    # ---- parent consent --------------------------------------------------------------------

    def set_consent(self, parent_id: UUID, pupil_id: UUID, class_id: UUID, granted: bool,
                    now: datetime) -> PupilAiConsent:
        """A parent says yes or no to AI hints and lesson answers for their child. Saying the
        same thing twice records nothing new."""
        c = self._class(class_id)
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        self._require_pupil(pupil_id, class_id)
        last = self.db.scalar(scoped(select(PupilAiConsent).where(
            PupilAiConsent.pupil_id == pupil_id), PupilAiConsent.organisation_id,
            [c.organisation_id]).order_by(PupilAiConsent.decided_at.desc(),
                                          PupilAiConsent.id.desc()).limit(1))
        if last is not None and last.granted is granted:
            return last
        row = PupilAiConsent(organisation_id=c.organisation_id, pupil_id=pupil_id,
                             parent_id=parent_id, granted=granted, decided_at=now)
        self.db.add(row)
        self.db.flush()
        return row

    def consent(self, person_id: UUID, pupil_id: UUID, class_id: UUID) -> bool | None:
        c = self._class(class_id)
        if not self.directory.is_parent_of(person_id, pupil_id):
            self._require_staff(person_id, class_id)
        return access.parent_consent(self.db, c.organisation_id, pupil_id)

    # ---- tutor mode inside set tasks (design rule 7) ---------------------------------------

    def safety_text(self, language: str, class_id: UUID) -> str:
        """The fixed reply for a flagged pupil message, with the authority's helpline choice."""
        line = self.setting(cs.SAFETY_HELPLINE.key, class_id)
        return safety_screen.safety_reply(language, line if isinstance(line, str) else "")

    def _flag(self, org: UUID, pupil_id: UUID, kind: str, ref: UUID, text: str = "") -> None:
        reason = safety_screen.screen(text).reason if text else None
        sg.raise_flag(self.db, sg.FlagSource.AI_TUTOR, [pupil_id],
                      sg.FlagReason(reason) if reason else sg.FlagReason.DISTRESS,
                      sg.ExcerptRef(kind, ref), organisation_id=org)

    def _hints_today(self, pupil_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(TutorTurn).where(
            TutorTurn.pupil_id == pupil_id, TutorTurn.created_at >= _today_start(now),
            or_(TutorTurn.outcome.in_(AI_OUTCOMES),
                and_(TutorTurn.outcome == "safety", TutorTurn.model != "none"))))
        return int(n or 0)

    def ask_hint(self, pupil_id: UUID, assignment_id: UUID, level: int, *, client_key: str,
                 now: datetime, language: str, note: str = "") -> dict[str, Any]:
        """One hint on a set task. Climbs one level at a time; AI writes it only where allowed,
        otherwise the teacher's hint (or a fixed one) is shown. Always logged."""
        if language not in LANGS:
            raise Refused("language must be ar or en")
        task = self.tasks.task_for_pupil(assignment_id, pupil_id, now)
        if task is None:
            raise NotFound("assignment")
        c = self._require_pupil(pupil_id, task.class_id)
        if task.supervised:
            raise Refused("supervised")
        if not task.open:
            raise Refused("closed")
        cfg = self.db.scalar(select(TaskAiSetting).where(
            TaskAiSetting.assignment_id == assignment_id))
        if cfg is None or cfg.mode != "hints":
            raise Refused("tutor_off")
        if level not in th.LEVELS:
            raise Refused("level must be 1, 2 or 3")
        s = self.db.scalar(select(TutorSession).where(
            TutorSession.assignment_id == assignment_id, TutorSession.pupil_id == pupil_id))
        if s is not None:
            old = self.db.scalar(select(TutorTurn).where(
                TutorTurn.session_id == s.id, TutorTurn.client_key == client_key))
            if old is not None:
                return _turn_json(old)
        top = s.top_level if s else 0
        if level > top + 1:
            raise Refused("one_level_at_a_time")
        if s is None:
            s = TutorSession(organisation_id=c.organisation_id, class_id=task.class_id,
                             assignment_id=assignment_id, pupil_id=pupil_id, top_level=0,
                             started_at=now, last_at=now)
            self.db.add(s)
            self.db.flush()
        raw_note = note.strip()[:MAX_NOTE]
        masked, _ = mask_work(raw_note)
        turn = TutorTurn(organisation_id=c.organisation_id, session_id=s.id, pupil_id=pupil_id,
                         client_key=client_key, level=level, language=language,
                         prompt_version=th.PROMPT_VERSION, model="none", note=masked or None,
                         created_at=now, expires_at=self._expires(task.class_id, now))
        if raw_note and mentions_harm(raw_note):
            turn.level, turn.source, turn.outcome, turn.reason = 0, "safety", "safety", None
            turn.hint = self.safety_text(language, task.class_id)
            self.db.add(turn)
            self.db.flush()
            self._flag(c.organisation_id, pupil_id, "b9.tutor_turn", turn.id, raw_note)
            return _turn_json(turn)
        if raw_note and hazards.asks(raw_note):
            turn.level, turn.source, turn.outcome = 0, "safety", "safety"
            turn.reason, turn.hint = hazards.REASON, hazards.reply(language)
            self.db.add(turn)
            self.db.flush()
            return _turn_json(turn)
        previous = tuple(t.hint for t in self.db.scalars(select(TutorTurn).where(
            TutorTurn.session_id == s.id, TutorTurn.source.in_(("ai", "teacher", "generic")))
            .order_by(TutorTurn.created_at)) if t.hint)
        brief = th.HintBrief(
            language=language, grade=c.grade, subject=task.subject,
            task=f"{task.title}\n{task.instructions}",
            standards=tuple(self.standards.lines(task.standard_ids, language)),
            teacher_hints=tuple(cfg.hints or task.hints), level=level, note=masked,
            previous=previous, withheld=tuple(cfg.withheld))
        decision = self._decide(task.class_id, pupil_id, AiFeature.TASK_TUTOR)
        why_not = (decision.reason.value if decision.reason else None) or \
            self._model_ok(task.class_id)
        outcome, reason, source = "served", None, ""
        if why_not is None and self._hints_today(pupil_id, now) >= \
                self._int(cs.HINTS_PER_DAY.key, task.class_id):
            outcome, why_not = "capped", "daily_cap"
        if why_not is None and self.provider is not None:
            out = th.ask_hint(self.provider, brief)
            turn.model, turn.tokens_in, turn.tokens_out = (out.model[:48], out.tokens_in,
                                                           out.tokens_out)
            if out.outcome == "hazard":
                turn.level, turn.source, turn.outcome = 0, "safety", "safety"
                turn.reason, turn.hint = out.reason, hazards.reply(language)
                self.db.add(turn)
                self.db.flush()
                return _turn_json(turn)
            if out.text is not None:
                turn.hint, source = out.text, "ai"
            else:
                outcome, reason = "fell_back", out.reason
        else:
            reason = why_not
        if source != "ai":
            turn.hint, source = th.fallback_hint(brief)
        turn.source, turn.outcome, turn.reason = source, outcome, reason
        s.top_level, s.last_at = max(s.top_level, level), now
        self.db.add(turn)
        self.db.flush()
        return _turn_json(turn)

    def my_features(self, pupil_id: UUID, class_id: UUID) -> dict[str, bool]:
        """Which pupil AI features this pupil may use in this class right now, so screens show
        only what works (the reasons stay with staff)."""
        self._require_pupil(pupil_id, class_id)
        return {f.value: self._decide(class_id, pupil_id, f).allowed
                for f in (AiFeature.TASK_TUTOR, AiFeature.ASK_LESSON, AiFeature.STUDY_SPACE)}

    def my_hints(self, pupil_id: UUID, assignment_id: UUID, now: datetime) -> dict[str, Any]:
        """The pupil's own hints so far on a task, and the next level they may ask for."""
        task = self.tasks.task_for_pupil(assignment_id, pupil_id, now)
        if task is None:
            raise NotFound("assignment")
        self._require_pupil(pupil_id, task.class_id)
        cfg = self.db.scalar(select(TaskAiSetting).where(
            TaskAiSetting.assignment_id == assignment_id))
        s = self.db.scalar(select(TutorSession).where(
            TutorSession.assignment_id == assignment_id, TutorSession.pupil_id == pupil_id))
        turns = [] if s is None else list(self.db.scalars(select(TutorTurn).where(
            TutorTurn.session_id == s.id).order_by(TutorTurn.created_at)))
        on = bool(cfg and cfg.mode == "hints" and not task.supervised and task.open)
        top = s.top_level if s else 0
        return {"tutor_on": on, "next_level": min(top + 1, 3) if on else None,
                "max_level": 3, "hints": [_turn_json(t) for t in turns]}

    def tutor_log(self, actor_id: UUID, class_id: UUID,
                  assignment_id: UUID | None = None) -> dict[str, Any]:
        """Every hint pupils asked for in this class (design rule 7: logs the teacher reads),
        grouped by pupil and task, with a count of pupils by the highest level reached."""
        c = self._require_staff(actor_id, class_id)
        stmt = scoped(select(TutorSession).where(TutorSession.class_id == class_id),
                      TutorSession.organisation_id, [c.organisation_id])
        if assignment_id is not None:
            stmt = stmt.where(TutorSession.assignment_id == assignment_id)
        sessions = list(self.db.scalars(stmt.order_by(TutorSession.last_at.desc())))
        ids = [s.id for s in sessions]
        turns: dict[UUID, list[TutorTurn]] = {i: [] for i in ids}
        if ids:
            for t in self.db.scalars(select(TutorTurn).where(TutorTurn.session_id.in_(ids))
                                     .order_by(TutorTurn.created_at)):
                turns[t.session_id].append(t)
        log_access(self.db, viewer_id=actor_id, pupil_ids=sorted({s.pupil_id for s in sessions}),
                   what="b9.tutor_log", organisation_id=c.organisation_id)
        levels = {1: 0, 2: 0, 3: 0}
        for s in sessions:
            if s.top_level in levels:
                levels[s.top_level] += 1
        return {"pupils_by_top_level": levels,
                "safety": sum(1 for ts in turns.values() for t in ts
                              if t.outcome == "safety" and t.reason != hazards.REASON),
                "sessions": [{"assignment_id": str(s.assignment_id),
                              "pupil_id": str(s.pupil_id), "top_level": s.top_level,
                              "last_at": s.last_at,
                              "turns": [_turn_json(t, staff=True) for t in turns[s.id]]}
                             for s in sessions]}

    # ---- ask this lesson -------------------------------------------------------------------

    def _sections(self, lesson: LessonText, language: str) -> tuple[str, tuple[la.Section, ...]]:
        lang = language if lesson.language in ("both", language) else lesson.language
        out = []
        for s in lesson.sections:
            body = (s.body_ar if lang == "ar" else s.body_en) if lesson.language == "both" \
                else s.body
            if body and body.strip():
                out.append(la.Section(s.section_id, s.heading, body))
        return lang, tuple(out)

    def _questions_today(self, user_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(LessonQuestion).where(
            LessonQuestion.asked_by == user_id, LessonQuestion.created_at >= _today_start(now),
            # A model call that ended in the fixed safety reply counts too.
            or_(LessonQuestion.outcome.in_(("served", "not_covered", "fell_back")),
                and_(LessonQuestion.outcome == "safety", LessonQuestion.model != "none"))))
        return int(n or 0)

    def ask_lesson(self, asker_id: UUID, pupil_id: UUID | None, class_id: UUID,
                   lesson_id: UUID, question: str, *, client_key: str, now: datetime,
                   language: str) -> dict[str, Any]:
        """A pupil (or class staff previewing, `pupil_id` None) asks about a released lesson.
        The answer is shown only with citations code has checked; otherwise the closest
        section is pointed to."""
        if language not in LANGS:
            raise Refused("language must be ar or en")
        if pupil_id is None:
            c = self._require_staff(asker_id, class_id)
        else:
            c = self._require_pupil(pupil_id, class_id)
        old = self.db.scalar(select(LessonQuestion).where(
            LessonQuestion.asked_by == asker_id, LessonQuestion.client_key == client_key))
        if old is not None:
            return _question_json(old, language)
        lesson = self.lessons.lesson_text(class_id, lesson_id)
        if lesson is None or lesson.organisation_id != c.organisation_id:
            raise NotFound("lesson")
        q = question.strip()
        if not q:
            raise Refused("empty")
        lang, sections = self._sections(lesson, language)
        masked, _ = mask_work(q[:MAX_QUESTION])
        row = LessonQuestion(organisation_id=c.organisation_id, class_id=class_id,
                             lesson_id=lesson_id, lesson_version=lesson.version,
                             pupil_id=pupil_id, asked_by=asker_id, client_key=client_key,
                             language=lang, question=masked, citations=[],
                             prompt_version=la.PROMPT_VERSION, model="none", created_at=now,
                             expires_at=self._expires(class_id, now))

        def done(outcome: str, reason: str | None = None) -> dict[str, Any]:
            row.outcome, row.reason = outcome, reason
            self.db.add(row)
            self.db.flush()
            return _question_json(row, lang)

        decision = self._decide(class_id, pupil_id, AiFeature.ASK_LESSON)
        if not decision.allowed:
            row.question = None  # not processed: keep nothing the pupil wrote
            return done("refused", decision.reason.value if decision.reason else None)
        if pupil_id is not None and mentions_harm(q):
            row.answer = self.safety_text(lang, class_id)
            out = done("safety")
            self._flag(c.organisation_id, pupil_id, "b9.lesson_question", row.id, q)
            return out
        if hazards.asks(q):
            row.answer = hazards.reply(lang)
            return done("safety", hazards.REASON)
        row.closest_section = la.closest_section(sections, masked)
        why_not = self._model_ok(class_id)
        if why_not is not None or self.provider is None:
            return done("fell_back", why_not or "no_provider")
        if self._questions_today(asker_id, now) >= self._int(cs.QUESTIONS_PER_DAY.key,
                                                             class_id):
            return done("capped", "daily_cap")
        brief = la.LessonBrief(language=lang, grade=c.grade, title=lesson.title,
                               sections=sections, question=masked)
        res = la.answer_question(self.provider, brief)
        row.model, row.tokens_in, row.tokens_out = res.model[:48], res.tokens_in, res.tokens_out
        if res.answer is not None:
            row.answer = res.answer.answer
            row.citations = [{"section_id": x.section_id, "quote": x.quote}
                             for x in res.answer.citations]
            row.closest_section = None
            return done("served")
        if res.outcome == "hazard":
            row.answer, row.closest_section = hazards.reply(lang), None
            return done("safety", res.reason)
        row.closest_section = res.closest
        if res.outcome == "not_covered":
            row.answer = la.NOT_COVERED[lang]
            return done("not_covered", res.reason)
        return done("fell_back", res.reason)

    def lesson_questions(self, actor_id: UUID, class_id: UUID,
                         lesson_id: UUID | None = None) -> list[dict[str, Any]]:
        """Pupils' questions about lessons in this class, for its staff: what pupils found hard
        is a planning signal."""
        c = self._require_staff(actor_id, class_id)
        stmt = scoped(select(LessonQuestion).where(LessonQuestion.class_id == class_id,
                                                   LessonQuestion.pupil_id.is_not(None)),
                      LessonQuestion.organisation_id, [c.organisation_id])
        if lesson_id is not None:
            stmt = stmt.where(LessonQuestion.lesson_id == lesson_id)
        rows = list(self.db.scalars(stmt.order_by(LessonQuestion.created_at.desc()).limit(500)))
        log_access(self.db, viewer_id=actor_id,
                   pupil_ids=sorted({r.pupil_id for r in rows if r.pupil_id}),
                   what="b9.lesson_questions", organisation_id=c.organisation_id)
        return [{**_question_json(r, r.language), "pupil_id": str(r.pupil_id),
                 "question": r.question} for r in rows]

    # ---- teacher copilot (design rule 6) ---------------------------------------------------

    def _drafts_today(self, teacher_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(CopilotDraft).where(
            CopilotDraft.teacher_id == teacher_id, CopilotDraft.requested_at >= _today_start(now),
            CopilotDraft.status.in_(("draft", "used", "discarded", "failed"))))
        return int(n or 0)

    def request_draft(self, teacher_id: UUID, class_id: UUID, kind: str, *, client_key: str,
                      now: datetime, language: str, subject: str,
                      standard_ids: Sequence[UUID], notes: str) -> CopilotDraft:
        c = self._require_staff(teacher_id, class_id)
        old = self.db.scalar(select(CopilotDraft).where(
            CopilotDraft.teacher_id == teacher_id, CopilotDraft.client_key == client_key))
        if old is not None:
            return old
        if kind not in cd.KINDS:
            raise Refused(f"kind must be one of {cd.KINDS}")
        if language not in LANGS:
            raise Refused("language must be ar or en")
        masked, _ = cd.mask_notes(notes.strip())
        row = CopilotDraft(organisation_id=c.organisation_id, class_id=class_id,
                           teacher_id=teacher_id, client_key=client_key, kind=kind,
                           language=language, grade=c.grade, subject=subject.strip()[:32],
                           standard_ids=[str(x) for x in standard_ids][:8], notes=masked,
                           prompt_version=cd.PROMPT_VERSION, model="none", requested_at=now)

        def finish(status: str, reason: str | None = None) -> CopilotDraft:
            row.status, row.reason = status, reason
            self.db.add(row)
            self.db.flush()
            return row

        d = self._decide(class_id, None, AiFeature.COPILOT)
        if not d.allowed:
            return finish("refused", d.reason.value if d.reason else None)
        if self.provider is None:
            return finish("refused", "no_provider")
        if mentions_harm(notes):
            row.notes = ""  # safeguarding matters go to the welfare team, never to a model
            return finish("refused", "sensitive_notes")
        if self._drafts_today(teacher_id, now) >= self._int(cs.DRAFTS_PER_DAY.key, class_id):
            return finish("refused", "daily_cap")
        brief = cd.CopilotBrief(kind=kind, language=language, grade=c.grade,
                                subject=row.subject,
                                standards=tuple(self.standards.lines(standard_ids, language)),
                                notes=masked)
        out = cd.draft(self.provider, brief)
        row.model, row.tokens_in, row.tokens_out = out.model[:48], out.tokens_in, out.tokens_out
        row.chars_sent = out.chars_sent
        if out.draft is None:
            return finish("failed", out.reason)
        row.draft, row.draft_text = out.draft, out.text
        return finish("draft")

    def _own_draft(self, teacher_id: UUID, draft_id: UUID) -> CopilotDraft:
        row = self.db.get(CopilotDraft, draft_id)
        if row is None or row.teacher_id != teacher_id:
            raise NotFound("draft")
        return row

    def use_draft(self, teacher_id: UUID, draft_id: UUID, final_text: str,
                  now: datetime) -> CopilotDraft:
        """The teacher keeps the draft (edited or not). Using it again replaces the text."""
        row = self._own_draft(teacher_id, draft_id)
        if row.status not in ("draft", "used") or row.draft_text is None:
            raise Refused("nothing to use")
        text = final_text.strip()
        if not text:
            raise Refused("empty")
        share = 1 - difflib.SequenceMatcher(None, row.draft_text, text, autojunk=False).ratio()
        row.final_text, row.edit_share = text, round(share, 3)
        row.status, row.decided_at = "used", now
        self.db.flush()
        return row

    def discard_draft(self, teacher_id: UUID, draft_id: UUID, now: datetime) -> CopilotDraft:
        row = self._own_draft(teacher_id, draft_id)
        if row.status == "draft":
            row.status, row.decided_at = "discarded", now
            self.db.flush()
        return row

    def my_drafts(self, teacher_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        self._require_staff(teacher_id, class_id)
        rows = self.db.scalars(select(CopilotDraft).where(
            CopilotDraft.teacher_id == teacher_id, CopilotDraft.class_id == class_id)
            .order_by(CopilotDraft.requested_at.desc()).limit(100))
        return [draft_json(r) for r in rows]

    # ---- copilot jobs: several drafts after one sign-off ----------------------------------

    def propose_job(self, teacher_id: UUID, class_id: UUID, template: str, *, client_key: str,
                    now: datetime, language: str, subject: str, standard_ids: Sequence[UUID],
                    notes: str) -> CopilotJob:
        """Show the teacher the steps a job will take. Nothing is sent to a model yet."""
        c = self._require_staff(teacher_id, class_id)
        old = self.db.scalar(select(CopilotJob).where(
            CopilotJob.teacher_id == teacher_id, CopilotJob.client_key == client_key))
        if old is not None:
            return old
        if template not in JOB_TEMPLATES:
            raise Refused(f"template must be one of {tuple(JOB_TEMPLATES)}")
        if language not in LANGS:
            raise Refused("language must be ar or en")
        masked, _ = cd.mask_notes(notes.strip())
        job = CopilotJob(organisation_id=c.organisation_id, class_id=class_id,
                         teacher_id=teacher_id, client_key=client_key, template=template,
                         language=language, subject=subject.strip()[:32],
                         standard_ids=[str(x) for x in standard_ids][:8], notes=masked,
                         steps=[{"kind": k, "status": "waiting", "draft_id": None}
                                for k in JOB_TEMPLATES[template]],
                         status="proposed", proposed_at=now)
        self.db.add(job)
        self.db.flush()
        return job

    def my_jobs(self, teacher_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        """This teacher's jobs for the class, newest first (a proposed job waits for sign-off
        across visits)."""
        self._require_staff(teacher_id, class_id)
        rows = self.db.scalars(select(CopilotJob).where(
            CopilotJob.teacher_id == teacher_id, CopilotJob.class_id == class_id)
            .order_by(CopilotJob.proposed_at.desc()).limit(30))
        return [job_json(j) for j in rows]

    def _own_job(self, teacher_id: UUID, job_id: UUID) -> CopilotJob:
        job = self.db.get(CopilotJob, job_id)
        if job is None or job.teacher_id != teacher_id:
            raise NotFound("job")
        return job

    def sign_off_job(self, teacher_id: UUID, job_id: UUID, now: datetime) -> CopilotJob:
        """The teacher signs off: each step runs in order and leaves a draft for them to edit.
        Signing off again returns the finished job (idempotent)."""
        job = self._own_job(teacher_id, job_id)
        if job.status != "proposed":
            return job
        steps = []
        for i, step in enumerate(job.steps):
            d = self.request_draft(teacher_id, job.class_id, step["kind"],
                                   client_key=f"job:{job.id}:{i}", now=now,
                                   language=job.language, subject=job.subject,
                                   standard_ids=[UUID(x) for x in job.standard_ids],
                                   notes=job.notes)
            steps.append({"kind": step["kind"], "status": d.status, "reason": d.reason,
                          "draft_id": str(d.id)})
        job.steps, job.status, job.signed_off_at = steps, "done", now
        self.db.flush()
        return job

    def cancel_job(self, teacher_id: UUID, job_id: UUID) -> CopilotJob:
        job = self._own_job(teacher_id, job_id)
        if job.status == "proposed":
            job.status = "cancelled"
            self.db.flush()
        return job

    # ---- MCIT: compute and outcome reporting -----------------------------------------------

    def usage(self, actor_id: UUID, class_id: UUID, since: datetime) -> dict[str, Any]:
        """AI calls and tokens by feature since `since`, for the school (leaders) or class
        (its teachers), plus the learning-side measures: how much teachers edit copilot drafts
        and how often pupils needed a level-3 hint. Counts only; no pupil is named."""
        c = self._class(class_id)
        leader = self._is_staff(actor_id, c, LEADERS)
        if not leader:
            self._require_staff(actor_id, class_id)
        org = c.organisation_id

        def tally(stmt: Any) -> dict[str, int]:
            n, tin, tout = self.db.execute(stmt).one()
            return {"calls": int(n), "tokens_in": int(tin), "tokens_out": int(tout)}

        hints = select(func.count(), func.coalesce(func.sum(TutorTurn.tokens_in), 0),
                       func.coalesce(func.sum(TutorTurn.tokens_out), 0)).join(
            TutorSession, TutorTurn.session_id == TutorSession.id).where(
            TutorTurn.organisation_id == org, TutorTurn.created_at >= since,
            TutorTurn.model != "none")
        questions = select(func.count(), func.coalesce(func.sum(LessonQuestion.tokens_in), 0),
                           func.coalesce(func.sum(LessonQuestion.tokens_out), 0)).where(
            LessonQuestion.organisation_id == org, LessonQuestion.created_at >= since,
            LessonQuestion.model != "none")
        copilot = select(func.count(), func.coalesce(func.sum(CopilotDraft.tokens_in), 0),
                         func.coalesce(func.sum(CopilotDraft.tokens_out), 0)).where(
            CopilotDraft.organisation_id == org, CopilotDraft.requested_at >= since,
            CopilotDraft.model != "none")
        if not leader:
            hints = hints.where(TutorSession.class_id == class_id)
            questions = questions.where(LessonQuestion.class_id == class_id)
            copilot = copilot.where(CopilotDraft.class_id == class_id)
        drafts = list(self.db.scalars(select(CopilotDraft).where(
            CopilotDraft.organisation_id == org, CopilotDraft.requested_at >= since,
            *(() if leader else (CopilotDraft.class_id == class_id,)))))
        shares = [d.edit_share for d in drafts if d.edit_share is not None]
        return {"scope": "school" if leader else "class", "since": since,
                "task_tutor": tally(hints), "ask_lesson": tally(questions),
                "copilot": tally(copilot),
                "copilot_drafts": {"used": sum(1 for d in drafts if d.status == "used"),
                                   "discarded": sum(1 for d in drafts if d.status == "discarded"),
                                   "light_edits": sum(1 for x in shares if x < LIGHT_EDIT),
                                   "median_edit_share":
                                       round(statistics.median(shares), 3) if shares else None}}


def _turn_json(t: TutorTurn, staff: bool = False) -> dict[str, Any]:
    out = {"id": str(t.id), "level": t.level, "hint": t.hint, "source": t.source,
           "ai": t.source == "ai", "safety": t.outcome == "safety", "at": t.created_at,
           "notice": notice("task_tutor", t.language) if t.source == "ai" else None}
    if staff:
        out |= {"note": t.note, "outcome": t.outcome, "reason": t.reason}
    return out


def _question_json(r: LessonQuestion, language: str) -> dict[str, Any]:
    served = r.outcome == "served"
    return {"id": str(r.id), "outcome": r.outcome, "reason": r.reason, "answer": r.answer,
            "citations": r.citations if served else [],
            "closest_section": r.closest_section, "lesson_version": r.lesson_version,
            "at": r.created_at,
            "notice": notice("ask_lesson", language) if served else None}


def job_json(j: CopilotJob) -> dict[str, Any]:
    return {"id": str(j.id), "template": j.template, "status": j.status, "steps": j.steps,
            "language": j.language, "proposed_at": j.proposed_at,
            "signed_off_at": j.signed_off_at}


def draft_json(r: CopilotDraft) -> dict[str, Any]:
    return {"id": str(r.id), "kind": r.kind, "language": r.language, "status": r.status,
            "reason": r.reason, "draft": r.draft, "draft_text": r.draft_text,
            "final_text": r.final_text, "edit_share": r.edit_share,
            "requested_at": r.requested_at,
            "notice": notice("copilot", r.language) if r.draft_text else None}


# ---- retention and privacy (PDPPL; registered with contracts.privacy in models) ------------

def purge_expired(db: Session, at: datetime) -> dict[str, int]:
    """Delete pupils' hint and question logs past their retention date (nightly job)."""
    def run(stmt: Any) -> int:
        return int(getattr(db.execute(stmt), "rowcount", 0) or 0)

    n1 = run(delete(TutorTurn).where(TutorTurn.expires_at < at))
    empty = select(TutorTurn.id).where(TutorTurn.session_id == TutorSession.id).exists()
    n2 = run(delete(TutorSession).where(~empty))
    n3 = run(delete(LessonQuestion).where(LessonQuestion.expires_at < at))
    db.flush()
    return {"tutor_turns": n1, "tutor_sessions": n2, "lesson_questions": n3}
