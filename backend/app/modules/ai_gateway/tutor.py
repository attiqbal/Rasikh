"""Tutor gateway: masks personal data, calls a provider, validates and verifies the output,
and falls back to stored human-written text on any doubt.

This module must not import scoring, assessment or billing (enforced by import-linter). The
caller passes in what it needs as plain data and a `matches_key` function, so the gateway can
check a stated answer without knowing how answers are marked (invariant 1).

With no provider (no AI configured, or the student has no AI add-on or AI consent) the gateway
answers with the built-in tutor, which only picks stored, human-written text (`builtin.py`).
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import builtin
from app.modules.ai_gateway.models import TutorInteraction
from app.modules.ai_gateway.prompts import (
    LESSON_PROMPT_VERSION,
    LESSON_SYSTEM,
    PROMPT_VERSION,
    SYSTEM,
)
from app.modules.ai_gateway.provider import (
    AIProvider,
    ProviderError,
    ProviderRequest,
)

RETENTION = timedelta(days=90)
MAX_MESSAGE_CHARS = 600
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s().-]?){7,15}(?!\d)")
_FIXED_HINTS = {
    1: "Reread the question and say in your own words what it asks you to find.",
    2: "Think about which skill this question is testing and what method goes with it.",
    3: "Write down what you know, do the first step of the method, and see what is left.",
}
_CRISIS = re.compile(r"\b(kill myself|suicide|self[- ]harm|hurt myself|want to die|abuse[ds]?)\b",
                     re.IGNORECASE)
CRISIS_REPLY = ("I'm really glad you said something. This is bigger than a study question. "
                "Please talk to a trusted adult, like a parent, teacher or school counselor, "
                "today. If you might be in danger, contact your local emergency number. In the US "
                "you can call or text 988 at any time.")


@dataclass(frozen=True)
class GroundedContext:
    """Everything the tutor may use, supplied by the caller. No personal data."""

    stem: str
    stimulus: str | None
    options: list[str]
    correct_answer: str
    explanation: str
    student_answer: str | None
    matches_key: Callable[[str], bool]
    hints: tuple[str, ...] = ()  # human-written ladder from the item, levels 1 to 3
    rationales: dict[str, str] = field(default_factory=dict)  # why each wrong choice is wrong
    steps: tuple[str, ...] = ()  # human-written solution steps


@dataclass(frozen=True)
class LessonContext:
    """What the tutor may use to answer a question about a lesson: the notes the student has
    reached, as plain text (never the checkpoint question). No personal data."""

    ref: str  # lesson id, stored with the interaction
    title: str
    notes: str  # everything before the current section
    current: str  # the section the student is on


@dataclass(frozen=True)
class TutorReply:
    text: str
    source: str  # "ai", "builtin" (no AI configured or allowed) or "stored" (an AI fallback)
    outcome: str  # served, fell_back, refused, capped
    prompt_version: str = PROMPT_VERSION


def fixed_hint(ctx: GroundedContext, level: int) -> str:
    """The item's own hint for this level when it has one, otherwise generic wording."""
    return ctx.hints[level - 1] if len(ctx.hints) >= level else _FIXED_HINTS[level]


def mask_personal_data(text: str) -> str:
    return _PHONE.sub("[number]", _EMAIL.sub("[email]", text))[:MAX_MESSAGE_CHARS]


def _material(ctx: GroundedContext, mode: str, message: str) -> str:
    parts = ["<material>"]
    if ctx.stimulus:
        parts.append(f"PASSAGE: {ctx.stimulus}")
    parts += [f"QUESTION: {ctx.stem}", "OPTIONS: " + " | ".join(ctx.options)]
    if mode == "explain":  # the key and explanation are shown to the model only after answering
        parts += [f"KEY: {ctx.correct_answer}", f"EXPLANATION: {ctx.explanation}",
                  f"STUDENT_ANSWER: {ctx.student_answer or ''}"]
    parts.append("</material>")
    if message:
        parts.append(f"<student_message>{message}</student_message>")
    return "\n".join(parts)


