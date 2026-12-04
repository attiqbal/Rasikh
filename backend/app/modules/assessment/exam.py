"""Mock exam engine: attempts, the server clock, saving, routing, the break and scoring.

Rules (CLAUDE.md invariants, docs/product/test-day-simulation.md):
- The server is the only clock. A module's deadline is written when it opens; every request first
  "settles" the attempt, closing any module whose deadline (plus a small save grace) has passed,
  even if the student's browser is gone. The next module then starts at the moment the last one
  ended, so being away never buys extra time.
- Answer keys never leave the server until the exam is submitted.
- Saves are idempotent upserts keyed by (module attempt, question version) with a revision; every
  save attempt, accepted or not, is appended to the response event log.
- Routing and scoring are deterministic code with versions stored on the results (invariant 3).
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core import entitlements
from app.modules.assessment import adaptive, forms, mock_pace, mock_rules
from app.modules.assessment.models import (
    ExamAttempt,
    ExamForm,
    FormItem,
    FormModule,
    FormRouting,
    ModuleAttempt,
    PracticeItem,
    PracticeSet,
    Response,
    ResponseEvent,
)
from app.modules.assessment.practice import BadAnswer, ConsentRequired
from app.modules.curriculum import exams
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.question_bank import service as qb
from app.modules.question_bank.models import QuestionVersion
from app.modules.scoring import gmat_flow, marking, routing
from app.modules.scoring.models import ScoreReport

SAVE_GRACE = timedelta(seconds=2)  # network allowance after a deadline (versioned below)
BREAK = timedelta(minutes=10)
SKIP_BREAK_WITHIN = timedelta(seconds=60)  # GMAT: continuing this soon counts as skipping it
BEGIN_MATH_GRACE = timedelta(minutes=5)  # Math starts by itself this long after the break ends
TIMING_PROFILE_VERSION = "timing-v1"
COUNTS_METHOD_VERSION = "raw-counts-v1"
MULTIPLIERS = {"standard": 1.0, "time_and_half": 1.5, "double_time": 2.0}
LIVE = ("in_progress", "break")
SECTIONS = ("reading_writing", "math")
# Sections whose time accommodation follows the "math only" scope (the later, tool-using section).
LATER_SECTIONS = ("math", "quantitative_reasoning")


class AttemptRunning(Exception):
    def __init__(self, attempt_id: UUID) -> None:
        super().__init__(str(attempt_id))
        self.attempt_id = attempt_id


class Conflict(Exception):
    """The request is valid but not allowed in the attempt's current state."""


