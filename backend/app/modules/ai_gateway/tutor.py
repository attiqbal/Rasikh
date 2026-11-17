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
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import builtin
from app.modules.ai_gateway.context import (
    GroundedContext,
    SkillHelp,
    Suggestion,
    TrapNote,
)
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
# Words a student might use about harm to themselves, or about being harmed. Checked before
# anything else, for the built-in tutor and the AI alike; teen phrasings included on purpose.
_CRISIS = re.compile(
    r"\b(kill(ing)? myself|kms|suicid\w*|self[- ]?harm\w*|hurt(ing)? myself|cut(ting)? myself|"
    r"want(ed)? to die|wanna die|end (it all|my life)|unaliv\w*|don'?t want to (live|be alive|"
    r"be here anymore)|no reason to live|better off dead|starv(e|ing) myself|abuse[ds]?|abusing|"
    r"being (bullied|hurt|hit)|(hits|hurts|touches) me|not safe at home)\b",
    re.IGNORECASE)
CRISIS_REPLY = ("I'm really glad you said something. This is bigger than a study question. "
                "Please talk to a trusted adult, like a parent, teacher or school counselor, "
                "today. If you might be in danger, contact your local emergency number. In the US "
                "you can call or text 988 at any time.")
CRISIS_SUGGESTIONS = (Suggestion("I'm OK, back to the question", "back to the question"),)
__all__ = ["CRISIS_REPLY", "GroundedContext", "LessonContext", "SkillHelp", "Suggestion",
           "TrapNote", "TutorGateway", "TutorReply", "erase_student", "fixed_hint",
           "hint_source", "mask_personal_data", "purge_expired"]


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
    suggestions: tuple[Suggestion, ...] = ()


def fixed_hint(ctx: GroundedContext, level: int) -> str:
    """The item's own hint for this level, else the skill playbook's, else generic wording."""
    if len(ctx.hints) >= level:
        return ctx.hints[level - 1]
    if ctx.skill and len(ctx.skill.hints) >= level:
        return ctx.skill.hints[level - 1]
    return _FIXED_HINTS[level]


def hint_source(ctx: GroundedContext, level: int) -> str:
    """Where fixed_hint's text comes from: the item, the skill playbook, or generic wording."""
    if len(ctx.hints) >= level:
        return "stored"
    return "skill" if ctx.skill and len(ctx.skill.hints) >= level else "generic"


def mask_personal_data(text: str) -> str:
    return _PHONE.sub("[number]", _EMAIL.sub("[email]", text))[:MAX_MESSAGE_CHARS]