def _builtin_explain(ctx: GroundedContext, message: str) -> str:
    return builtin.explain_reply(
        options=ctx.options, correct_answer=ctx.correct_answer, explanation=ctx.explanation,
        student_answer=ctx.student_answer, rationales=ctx.rationales, steps=ctx.steps,
        hints=ctx.hints, message=message)


def _builtin_lesson(ctx: LessonContext, message: str) -> str:
    return builtin.lesson_reply(title=ctx.title, notes=ctx.notes, current=ctx.current,
                                message=message)


class TutorGateway:
    """`provider` None means no AI: every turn is answered by the built-in tutor."""

    def __init__(self, db: Session, provider: AIProvider | None, model_label: str = "unknown",
                 daily_cap: int = 30, now: Callable[[], datetime] | None = None) -> None:
        self.db, self.provider, self.model_label = db, provider, model_label
        self.daily_cap = daily_cap
        self._now = now or (lambda: datetime.now(UTC))

    def turns_today(self, student_id: UUID) -> int:
        since = self._now() - timedelta(days=1)
        return int(self.db.scalar(
            select(func.count()).select_from(TutorInteraction).where(
                TutorInteraction.student_profile_id == student_id,
                TutorInteraction.created_at >= since,
                TutorInteraction.model != builtin.MODEL_LABEL,  # the cap is for AI turns only
                TutorInteraction.outcome.in_(("served", "fell_back"))),
        ) or 0)

    def ask_lesson(self, student_id: UUID, ctx: LessonContext, message: str) -> TutorReply:
        """Answer a student's question from the lesson notes only. Nothing here can change a
        score, and a stated value must appear in the notes or the stored fallback is shown."""
        masked = mask_personal_data(message.strip())
        if not masked:
            raise ValueError("bad tutor request")
        pv, ref = LESSON_PROMPT_VERSION, ctx.ref

        def done(outcome: str, text: str, source: str, tin: int, tout: int,
                 reason: str | None) -> TutorReply:
            return self._finish(student_id, None, "lesson", 0, masked, outcome, text, source,
                                tin, tout, reason, pv, ref)

        if _CRISIS.search(masked):
            return done("refused", CRISIS_REPLY, "stored", 0, 0, "safety_message")
        if self.provider is None:
            return self._builtin(student_id, None, "lesson", 0, _builtin_lesson(ctx, masked), ref)
        if self.turns_today(student_id) >= self.daily_cap:
            return done("capped", _builtin_lesson(ctx, masked), "stored", 0, 0, "daily_cap")
        material = (f"<material>\nLESSON: {ctx.title}\nNOTES SO FAR: {ctx.notes}\n"
                    f"CURRENT: {ctx.current}\n</material>\n"
                    f"<student_message>{masked}</student_message>")
        try:
            result = self.provider.complete(ProviderRequest(LESSON_SYSTEM, material, "lesson", 0))
            data = json.loads(result.text)
            reply, stated = data["reply"], data.get("stated_answer")
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("empty reply")
            if stated is not None and not (
                    isinstance(stated, str) and stated.strip()
                    and stated.strip().lower() in f"{ctx.notes} {ctx.current}".lower()):
                return done("fell_back", _builtin_lesson(ctx, masked), "stored", result.tokens_in,
                            result.tokens_out, "stated_value_not_in_lesson")
            return done("served", reply.strip(), "ai", result.tokens_in, result.tokens_out, None)
        except (ProviderError, ValueError, KeyError, TypeError) as exc:
            return done("fell_back", _builtin_lesson(ctx, masked), "stored", 0, 0,
                        type(exc).__name__)

    def ask(self, student_id: UUID, version_id: UUID | None, ctx: GroundedContext, mode: str,
            level: int, message: str = "") -> TutorReply:
        if mode not in ("hint", "explain") or (mode == "hint" and level not in (1, 2, 3)):
            raise ValueError("bad tutor request")
        masked = mask_personal_data(message.strip())
        if masked and _CRISIS.search(masked):
            return self._finish(student_id, version_id, mode, level, masked, "refused",
                                CRISIS_REPLY, "stored", 0, 0, "safety_message")
        if self.provider is None:
            return self._builtin(student_id, version_id, mode, level,
                                 self._stored(ctx, mode, level, masked))
        if self.turns_today(student_id) >= self.daily_cap:
            return self._finish(student_id, version_id, mode, level, masked, "capped",
                                self._stored(ctx, mode, level, masked), "stored", 0, 0, "daily_cap")
        request = ProviderRequest(SYSTEM, _material(ctx, mode, masked), mode, level)
        try:
            result = self.provider.complete(request)
            data = json.loads(result.text)
            reply, stated = data["reply"], data.get("stated_answer")
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("empty reply")
            if stated is not None and not (isinstance(stated, str) and ctx.matches_key(stated)):
                return self._finish(student_id, version_id, mode, level, masked, "fell_back",
                                    self._stored(ctx, mode, level, masked), "stored",
                                    result.tokens_in, result.tokens_out, "stated_answer_mismatch")
            if mode == "hint" and self._leaks_key(reply, ctx):
                return self._finish(student_id, version_id, mode, level, masked, "fell_back",
                                    self._stored(ctx, mode, level, masked), "stored",
                                    result.tokens_in, result.tokens_out, "hint_revealed_answer")
            return self._finish(student_id, version_id, mode, level, masked, "served",
                                reply.strip(), "ai", result.tokens_in, result.tokens_out, None)
        except (ProviderError, ValueError, KeyError, TypeError) as exc:
            return self._finish(student_id, version_id, mode, level, masked, "fell_back",
                                self._stored(ctx, mode, level, masked), "stored", 0, 0,
                                type(exc).__name__)

    # ---- helpers ----
    @staticmethod
    def _stored(ctx: GroundedContext, mode: str, level: int, message: str = "") -> str:
        if mode == "explain":
            return _builtin_explain(ctx, message)
        return fixed_hint(ctx, level)

    def _builtin(self, student_id: UUID, version_id: UUID | None, mode: str, level: int,
                 text: str, context_ref: str | None = None) -> TutorReply:
        """A built-in answer. Nothing went to an AI, so the student's words are not kept."""
        return self._finish(student_id, version_id, mode, level, "", "served", text, "builtin",
                            0, 0, None, builtin.BUILTIN_VERSION, context_ref, builtin.MODEL_LABEL)

    @staticmethod
    def _leaks_key(reply: str, ctx: GroundedContext) -> bool:
        low = reply.lower()
        stated = r"(correct|right)\s+(answer|choice|option)\s+(is|would be)|the answer is"
        if re.search(stated, low) or ctx.matches_key(reply.strip().strip(".")):
            return True
        key = ctx.correct_answer.strip()
        if len(key) == 1:  # a lone letter: only an upper-case one beside a pointing word counts
            words = "choose|pick|select|option|choice|answer|is|go with"
            return bool(re.search(rf"\b(?i:{words})\s*\(?{re.escape(key)}\)?\b", reply))
        return any(key.lower() == tok for tok in re.findall(r"[\w./-]+", low))

    def _finish(self, student_id: UUID, version_id: UUID | None, mode: str, level: int,
                message: str, outcome: str, text: str, source: str, tin: int, tout: int,
                reason: str | None, prompt_version: str = PROMPT_VERSION,
                context_ref: str | None = None, model: str | None = None) -> TutorReply:
        now = self._now()
        self.db.add(TutorInteraction(
            student_profile_id=student_id, question_version_id=version_id, mode=mode, level=level,
            context_ref=context_ref, prompt_version=prompt_version, model=model or self.model_label,
            outcome=outcome,
            fallback_reason=reason, tokens_in=tin, tokens_out=tout,
            student_message=message or None, reply=text, expires_at=now + RETENTION))
        self.db.flush()
        return TutorReply(text, source, outcome, prompt_version)


def erase_student(db: Session, student_id: UUID) -> int:
    """Delete every tutor record of a student (called when a guardian deletes the student).

    The table has no foreign key, so the cascade from the student profile does not reach it.
    """
    result = db.execute(delete(TutorInteraction).where(
        TutorInteraction.student_profile_id == student_id))
    db.flush()
    return int(getattr(result, "rowcount", 0) or 0)