@dataclass
class ExamService:
    db: Session
    identity: IdentityService
    settings: Settings
    rng: random.Random
    now: Callable[[], datetime] = lambda: datetime.now(UTC)

    # ---- starting ---------------------------------------------------------------------
    def start(self, user: User, student_id: UUID, mode: str,
              restarted_from: UUID | None = None, exam: str = exams.DEFAULT_EXAM,
              section_order: list[str] | None = None) -> ExamAttempt:
        profile = self.identity.owned_profile(user, student_id)
        if not self.identity.has_consent(profile.id, "guardian_consent"):
            raise ConsentRequired
        if mode not in ("mock", "practice"):
            raise BadAnswer("Unknown exam mode.")
        flow = None
        if forms.is_question_adaptive(exam):
            order = section_order or list(gmat_flow.SECTION_ORDERS[0])
            if not gmat_flow.valid_order(order):
                raise BadAnswer("Choose each section exactly once.")
            flow = {"order": list(order), "break_used": False}
        live = self.db.scalar(select(ExamAttempt).where(
            ExamAttempt.student_profile_id == profile.id, ExamAttempt.status.in_(LIVE)))
        if live is not None:
            self.settle(live)
            if live.status in LIVE:
                raise AttemptRunning(live.id)
        if not self.settings.serve_unreviewed_items:
            exams.live(exam)  # only live courses; a private test may try planned ones
        form = self._pick_form(profile.id, exam)
        attempt = ExamAttempt(student_profile_id=profile.id, form_id=form.id, mode=mode,
                              exam_code=exam, flow=flow,
                              status="in_progress", restarted_from_id=restarted_from)
        self.db.add(attempt)
        self.db.flush()
        self._open_module(attempt, profile, self._flow(attempt)[0][0], 1, "standard", self.now())
        return attempt

    @staticmethod
    def _flow(attempt: ExamAttempt | str) -> tuple[list[str], str | None]:
        """(sections in order, the section after which there is a break, if any)."""
        if not isinstance(attempt, str) and attempt.flow and attempt.flow.get("order"):
            return list(attempt.flow["order"]), None  # GMAT: chosen order, optional break
        code = attempt if isinstance(attempt, str) else attempt.exam_code
        spec = forms.structure(code)
        if forms.is_linear(spec):  # CFA: timed sessions; the optional break is not timed yet
            sections = forms.session_sections(spec)
            return sections, (sections[0] if spec.get("break_minutes") else None)
        sections = [s["section"] for s in spec["sections"] if forms._modules_of(s)]
        return sections, (sections[0] if spec.get("break_minutes") else None)

    def seen_questions(self, student_id: UUID, exam: str,
                       before: ExamAttempt | None = None) -> set[str]:
        """Ids of the questions this student has already met in a mock or in practice.

        A mock counts every question of a module the student opened (a question-adaptive
        section only the ones it served, because the rest of its pool was never shown). With
        `before` (an attempt), only what the student met up to the moment it started, without it.
        """
        seen: set[str] = set()
        plain = select(QuestionVersion.question_id).join(
            FormItem, FormItem.question_version_id == QuestionVersion.id).join(
            ModuleAttempt, ModuleAttempt.form_module_id == FormItem.form_module_id).join(
            ExamAttempt, ExamAttempt.id == ModuleAttempt.exam_attempt_id).where(
            ExamAttempt.student_profile_id == student_id, ExamAttempt.exam_code == exam,
            ExamAttempt.flow.is_(None))
        pooled = select(ExamAttempt).where(
            ExamAttempt.student_profile_id == student_id, ExamAttempt.exam_code == exam,
            ExamAttempt.flow.is_not(None))
        practice = select(QuestionVersion.question_id).join(
            PracticeItem, PracticeItem.question_version_id == QuestionVersion.id).join(
            PracticeSet, PracticeSet.id == PracticeItem.practice_set_id).where(
            PracticeSet.student_profile_id == student_id)
        if before is not None:
            plain = plain.where(ExamAttempt.created_at <= before.created_at,
                                ExamAttempt.id != before.id)
            pooled = pooled.where(ExamAttempt.created_at <= before.created_at,
                                  ExamAttempt.id != before.id)
            practice = practice.where(PracticeSet.created_at <= before.created_at)
        seen.update(self.db.scalars(plain))
        for attempt in self.db.scalars(pooled):
            for module in self._modules(attempt):
                seen.update(qv.question_id for _i, qv in self._served_items(module))
        seen.update(self.db.scalars(practice))
        return seen

    def _pick_form(self, student_id: UUID, exam: str = exams.DEFAULT_EXAM) -> ExamForm:
        """A form this student has not seen: no question they met before, in a mock or in practice.

        A stored unused form is reused only if it follows the blueprint's domain mix and shares
        no question with the student's history. Otherwise a new form is built without the
        questions already seen; only when the bank is too small for that does it fall back to
        reusing them (the report then says how many repeats it holds).
        """
        used = set(self.db.scalars(select(ExamAttempt.form_id).where(
            ExamAttempt.student_profile_id == student_id)))
        seen = self.seen_questions(student_id, exam)
        candidates = self.db.scalars(select(ExamForm).where(
            ExamForm.status.in_(("draft", "published")), ExamForm.exam_code == exam)
            .order_by(ExamForm.created_at)).all()
        for form in candidates:
            if form.id in used or not (form.fully_reviewed
                                       or self.settings.serve_unreviewed_items):
                continue
            if forms.mix_problems(self.db, form):
                form.status = "retired"  # built before the blueprint mix: never handed out
                continue
            if seen and seen & forms.form_questions(self.db, form):
                continue
            return form
        key = f"form-{self.now():%Y%m%d}-{uuid4().hex[:10]}"
        try:
            try:
                return forms.assemble_form(self.db, self.settings, key, self.rng, exam=exam,
                                           exclude_questions=seen)
            except forms.NotEnoughQuestions:
                if not seen:
                    raise
                # The bank is too small to avoid every repeat: build from all of it.
                return forms.assemble_form(self.db, self.settings, key, self.rng, exam=exam)
        except (forms.NotEnoughQuestions, forms.UnsupportedFormat) as exc:
            raise NoForm from exc

    # ---- ownership and state ----------------------------------------------------------
    def owned_attempt(self, user: User, attempt_id: UUID) -> ExamAttempt:
        attempt = self.db.get(ExamAttempt, attempt_id)
        if attempt is None:
            raise NotFound
        self.identity.owned_profile(user, attempt.student_profile_id)  # NotFound if not theirs
        return attempt

    def _profile(self, attempt: ExamAttempt) -> StudentProfile:
        profile = self.db.get(StudentProfile, attempt.student_profile_id)
        if profile is None:
            raise NotFound
        return profile

    def _modules(self, attempt: ExamAttempt) -> list[ModuleAttempt]:
        return list(self.db.scalars(select(ModuleAttempt).where(
            ModuleAttempt.exam_attempt_id == attempt.id).order_by(ModuleAttempt.started_at)))

    def _open(self, attempt: ExamAttempt) -> ModuleAttempt | None:
        return self.db.scalar(select(ModuleAttempt).where(
            ModuleAttempt.exam_attempt_id == attempt.id, ModuleAttempt.closed_at.is_(None)))

    # ---- the clock --------------------------------------------------------------------
    def settle(self, attempt: ExamAttempt) -> None:
        """Apply everything time has already decided. Safe to call on every request."""
        for _ in range(8):  # at most: two timed-out modules, break, two more
            now = self.now()
            if attempt.status == "in_progress":
                module = self._open(attempt)
                if module is None or now <= module.deadline_at + SAVE_GRACE:
                    return
                self._close(attempt, module, "timeout", module.deadline_at)
            elif attempt.status == "break" and attempt.break_deadline_at is not None:
                start = attempt.break_deadline_at + BEGIN_MATH_GRACE
                if now < start:
                    return
                self._begin_next_section(attempt, start)
            else:
                return

    def _open_module(self, attempt: ExamAttempt, profile: StudentProfile, section: str,
                     module_no: int, variant: str, at: datetime) -> ModuleAttempt:
        fm = self.db.scalar(select(FormModule).where(
            FormModule.form_id == attempt.form_id, FormModule.section == section,
            FormModule.module_no == module_no, FormModule.variant == variant))
        if fm is None:
            raise RuntimeError("form module missing")
        factor = 1.0
        if profile.timing_scope == "all" or section in LATER_SECTIONS:
            factor = MULTIPLIERS.get(profile.timing_profile, 1.0)
        seconds = round(fm.allowed_seconds * factor)
        module = ModuleAttempt(
            exam_attempt_id=attempt.id, form_module_id=fm.id, section=section,
            module_no=module_no, started_at=at, deadline_at=at + timedelta(seconds=seconds),
            timing_profile_version=TIMING_PROFILE_VERSION)
        self.db.add(module)
        self.db.flush()
        if attempt.flow is not None:  # question-adaptive section: serve the first question
            questions = self.db.scalar(select(FormRouting.inputs).where(
                FormRouting.form_id == attempt.form_id, FormRouting.section == section))
            module.routing_policy_version = gmat_flow.GMAT_ROUTING_VERSION
            module.routing_inputs = adaptive.start_state(
                self._pool(module), int((questions or {}).get("questions", 0)))
            self.db.flush()
        return module

    # ---- question-adaptive sections (GMAT) -----------------------------------------------
    @staticmethod
    def _state(module: ModuleAttempt) -> dict[str, Any] | None:
        inputs = module.routing_inputs
        return inputs if inputs and "served" in inputs else None

    def _pool(self, module: ModuleAttempt) -> list[adaptive.PoolItem]:
        return [adaptive.PoolItem(i.position, qv.difficulty, qv.question.domain)
                for i, qv in self._items(module)]

    def _served_items(self, module: ModuleAttempt) -> list[tuple[FormItem, QuestionVersion]]:
        """Items the student met, in the order served (all items for staged exams)."""
        items = self._items(module)
        state = self._state(module)
        if state is None:
            return items
        by_pos = {i.position: (i, v) for i, v in items}
        return [by_pos[p] for p in state["served"] if p in by_pos]

    def _unreached(self, module: ModuleAttempt) -> int:
        state = self._state(module)
        return max(0, state["questions"] - len(state["served"])) if state else 0

    def _answers(self, module: ModuleAttempt) -> dict[int, str | None]:
        responses = {r.question_version_id: r for r in self.db.scalars(select(Response).where(
            Response.module_attempt_id == module.id))}
        return {i.position: (responses[v.id].answer if v.id in responses else None)
                for i, v in self._served_items(module)}

    def next_question(self, user: User, attempt_id: UUID, section: str, module_no: int,
                      after: int) -> dict[str, Any]:
        """GMAT: the current question is answered; serve the next one (or open the review).

        `after` is the position the student just answered, so a repeated request does nothing
        (idempotent): once the server has moved on, `after` is no longer the current question.
        """
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        module = self._open(attempt) if attempt.status == "in_progress" else None
        if module is None or (module.section, module.module_no) != (section, module_no):
            return self._view(attempt)
        state = self._state(module)
        if state is None:
            raise Conflict("not_adaptive")
        if adaptive.current(state) != after:
            return self._view(attempt)
        answers = self._answers(module)
        if not answers.get(after):
            raise Conflict("answer_required")
        qv = next(v for i, v in self._items(module) if i.position == after)
        ok = self._is_correct(qv, answers[after] or "")
        module.routing_inputs = adaptive.advance(state, self._pool(module), ok, answers)
        self.db.flush()
        return self._view(attempt)

    def _begin_next_section(self, attempt: ExamAttempt, at: datetime) -> None:
        if attempt.flow is not None and attempt.status == "break" and attempt.break_deadline_at:
            began = attempt.break_deadline_at - BREAK
            finished = len({m.section for m in self._modules(attempt)})
            skipped = at - began < SKIP_BREAK_WITHIN and finished == 1
            attempt.flow = {**attempt.flow, "break_used": not skipped}
        sections, _ = self._flow(attempt)
        done = {m.section for m in self._modules(attempt)}
        upcoming = next(sec for sec in sections if sec not in done)
        attempt.status = "in_progress"
        self._open_module(attempt, self._profile(attempt), upcoming, 1, "standard", at)
        self.db.flush()

    def _policy(self, attempt: ExamAttempt, section: str | None = None) -> str:
        """The routing policy version stored with the form (invariant 3)."""
        stmt = select(FormRouting.routing_policy_version).where(
            FormRouting.form_id == attempt.form_id)
        if section:
            stmt = stmt.where(FormRouting.section == section)
        return self.db.scalar(stmt) or routing.ROUTING_POLICY_VERSION

    # ---- closing, routing, scoring ----------------------------------------------------
    def _items(self, module: ModuleAttempt) -> list[tuple[FormItem, QuestionVersion]]:
        rows = self.db.execute(
            select(FormItem, QuestionVersion)
            .join(QuestionVersion, QuestionVersion.id == FormItem.question_version_id)
            .where(FormItem.form_module_id == module.form_module_id)
            .order_by(FormItem.position)).all()
        return [(i, v) for i, v in rows]

    def _mark(self, module: ModuleAttempt) -> tuple[int, int]:
        """Mark every saved answer of a module; returns (scored correct, scored total)."""
        responses = {r.question_version_id: r for r in self.db.scalars(select(Response).where(
            Response.module_attempt_id == module.id))}
        correct, total = 0, self._unreached(module)  # unreached GMAT questions count as wrong
        for item, qv in self._served_items(module):
            resp = responses.get(qv.id)
            ok = False
            if resp is not None:
                resp.is_pretest = item.is_pretest
                if resp.answer:
                    ok = self._is_correct(qv, resp.answer)
                resp.is_correct = ok
                resp.spr_normaliser_version = marking.SPR_NORMALISER_VERSION
            if not item.is_pretest:
                total += 1
                correct += 1 if ok else 0
        self.db.flush()
        return correct, total

    @staticmethod
    def _is_correct(qv: QuestionVersion, answer: str) -> bool:
        return marking.mark_typed(qv.answer_type, answer, qb.answer_key(qv),
                                  qb.accepted_answers(qv))

    def _close(self, attempt: ExamAttempt, module: ModuleAttempt, reason: str,
               at: datetime) -> None:
        module.closed_at, module.close_reason = at, reason
        if reason in ("interrupted", "abandoned"):
            return  # never marked, routed or scored
        raw, scored = self._mark(module)
        if (module.module_no == 1 and self._state(module) is None
                and not forms.is_linear(forms.structure(attempt.exam_code))):
            cut = self.db.scalar(select(FormRouting.cut_raw).where(
                FormRouting.form_id == attempt.form_id, FormRouting.section == module.section,
                FormRouting.routing_policy_version == self._policy(attempt, module.section)))
            if cut is None:
                cut = routing.cut_for(scored)
            variant = routing.route(raw, cut)
            module.routing_policy_version = self._policy(attempt, module.section)
            module.routing_inputs = {"raw_correct": raw, "scored": scored, "cut_raw": cut,
                                     "variant": variant}
            self._open_module(attempt, self._profile(attempt), module.section, 2, variant, at)
        else:
            sections, break_after = self._flow(attempt)
            if attempt.flow is not None and not attempt.flow.get("break_used") \
                    and module.section in sections[:2]:
                break_after = module.section  # GMAT: optional break after section 1 or 2
            if module.section != sections[-1]:
                if module.section == break_after:
                    attempt.status, attempt.break_deadline_at = "break", at + BREAK
                else:
                    self._begin_next_section(attempt, at)
            else:
                attempt.status, attempt.submitted_at = "submitted", at
                self._score(attempt)
        self.db.flush()

    def _score(self, attempt: ExamAttempt) -> None:
        counts: dict[str, Any] = {"sections": {}, "domains": {}, "skills": {}}
        for module in self._modules(attempt):
            sec = counts["sections"].setdefault(
                module.section, {"correct": 0, "scored": 0, "modules": {}})
            correct, scored = 0, self._unreached(module)
            answered = 0
            responses = {r.question_version_id: r for r in self.db.scalars(select(Response).where(
                Response.module_attempt_id == module.id))}
            for item, qv in self._served_items(module):
                answered += 1 if responses.get(qv.id) and responses[qv.id].answer else 0
                if item.is_pretest:
                    continue
                ok = bool(responses.get(qv.id) and responses[qv.id].is_correct)
                skill, domain = qb.skill_and_domain(self.db, qv)
                for bucket, name in ((counts["domains"], domain), (counts["skills"], skill)):
                    row = bucket.setdefault(name, {"correct": 0, "scored": 0})
                    row["scored"] += 1
                    row["correct"] += 1 if ok else 0
                scored += 1
                correct += 1 if ok else 0
            sec["modules"][str(module.module_no)] = {
                "correct": correct, "scored": scored, "close_reason": module.close_reason,
                "route": (module.routing_inputs or {}).get("variant"), "answered": answered}
            sec["answered"] = sec.get("answered", 0) + answered
            state = self._state(module)
            if state is not None:
                sec["modules"][str(module.module_no)]["unreached"] = self._unreached(module)
                sec["modules"][str(module.module_no)]["band"] = max(state["bands"])
            sec["correct"] += correct
            sec["scored"] += scored
        # A section nobody touched (a walked-away mock, or a module handed in empty) makes the
        # whole attempt "incomplete": its counts are shown, but it is not in the trend and its
        # answers do not feed the skill map.
        counts["incomplete"] = [name for name, sec in counts["sections"].items()
                                if not sec.get("answered")]
        attempt.counts_in_reports = not counts["incomplete"]
        # No score estimate yet: it needs the approved item parameter set (see BUILD_PLAN 3A).
        self.db.add(ScoreReport(
            exam_attempt_id=attempt.id, counts=counts, estimate=None,
            score_method_version=COUNTS_METHOD_VERSION,
            routing_policy_version=self._policy(attempt),
            spr_normaliser_version=marking.SPR_NORMALISER_VERSION))
        attempt.status = "scored"
        self.db.flush()

    @staticmethod
    def _label(attempt: ExamAttempt) -> str:
        return f"Examutor simulation; not an official {exams.get(attempt.exam_code).short} score"

    # ---- student actions --------------------------------------------------------------
    def view(self, user: User, attempt_id: UUID) -> dict[str, Any]:
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        return self._view(attempt)

    def state(self, attempt: ExamAttempt) -> dict[str, Any]:
        return self._view(attempt)

    def _view(self, attempt: ExamAttempt) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": str(attempt.id), "mode": attempt.mode, "status": attempt.status,
            "server_now": self.now().isoformat(),
            "label": self._label(attempt),
            # What the student may use; the app only shows it. The built-in calculator is free.
            "features": {"desmos": entitlements.has_desmos(
                self.settings, attempt.student_profile_id, self.db)},
            "exam": attempt.exam_code,
            "rules": mock_rules.build(attempt.exam_code, attempt.mode),
        }
        if attempt.flow is not None:
            done = [m.section for m in self._modules(attempt) if m.closed_at is not None]
            out["section_order"] = attempt.flow["order"]
            out["sections_done"] = done
        if attempt.status == "break" and attempt.break_deadline_at:
            sections, _ = self._flow(attempt)
            done_sections = {m.section for m in self._modules(attempt)}
            out["rules"]["after_break"] = next(
                (sec for sec in sections if sec not in done_sections), None)
            out["break_deadline_at"] = attempt.break_deadline_at.isoformat()
            out["can_end_break_early"] = attempt.mode == "practice" or attempt.flow is not None
            if attempt.flow is not None:
                out["break_optional"] = True
        if attempt.status == "abandoned":
            out["answered"] = self._answered(attempt)
        module = self._open(attempt) if attempt.status == "in_progress" else None
        if module is not None:
            out["module"] = self._module_view(module)
            out["module"]["calculator"] = mock_rules.has_calculator(attempt.exam_code,
                                                                   module.section)
        return out

    def _answered(self, attempt: ExamAttempt) -> int:
        return len(list(self.db.scalars(
            select(Response.id).join(ModuleAttempt, ModuleAttempt.id == Response.module_attempt_id)
            .where(ModuleAttempt.exam_attempt_id == attempt.id, Response.answer.is_not(None)))))

    def current(self, user: User, student_id: UUID) -> dict[str, Any] | None:
        """The student's live exam, if any, so the home screen can offer Resume or End."""
        profile = self.identity.owned_profile(user, student_id)
        live = self.db.scalar(select(ExamAttempt).where(
            ExamAttempt.student_profile_id == profile.id, ExamAttempt.status.in_(LIVE)))
        if live is None:
            return None
        self.settle(live)
        if live.status not in LIVE:
            return None
        out = self._view(live)
        module = self._open(live) if live.status == "in_progress" else None
        if module is not None:  # the home screen needs the clock, not the questions
            out["module"] = {"section": module.section, "module_no": module.module_no,
                             "deadline_at": module.deadline_at.isoformat()}
        return out

    def _module_view(self, module: ModuleAttempt) -> dict[str, Any]:
        responses = {r.question_version_id: r for r in self.db.scalars(select(Response).where(
            Response.module_attempt_id == module.id))}
        questions = []
        for number, (item, qv) in enumerate(self._served_items(module), start=1):
            r = responses.get(qv.id)
            questions.append({
                "position": item.position, "number": number, "question": qb.public_view(qv),
                "answer": r.answer if r else None, "flagged": bool(r and r.flagged),
                "eliminated": (r.eliminated if r else None) or [],
                "revision": r.revision if r else 0})
        out = {"section": module.section, "module_no": module.module_no,
               "started_at": module.started_at.isoformat(),
               "deadline_at": module.deadline_at.isoformat(), "questions": questions}
        state = self._state(module)
        if state is not None:  # never the bands: they would reveal right and wrong answers
            out["adaptive"] = {
                "phase": state["phase"], "total": state["questions"],
                "served": len(state["served"]), "current": adaptive.current(state),
                "edits_left": gmat_flow.MAX_EDITS - state["edits_used"],
                "policy": state["policy"]}
        return out

    def save(self, user: User, attempt_id: UUID, section: str, module_no: int, position: int,
             answer: str | None, revision: int, flagged: bool, eliminated: list[str],
             dwell_ms: int) -> dict[str, Any]:
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        module = self.db.scalar(select(ModuleAttempt).where(
            ModuleAttempt.exam_attempt_id == attempt.id, ModuleAttempt.section == section,
            ModuleAttempt.module_no == module_no))
        if module is None:
            raise NotFound
        item_row = next(((i, v) for i, v in self._items(module) if i.position == position), None)
        if item_row is None:
            raise NotFound
        _item, qv = item_row
        clean = self._clean_answer(qv, answer)
        if module.closed_at is not None or attempt.status not in LIVE:
            self._event(module, qv, revision, clean, False, "module_closed")
            raise Conflict("module_closed")
        state = self._state(module)
        if state is not None:
            if position not in state["served"]:
                raise NotFound  # not served yet: the student cannot see it
            before = self._answers(module).get(position)
            if clean != before:
                if state["phase"] == adaptive.ANSWERING and position != adaptive.current(state):
                    self._event(module, qv, revision, clean, False, "locked")
                    return {"accepted": False, "reason": "locked", "revision": revision}
                if state["phase"] == adaptive.REVIEW:
                    ok, why, new_state = adaptive.edit(state, self._answers(module), position,
                                                       clean)
                    if not ok:
                        self._event(module, qv, revision, clean, False, why)
                        return {"accepted": False, "reason": why, "revision": revision}
                    module.routing_inputs = new_state
        row = self.db.scalar(select(Response).where(
            Response.module_attempt_id == module.id, Response.question_version_id == qv.id))
        now = self.now()
        if row is None:
            row = Response(module_attempt_id=module.id, question_version_id=qv.id, revision=-1,
                           first_seen_at=now, visits=1, dwell_ms=0, flagged=False)
            self.db.add(row)
        same = (row.answer, row.flagged, row.eliminated or []) == (clean, flagged, eliminated)
        if revision < row.revision or (revision == row.revision and not same):
            self._event(module, qv, revision, clean, False, "stale")
            return {"accepted": False, "reason": "stale", "revision": row.revision}
        row.answer, row.flagged, row.eliminated = clean, flagged, eliminated
        row.revision, row.last_changed_at = revision, now
        row.dwell_ms = max(row.dwell_ms, min(max(dwell_ms, 0), 3_600_000))
        module.last_viewed_position = position
        self._event(module, qv, revision, clean, True, None)
        return {"accepted": True, "revision": row.revision,
                "deadline_at": module.deadline_at.isoformat(), "server_now": now.isoformat()}

    @staticmethod
    def _clean_answer(qv: QuestionVersion, raw: str | None) -> str | None:
        if raw is None or not raw.strip():
            return None
        answer = marking.normalise_answer(qv.answer_type, raw)
        if not answer:
            return None
        options, parts = qb.answer_shape(qv)
        if problem := marking.entry_problem(qv.answer_type, answer, options, parts):
            raise BadAnswer(problem)
        return answer

    def _event(self, module: ModuleAttempt, qv: QuestionVersion, revision: int,
               answer: str | None, accepted: bool, reason: str | None) -> None:
        self.db.add(ResponseEvent(module_attempt_id=module.id, question_version_id=qv.id,
                                  revision=revision, answer=answer, accepted=accepted,
                                  rejected_reason=reason, received_at=self.now()))
        self.db.flush()

    def finish_module(self, user: User, attempt_id: UUID, section: str,
                      module_no: int) -> dict[str, Any]:
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        module = self._open(attempt) if attempt.status == "in_progress" else None
        if module is not None and (module.section, module.module_no) == (section, module_no):
            self._close(attempt, module, "finished", self.now())
        return self._view(attempt)  # already closed: a retry just shows the current state

    def begin_math(self, user: User, attempt_id: UUID) -> dict[str, Any]:
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        if attempt.status == "break":
            over = attempt.break_deadline_at is not None and self.now() >= attempt.break_deadline_at
            if attempt.mode == "mock" and not over and attempt.flow is None:
                raise Conflict("break_not_over")  # the GMAT break is optional: skip any time
            self._begin_next_section(attempt, self.now())
        return self._view(attempt)

    def restart(self, user: User, attempt_id: UUID) -> ExamAttempt:
        old = self.owned_attempt(user, attempt_id)
        successor = self.db.scalar(select(ExamAttempt).where(
            ExamAttempt.restarted_from_id == old.id))
        if successor is not None:
            return successor  # a retry returns the attempt already created
        self.settle(old)
        if old.status not in LIVE:
            raise Conflict("not_running")
        if old.restarted_from_id is not None:
            # One restart per mock: each new form is a fresh look at about a hundred questions.
            raise Conflict("You have already started this mock again once. "
                           "If something is still wrong, tell the examiner.")
        module = self._open(old)
        if module is not None:
            self._close(old, module, "interrupted", self.now())
        old.status, old.counts_in_reports = "interrupted", False
        self.db.flush()
        order = list(old.flow["order"]) if old.flow else None
        return self.start(user, old.student_profile_id, old.mode, restarted_from=old.id,
                          exam=old.exam_code, section_order=order)

    def abandon(self, user: User, attempt_id: UUID) -> dict[str, Any]:
        """The student leaves for good: answers so far are kept, nothing is scored or counted.

        Repeating the request returns the same ended attempt (idempotent). An exam the clock has
        already finished stays finished: it cannot be turned into an abandoned one afterwards.
        """
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        if attempt.status == "abandoned":
            return self._view(attempt)
        if attempt.status not in LIVE:
            raise Conflict("not_running")
        module = self._open(attempt)
        if module is not None:
            self._close(attempt, module, "abandoned", self.now())
        attempt.status, attempt.counts_in_reports = "abandoned", False
        self.db.flush()
        return self._view(attempt)

    def report(self, user: User, attempt_id: UUID) -> dict[str, Any]:
        attempt = self.owned_attempt(user, attempt_id)
        self.settle(attempt)
        if attempt.status != "scored":
            raise Conflict("not_finished")
        rep = self.db.scalar(select(ScoreReport).where(
            ScoreReport.exam_attempt_id == attempt.id))
        assert rep is not None  # noqa: S101 - written in the same step as 'scored'
        review: list[dict[str, Any]] = []
        timed: list[mock_pace.Timed] = []
        met_before = self.seen_questions(attempt.student_profile_id, attempt.exam_code, attempt)
        repeated = 0
        for module in self._modules(attempt):
            responses = {r.question_version_id: r for r in self.db.scalars(select(Response).where(
                Response.module_attempt_id == module.id))}
            state = self._state(module)
            adaptive_section = state is not None
            served = self._served_items(module)
            # This module's own allowance per question (extended time included).
            target = mock_pace.target_seconds(
                (module.deadline_at - module.started_at).total_seconds(),
                state["questions"] if state is not None else len(served))
            for number, (item, qv) in enumerate(served, start=1):
                r = responses.get(qv.id)
                seconds = mock_pace.seconds_of(r.dwell_ms) if r and r.answer else None
                correct = bool(r and r.is_correct)
                repeated += 1 if not item.is_pretest and qv.question_id in met_before else 0
                timed.append({"section": module.section, "seconds": seconds, "target": target,
                              "correct": correct})
                review.append({
                    "section": module.section, "module_no": module.module_no,
                    "position": item.position, "counted": not item.is_pretest,
                    **({"number": number} if adaptive_section else {}),
                    "your_answer": r.answer if r else None,
                    "correct": correct,
                    "seconds": seconds, "pace": mock_pace.label(seconds, target),
                    "question": qb.public_view(qv), "feedback": qb.feedback_view(qv)})
        return {"id": str(attempt.id), "mode": attempt.mode, "exam": attempt.exam_code,
                "unit": mock_rules.unit_name(attempt.exam_code), "counts": rep.counts,
                "estimate": rep.estimate, "score_method_version": rep.score_method_version,
                "routing_policy_version": rep.routing_policy_version,
                "label": self._label(attempt), "pacing": mock_pace.summarise(timed),
                "repeated_questions": repeated, "review": review}

    def history(self, user: User, student_id: UUID, exam_code: str | None = None,
                limit: int = 20) -> dict[str, Any]:
        """The student's finished mocks, oldest first, with exact counts: the trend.

        Only scored attempts appear (an ended or restarted test is never scored). Counts are
        the stored score report's, so the trend can never disagree with a report.
        """
        profile = self.identity.owned_profile(user, student_id)
        query = select(ExamAttempt).where(
            ExamAttempt.student_profile_id == profile.id, ExamAttempt.status == "scored")
        if exam_code is not None:
            query = query.where(ExamAttempt.exam_code == exam_code)
        attempts = list(self.db.scalars(
            query.order_by(ExamAttempt.submitted_at.desc(), ExamAttempt.created_at.desc())
            .limit(limit)))
        mocks: list[dict[str, Any]] = []
        for attempt in reversed(attempts):
            rep = self.db.scalar(select(ScoreReport).where(
                ScoreReport.exam_attempt_id == attempt.id)
                .order_by(ScoreReport.created_at.desc()).limit(1))
            if rep is None:
                continue
            finished = attempt.submitted_at or attempt.created_at
            mocks.append({"id": str(attempt.id), "exam": attempt.exam_code, "mode": attempt.mode,
                          "finished_at": finished.isoformat(), "estimate": rep.estimate,
                          "score_method_version": rep.score_method_version,
                          **mock_pace.trend_row(rep.counts)})
        return {"trend_version": mock_pace.MOCK_PACE_VERSION, "mocks": mocks}


class NoForm(Exception):
    """The bank does not have enough servable questions to build a form yet."""
