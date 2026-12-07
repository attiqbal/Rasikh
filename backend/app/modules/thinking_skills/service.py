"""Thinking skills service (WS12): the only way other modules and the API use thinking skills.

Rules this service keeps (each has a test):
- No scores, labels or ranks: the pupil sees their own reflections, calibration message and
  recall warm-up; teachers see their class; parents see their own child's choices only when a
  setting allows it, never typed notes; nobody else sees anything.
- Under-13 safe by default: reflections are tapped choice codes; a typed note is accepted only
  when `thinking.reflection_notes` is on and the class grade is at least
  `thinking.reflection_notes_min_grade` (never below 7).
- Reflections are always optional and never block practice. Calibration and recall are study
  aids from the pupil's own answers, never reported evidence.
- Deterministic, versioned methods (reflect-v1, calibration-v1, spacing-v1), server time, and
  idempotent creating calls (client keys).
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.learner_intelligence.ports import Directory
from app.modules.learning_loop.service import Forbidden, LearningLoopService, NotFound, Refused
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.policy.registry import Value
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level
from app.modules.thinking_skills import calibration, spacing
from app.modules.thinking_skills.framework import (
    Framework,
    choices_json,
    move_json,
    routine_json,
)
from app.modules.thinking_skills.framework import load as load_framework
from app.modules.thinking_skills.models import NOTE_MAX, TEACHER_NOTE_MAX, Reflection
from app.modules.thinking_skills.models import RoutineSession as RoutineRow

REFLECT_VERSION = "reflect-v1"
STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
OPEN_PLAN_HOURS = 24  # a plan without a review is offered for review for a day
EVIDENCE_LOOKBACK_DAYS = 400  # spacing reaches back over a school year


@dataclass
class ThinkingService:
    db: Session
    directory: Directory
    loop: LearningLoopService
    standards: SqlStandardsService
    framework: Framework | None = None

    @property
    def fw(self) -> Framework:
        if self.framework is None:
            self.framework = load_framework()
        return self.framework

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        """WS3's rule, as in the learning loop: a teacher sees only the classes they are
        assigned to; school leaders and admins see every class in their school."""
        c = self._class(class_id)
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == class_id:
                    return c
            elif m.scope_level is Level.SCHOOL and m.scope_id == c.organisation_id:
                return c
        raise Forbidden("not staff for this class")

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not a pupil in this class")
        return c

    # ---- settings --------------------------------------------------------------------------

    def _chain(self, class_id: UUID) -> ScopeChain:
        return self.directory.scope_chain(class_id)

    def _get(self, key: str, chain: ScopeChain) -> Value:
        return self.loop.setting(key, chain)

    def _on(self, key: str, chain: ScopeChain) -> bool:
        return self._get(key, chain) is True

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self._get(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def notes_allowed(self, c: SchoolClass, chain: ScopeChain) -> bool:
        return (self._on("thinking.reflection_notes", chain)
                and c.grade >= self._int("thinking.reflection_notes_min_grade", chain))

    # ---- framework -------------------------------------------------------------------------

    def framework_for(self, grade: int, standard_id: UUID | None = None) -> dict[str, Any]:
        """The moves and routines for a grade, both languages. With a standard: only the moves
        that serve its QNCF competencies, and the routines that use them."""
        comps = list(self.standards.competencies(standard_id)) if standard_id else None
        moves = self.fw.moves_for(grade, comps)
        routines = self.fw.routines_for(grade, [m.code for m in moves] if comps is not None
                                        else None)
        return {"version": self.fw.version, "text_status": self.fw.text_status,
                "band": self.fw.band_of(grade), "competencies": comps,
                "moves": [move_json(m) for m in moves],
                "routines": [routine_json(r) for r in routines]}

    # ---- pupil: reflections ----------------------------------------------------------------

    def _open_plan(self, org: UUID, pupil_id: UUID, class_id: UUID,
                   now: datetime) -> Reflection | None:
        reviewed = select(Reflection.plan_id).where(Reflection.plan_id.is_not(None))
        return self.db.scalar(scoped(
            select(Reflection).where(
                Reflection.pupil_id == pupil_id, Reflection.class_id == class_id,
                Reflection.phase == "plan",
                Reflection.created_at >= now - timedelta(hours=OPEN_PLAN_HOURS),
                Reflection.id.not_in(reviewed)),
            Reflection.organisation_id, {org}).order_by(Reflection.created_at.desc()).limit(1))

    def _week_start(self, now: datetime) -> date:
        local = spacing.local_day(now)
        return local - timedelta(days=(local.weekday() + 1) % 7)  # Sunday, Qatar school week

    def prompts(self, pupil_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """What to offer the pupil now: the plan prompt, the review prompt for an open plan, or
        nothing. Always skippable."""
        c = self._require_pupil(pupil_id, class_id)
        chain = self._chain(class_id)
        mode = self._get("thinking.reflection_prompts", chain)
        open_plan = self._open_plan(c.organisation_id, pupil_id, class_id, now)
        offer_plan = False
        if mode == "each_practice":
            offer_plan = open_plan is None
        elif mode == "weekly":
            start = self._week_start(now)
            since = datetime.combine(start, datetime.min.time(), SCHOOL_TZ)
            planned = self.db.scalar(scoped(
                select(Reflection.id).where(Reflection.pupil_id == pupil_id,
                                            Reflection.class_id == class_id,
                                            Reflection.phase == "plan",
                                            Reflection.created_at >= since),
                Reflection.organisation_id, {c.organisation_id}).limit(1))
            offer_plan = planned is None
        r = self.fw
        return {"mode": mode, "offer_plan": offer_plan,
                "review_plan_id": str(open_plan.id) if open_plan and mode != "off" else None,
                "notes_allowed": self.notes_allowed(c, chain), "note_max": NOTE_MAX,
                "goals": choices_json(r.goals), "strategies": choices_json(r.strategies),
                "outcomes": choices_json(r.outcomes), "next": choices_json(r.next_steps),
                "method_version": REFLECT_VERSION, "text_status": r.text_status}

    def _check_note(self, c: SchoolClass, chain: ScopeChain, note: str | None) -> str | None:
        if note is None or not note.strip():
            return None
        if not self.notes_allowed(c, chain):
            raise Refused("typed notes are not used in this class")
        note = note.strip()
        if len(note) > NOTE_MAX:
            raise Refused(f"a note is at most {NOTE_MAX} characters")
        return note

    def _existing(self, pupil_id: UUID, client_key: str) -> Reflection | None:
        return self.db.scalar(select(Reflection).where(Reflection.pupil_id == pupil_id,
                                                       Reflection.client_key == client_key))

    def plan(self, pupil_id: UUID, class_id: UUID, *, goal: str, strategy: str,
             client_key: str, note: str | None = None) -> Reflection:
        c = self._require_pupil(pupil_id, class_id)
        done = self._existing(pupil_id, client_key)
        if done is not None:
            if done.phase != "plan" or (done.goal_code, done.strategy_code) != (goal, strategy):
                raise Refused("that key was used for a different reflection")
            return done
        chain = self._chain(class_id)
        if self._get("thinking.reflection_prompts", chain) == "off":
            raise Refused("reflections are switched off for this class")
        if goal not in self.fw.codes("goal") or strategy not in self.fw.codes("strategy"):
            raise Refused("unknown goal or strategy")
        row = Reflection(organisation_id=c.organisation_id, class_id=class_id,
                         pupil_id=pupil_id, phase="plan", goal_code=goal,
                         strategy_code=strategy, note=self._check_note(c, chain, note),
                         client_key=client_key, method_version=REFLECT_VERSION,
                         framework_version=self.fw.version)
        self.db.add(row)
        self.db.flush()
        return row

    def review(self, pupil_id: UUID, class_id: UUID, plan_id: UUID, *, outcome: str,
               next_step: str | None, client_key: str, note: str | None = None) -> Reflection:
        c = self._require_pupil(pupil_id, class_id)
        done = self._existing(pupil_id, client_key)
        if done is not None:
            if done.phase != "review" or done.plan_id != plan_id or done.outcome_code != outcome:
                raise Refused("that key was used for a different reflection")
            return done
        plan = self.db.scalar(scoped(
            select(Reflection).where(Reflection.id == plan_id, Reflection.pupil_id == pupil_id,
                                     Reflection.class_id == class_id,
                                     Reflection.phase == "plan"),
            Reflection.organisation_id, {c.organisation_id}))
        if plan is None:
            raise NotFound("plan")
        if self.db.scalar(select(Reflection.id).where(Reflection.plan_id == plan_id)):
            raise Refused("this plan has already been reviewed")
        if outcome not in self.fw.codes("outcome"):
            raise Refused("unknown outcome")
        if next_step is not None and next_step not in (self.fw.codes("next")
                                                       | self.fw.codes("strategy")):
            raise Refused("unknown next step")
        chain = self._chain(class_id)
        row = Reflection(organisation_id=c.organisation_id, class_id=class_id,
                         pupil_id=pupil_id, phase="review", plan_id=plan_id,
                         outcome_code=outcome, next_code=next_step,
                         note=self._check_note(c, chain, note), client_key=client_key,
                         method_version=REFLECT_VERSION, framework_version=self.fw.version)
        self.db.add(row)
        self.db.flush()
        return row

    def _reflections(self, org: UUID, class_id: UUID, pupil_ids: Sequence[UUID] | None,
                     since: datetime | None = None) -> list[Reflection]:
        stmt = select(Reflection).where(Reflection.class_id == class_id)
        if pupil_ids is not None:
            stmt = stmt.where(Reflection.pupil_id.in_(list(pupil_ids)))
        if since is not None:
            stmt = stmt.where(Reflection.created_at >= since)
        return list(self.db.scalars(scoped(stmt, Reflection.organisation_id, {org})
                                    .order_by(Reflection.created_at, Reflection.id)))

    def my_reflections(self, pupil_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self._require_pupil(pupil_id, class_id)
        return [reflection_json(r, with_note=True)
                for r in self._reflections(c.organisation_id, class_id, [pupil_id])]

    def child_reflections(self, parent_id: UUID, class_id: UUID,
                          pupil_id: UUID) -> list[dict[str, Any]]:
        """A parent's view of their own child's reflection choices, never notes; only when
        `thinking.parents_see_reflections` is on. Anything else answers not found."""
        c = self._class(class_id)
        if (not self.directory.is_parent_of(parent_id, pupil_id)
                or pupil_id not in set(self.directory.pupils_in(class_id))):
            raise Forbidden("not this pupil's parent")
        if not self._on("thinking.parents_see_reflections", self._chain(class_id)):
            raise Forbidden("parents do not see reflections here")
        return [reflection_json(r, with_note=False)
                for r in self._reflections(c.organisation_id, class_id, [pupil_id])]

    # ---- pupil: calibration and recall -----------------------------------------------------

    def my_thinking(self, pupil_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """The pupil's own thinking page: calibration message and recall warm-up."""
        c = self._require_pupil(pupil_id, class_id)
        chain = self._chain(class_id)
        rows = self.loop.evidence_for(c.organisation_id, [pupil_id],
                                      now - timedelta(days=EVIDENCE_LOOKBACK_DAYS))
        out: dict[str, Any] = {"calibration": None, "recall": None}
        if self._on("thinking.calibration_feedback", chain) and self._on("loop.ask_confidence",
                                                                         chain):
            cal = calibration.calibrate(rows, now, self._int("thinking.calibration_min_answers",
                                                             chain))
            text = self.fw.calibration_messages[cal.message]
            params = cal.params()
            out["calibration"] = {
                "message": cal.message,
                "text": {lang: t.format(**params) for lang, t in text.items()},
                "counts": {k: {"answers": n, "right": ok} for k, (n, ok) in cal.counts.items()},
                "method_version": cal.method_version, "study_aid": True}
        if self._on("thinking.recall_warmup", chain):
            states = spacing.schedule(rows).values()
            picked = spacing.due(states, spacing.local_day(now),
                                 self._int("thinking.recall_standards", chain))
            names = {s.id: s for s in self.standards.by_ids(p.standard_id for p in picked)}
            out["recall"] = {
                "method_version": str(self._get("thinking.spacing_method", chain)),
                "due": [{"standard_id": str(p.standard_id),
                         "code": names[p.standard_id].code if p.standard_id in names else None,
                         "title_ar": (names[p.standard_id].title_ar
                                      if p.standard_id in names else None),
                         "title_en": (names[p.standard_id].title_en
                                      if p.standard_id in names else None),
                         "step": p.step, "due_on": p.due_on.isoformat(),
                         "interval_days": spacing.INTERVALS[p.step]} for p in picked],
                "study_aid": True}
        return out

    # ---- staff: class reflections ----------------------------------------------------------

    def class_reflections(self, actor_id: UUID, class_id: UUID, now: datetime,
                          days: int = 28) -> dict[str, Any]:
        """Class totals: which goals and strategies pupils chose, and how often each strategy
        helped. Each pupil's own reflections too when `thinking.teacher_sees_reflections` is on.
        No ranks; pupils are listed by id."""
        c = self._require_staff(actor_id, class_id)
        chain = self._chain(class_id)
        rows = self._reflections(c.organisation_id, class_id, None, now - timedelta(days=days))
        plans = {r.id: r for r in rows if r.phase == "plan"}
        reviews = [r for r in rows if r.phase == "review"]
        helped: dict[str, Counter[str]] = {}
        for rv in reviews:
            p = plans.get(rv.plan_id) if rv.plan_id else None
            if p is not None and p.strategy_code and rv.outcome_code:
                helped.setdefault(p.strategy_code, Counter())[rv.outcome_code] += 1
        out: dict[str, Any] = {
            "class_id": str(class_id), "days": days, "method_version": REFLECT_VERSION,
            "pupils_reflecting": len({r.pupil_id for r in rows}),
            "pupils_in_class": len(self.directory.pupils_in(class_id)),
            "goals": dict(Counter(p.goal_code for p in plans.values() if p.goal_code)),
            "strategies": dict(Counter(p.strategy_code for p in plans.values()
                                       if p.strategy_code)),
            "strategy_outcomes": {k: dict(v) for k, v in helped.items()},
            "choices": {"goals": choices_json(self.fw.goals),
                        "strategies": choices_json(self.fw.strategies),
                        "outcomes": choices_json(self.fw.outcomes),
                        "next": choices_json(self.fw.next_steps)},
            "pupils": None}
        if self._on("thinking.teacher_sees_reflections", chain):
            by_pupil: dict[str, list[dict[str, Any]]] = {}
            for r in rows:
                by_pupil.setdefault(str(r.pupil_id), []).append(reflection_json(r, True))
            out["pupils"] = by_pupil
        return out

    # ---- staff: routines -------------------------------------------------------------------

    def _routines_on(self, class_id: UUID) -> None:
        if not self._on("thinking.routines", self._chain(class_id)):
            raise Refused("thinking routines are switched off for this class")

    def plan_routine(self, actor_id: UUID, class_id: UUID, *, routine: str, planned_for: date,
                     client_key: str, standard_id: UUID | None = None) -> RoutineRow:
        c = self._require_staff(actor_id, class_id)
        existing = self.db.scalar(select(RoutineRow).where(RoutineRow.class_id == class_id,
                                                           RoutineRow.client_key == client_key))
        if existing is not None:
            if existing.routine_code != routine or existing.planned_for != planned_for:
                raise Refused("that key was used for a different routine")
            return existing
        self._routines_on(class_id)
        r = self.fw.routine(routine)
        if r is None:
            raise Refused("unknown routine")
        if self.fw.band_of(c.grade) not in r.bands:
            raise Refused("this routine is not written for this grade")
        if standard_id is not None and not self.standards.by_ids([standard_id]):
            raise Refused("unknown standard")
        row = RoutineRow(organisation_id=c.organisation_id, class_id=class_id,
                         routine_code=routine, standard_id=standard_id, moves=list(r.moves),
                         planned_for=planned_for, client_key=client_key,
                         framework_version=self.fw.version, created_by=actor_id)
        self.db.add(row)
        self.db.flush()
        return row

    def _routine(self, class_id: UUID, org: UUID, session_id: UUID) -> RoutineRow:
        row = self.db.scalar(scoped(
            select(RoutineRow).where(RoutineRow.id == session_id,
                                     RoutineRow.class_id == class_id),
            RoutineRow.organisation_id, {org}))
        if row is None:
            raise NotFound("routine session")
        return row

    def close_routine(self, actor_id: UUID, class_id: UUID, session_id: UUID, *, status: str,
                      now: datetime, teacher_note: str | None = None) -> RoutineRow:
        """Mark a planned routine done or skipped, with an optional class-level note. Repeating
        the same call returns the same row (idempotent)."""
        c = self._require_staff(actor_id, class_id)
        row = self._routine(class_id, c.organisation_id, session_id)
        if status not in ("done", "skipped"):
            raise Refused("status is done or skipped")
        note = teacher_note.strip() if teacher_note and teacher_note.strip() else None
        if note is not None and len(note) > TEACHER_NOTE_MAX:
            raise Refused(f"a note is at most {TEACHER_NOTE_MAX} characters")
        if row.status != "planned":
            if row.status == status and row.teacher_note == note:
                return row
            raise Refused("this routine is already closed")
        row.status, row.teacher_note, row.done_at = status, note, now
        self.db.flush()
        return row

    def class_routines(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self._require_staff(actor_id, class_id)
        rows = self.db.scalars(scoped(
            select(RoutineRow).where(RoutineRow.class_id == class_id),
            RoutineRow.organisation_id, {c.organisation_id})
            .order_by(RoutineRow.planned_for.desc(), RoutineRow.created_at.desc()))
        return [routine_session_json(r) for r in rows]

    def suggest_routines(self, actor_id: UUID, class_id: UUID,
                         standard_id: UUID | None) -> dict[str, Any]:
        """Routines for the class's grade, narrowed to those that serve a standard's QNCF
        competencies when one is given. Suggestions only; the teacher decides."""
        c = self._require_staff(actor_id, class_id)
        self._routines_on(class_id)
        return self.framework_for(c.grade, standard_id)


def reflection_json(r: Reflection, with_note: bool) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": str(r.id), "phase": r.phase, "plan_id": str(r.plan_id) if r.plan_id else None,
        "goal": r.goal_code, "strategy": r.strategy_code, "outcome": r.outcome_code,
        "next": r.next_code, "created_at": r.created_at.isoformat(),
        "method_version": r.method_version}
    if with_note:
        out["note"] = r.note
    return out


def routine_session_json(r: RoutineRow) -> dict[str, Any]:
    return {"id": str(r.id), "class_id": str(r.class_id), "routine": r.routine_code,
            "standard_id": str(r.standard_id) if r.standard_id else None, "moves": r.moves,
            "planned_for": r.planned_for.isoformat(), "status": r.status,
            "teacher_note": r.teacher_note,
            "done_at": r.done_at.isoformat() if r.done_at else None,
            "framework_version": r.framework_version}