def _material(ctx: GroundedContext, mode: str, message: str, level: int = 0,
              step: int = 0) -> str:
    parts = ["<material>"]
    if ctx.stimulus:
        parts.append(f"PASSAGE: {ctx.stimulus}")
    parts += [f"QUESTION: {ctx.stem}", "OPTIONS: " + " | ".join(ctx.options)]
    if ctx.skill:
        parts += [f"SKILL: {ctx.skill.name}. {ctx.skill.big_idea}",
                  "METHOD: " + " / ".join(ctx.skill.method)]
    if mode == "hint":  # skill-level and item hints never hold the answer
        ladder = [fixed_hint(ctx, n) for n in (1, 2, 3)]
        parts.append(f"HINT_LADDER (you are at level {level}): " + " / ".join(ladder))
    if mode == "explain":  # the key and explanation are shown to the model only after answering
        parts += [f"KEY: {ctx.correct_answer}", f"EXPLANATION: {ctx.explanation}",
                  f"STUDENT_ANSWER: {ctx.student_answer or ''}"]
        if ctx.steps:
            parts.append("STEPS: " + " / ".join(ctx.steps))
        if ctx.rationales:
            parts.append("WHY_WRONG: " + " | ".join(f"{k}: {v}" for k, v in
                                                    sorted(ctx.rationales.items())))
        if ctx.traps:
            parts.append("TRAPS: " + " | ".join(f"{k}: {t.name} ({t.one_liner})" for k, t in
                                                sorted(ctx.traps.items())))
            often = sorted({t.name for t in ctx.traps.values() if t.often})
            if often:
                parts.append("STUDENT_OFTEN_CAUGHT_BY: " + ", ".join(often))
        if ctx.confidence:
            parts.append(f"STUDENT_CONFIDENCE: {ctx.confidence}")
        if step:
            parts.append(f"WALKTHROUGH_STEP: {step + 1}")
    parts.append("</material>")
    if message:
        parts.append(f"<student_message>{message}</student_message>")
    return "\n".join(parts)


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
        if builtin.intent_of(masked) == "personal":  # never sent to an AI, never kept
            return self._builtin(student_id, None, "lesson", 0, builtin.PERSONAL_REPLY, ref)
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
            level: int, message: str = "", step: int = 0) -> TutorReply:
        if mode not in ("hint", "explain") or (mode == "hint" and level not in (1, 2, 3)):
            raise ValueError("bad tutor request")
        masked = mask_personal_data(message.strip())
        if masked and _CRISIS.search(masked):
            reply = self._finish(student_id, version_id, mode, level, masked, "refused",
                                 CRISIS_REPLY, "stored", 0, 0, "safety_message")
            return TutorReply(reply.text, reply.source, reply.outcome, reply.prompt_version,
                              CRISIS_SUGGESTIONS)
        coached = builtin.coach(ctx, masked, step) if mode == "explain" else None
        chips = coached.suggestions if coached else ()
        if self.provider is None:
            return self._builtin(student_id, version_id, mode, level,
                                 coached.text if coached else fixed_hint(ctx, level),
                                 suggestions=chips)
        if masked and builtin.intent_of(masked) == "personal":
            # A personal detail: answer with the fixed reminder, and send nothing to the AI.
            return self._builtin(student_id, version_id, mode, level, builtin.PERSONAL_REPLY,
                                 suggestions=chips)
        stored = coached.text if coached else fixed_hint(ctx, level)
        if self.turns_today(student_id) >= self.daily_cap:
            return self._chips(self._finish(student_id, version_id, mode, level, masked, "capped",
                                            stored, "stored", 0, 0, "daily_cap"), chips)
        request = ProviderRequest(SYSTEM, _material(ctx, mode, masked, level, step), mode, level)
        try:
            result = self.provider.complete(request)
            data = json.loads(result.text)
            reply, stated = data["reply"], data.get("stated_answer")
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("empty reply")
            if stated is not None and not (isinstance(stated, str) and ctx.matches_key(stated)):
                return self._chips(self._finish(
                    student_id, version_id, mode, level, masked, "fell_back", stored, "stored",
                    result.tokens_in, result.tokens_out, "stated_answer_mismatch"), chips)
            if mode == "hint" and self._leaks_key(reply, ctx):
                return self._finish(student_id, version_id, mode, level, masked, "fell_back",
                                    stored, "stored", result.tokens_in, result.tokens_out,
                                    "hint_revealed_answer")
            return self._chips(self._finish(student_id, version_id, mode, level, masked, "served",
                                            reply.strip(), "ai", result.tokens_in,
                                            result.tokens_out, None), chips)
        except (ProviderError, ValueError, KeyError, TypeError) as exc:
            return self._chips(self._finish(student_id, version_id, mode, level, masked,
                                            "fell_back", stored, "stored", 0, 0,
                                            type(exc).__name__), chips)

    # ---- helpers ----
    @staticmethod
    def _chips(reply: TutorReply, chips: tuple[Suggestion, ...]) -> TutorReply:
        return TutorReply(reply.text, reply.source, reply.outcome, reply.prompt_version, chips)

    def _builtin(self, student_id: UUID, version_id: UUID | None, mode: str, level: int,
                 text: str, context_ref: str | None = None,
                 suggestions: tuple[Suggestion, ...] = ()) -> TutorReply:
        """A built-in answer. Nothing went to an AI, so the student's words are not kept."""
        return self._chips(self._finish(
            student_id, version_id, mode, level, "", "served", text, "builtin", 0, 0, None,
            builtin.BUILTIN_VERSION, context_ref, builtin.MODEL_LABEL), suggestions)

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


def purge_expired(db: Session, at: datetime) -> int:
    """Delete tutor records past their 90 days (the daily retention job calls this)."""
    result = db.execute(delete(TutorInteraction).where(TutorInteraction.expires_at <= at))
    db.flush()
    return int(getattr(result, "rowcount", 0) or 0)


def erase_student(db: Session, student_id: UUID) -> int:
    """Delete every tutor record of a student (called when a guardian deletes the student).

    The table has no foreign key, so the cascade from the student profile does not reach it.
    """
    result = db.execute(delete(TutorInteraction).where(
        TutorInteraction.student_profile_id == student_id))
    db.flush()
    return int(getattr(result, "rowcount", 0) or 0)
