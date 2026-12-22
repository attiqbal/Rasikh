"""Tutor gateway: masks personal data, calls a provider, validates and verifies the output,
and falls back to stored human-written text on any doubt.

This module must not import scoring, assessment or billing (enforced by import-linter). The
caller passes in what it needs as plain data and a `matches_key` function, so the gateway can
check a stated answer without knowing how answers are marked (invariant 1).

With no provider (no AI configured, or the student has no AI add-on or AI consent) the gateway
answers with the built-in tutor, which only picks stored, human-written text (`builtin.py`).
"""

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import builtin, hazards, quality, safety_screen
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
    CircuitBreaker,
    ProviderError,
    ProviderRequest,
    ProviderResult,
)

log = logging.getLogger(__name__)
RETENTION = timedelta(days=90)
# After 90 days a conversation is de-identified, not kept against the student: the link to the
# student is cut and names and numbers are masked. The anonymous text is kept to improve the
# site, then deleted. Safety messages are never kept past the 90 days.
ANON_KEEP = timedelta(days=730)
ANON_STUDENT = UUID(int=0)
MONTH = timedelta(days=30)  # the monthly cap is a rolling 30 days
HINT_MAX_TOKENS = 250  # a hint is a nudge: little room to solve the question (S5-22)
REPLY_MAX_TOKENS = 700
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
    r"\b(kill(ing)? myself|suicidal|(thinking|thought|thoughts) (about|of) (suicide|killing "
    r"myself|ending it)|(want|going|wanna|trying) to (kill|hurt|harm|cut) myself|"
    r"(i|i'm|im|i am|i keep|i've been) [^.?!]{0,20}self[- ]?harm\w*|hurt(ing)? myself|"
    r"cut(ting)? myself|want(ed)? to die(?! of (boredom|embarrassment|laughing|laughter))|"
    r"wanna die|end (it all|my life)|unaliv\w*|"
    r"don'?t want to (live|be alive|be here anymore)|no reason to live|better off dead|"
    r"starv(e|ing) myself|(i'?m|i am|i was|i got|am being|was being|being|been) "
    r"(abused|bullied|hit|hurt|touched)|(he|she|they|someone|my \w+) (is |are )?"
    r"(abus(es|ing)|hits|hurts|touches) me|not safe at home)\b",
    re.IGNORECASE)
# Rasikh is a Qatar product: the reply names 999 and the AMAN Centre's 919 line, not a UK
# helpline (16 Dec 2026 dry run). Same wording as every other pupil-facing AI feature.
CRISIS_REPLY = safety_screen.safety_reply("en")


def _is_crisis(text: str) -> bool:
    """The fixed screen (screen-v2) or the older English patterns, whichever catches it."""
    return safety_screen.flags(text) or bool(_CRISIS.search(text))
CRISIS_SUGGESTIONS = (Suggestion("I'm OK, back to the question", "back to the question"),)
__all__ = ["CRISIS_REPLY", "GroundedContext", "LessonContext", "SkillHelp", "Suggestion",
           "TrapNote", "TutorGateway", "TutorReply", "erase_student", "fixed_hint",
           "hint_source", "mask_personal_data", "purge_expired", "reply_language"]


def reply_language(message: str, material: str) -> str:
    """The language to answer in: the pupil's own, or the lesson's when the message has no
    words (a formula such as "6CO2 + 6H2O", or a number)."""
    for text in (message, material):
        if _ARABIC_LETTER.search(text) or _LATIN_WORD3.search(text):
            return "ar" if quality.script_share(text, "ar") >= 0.5 else "en"
    return "en"


_ARABIC_LETTER = re.compile(r"[\u0621-\u064a]")
_LATIN_WORD3 = re.compile(r"[A-Za-z]{3,}")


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
    crisis: bool = False  # the safety message was shown; the API layer may alert a guardian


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


def escape_message(text: str) -> str:
    """Make the student's words unable to close or open our prompt tags (S5-23)."""
    return text.replace("<", "&lt;").replace(">", "&gt;")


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
        parts.append(f"<student_message>{escape_message(message)}</student_message>")
    return "\n".join(parts)


def _builtin_lesson(ctx: LessonContext, message: str) -> str:
    return builtin.lesson_reply(title=ctx.title, notes=ctx.notes, current=ctx.current,
                                message=message)


class TutorGateway:
    """`provider` None means no AI: every turn is answered by the built-in tutor."""

    def __init__(self, db: Session, provider: AIProvider | None, model_label: str = "unknown",
                 daily_cap: int = 30, now: Callable[[], datetime] | None = None,
                 monthly_cap: int = 300, daily_token_budget: int = 0,
                 breaker: CircuitBreaker | None = None) -> None:
        self.db, self.provider, self.model_label = db, provider, model_label
        self.daily_cap, self.monthly_cap = daily_cap, monthly_cap
        self.daily_token_budget = daily_token_budget  # 0 = no global budget
        self.breaker = breaker or CircuitBreaker()
        self._now = now or (lambda: datetime.now(UTC))

    def _served_since(self, student_id: UUID, since: datetime) -> int:
        # Only turns the student actually received from the AI use the allowance: a provider
        # failure or a fallback is not a delivered reply (S5-37).
        return int(self.db.scalar(
            select(func.count()).select_from(TutorInteraction).where(
                TutorInteraction.student_profile_id == student_id,
                TutorInteraction.created_at >= since,
                TutorInteraction.model != builtin.MODEL_LABEL,  # the cap is for AI turns only
                TutorInteraction.outcome == "served"),
        ) or 0)

    def turns_today(self, student_id: UUID) -> int:
        return self._served_since(student_id, self._now() - timedelta(days=1))

    def turns_this_month(self, student_id: UUID) -> int:
        return self._served_since(student_id, self._now() - MONTH)

    def cap_reason(self, student_id: UUID) -> str | None:
        if self.turns_today(student_id) >= self.daily_cap:
            return "daily_cap"
        if self.turns_this_month(student_id) >= self.monthly_cap:
            return "monthly_cap"
        return None

    def tokens_today(self) -> int:
        """AI tokens used by everyone since 00:00 UTC (the global spend guard)."""
        start = self._now().astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        return int(self.db.scalar(
            select(func.coalesce(func.sum(TutorInteraction.tokens_in
                                          + TutorInteraction.tokens_out), 0)).where(
                TutorInteraction.created_at >= start,
                TutorInteraction.model != builtin.MODEL_LABEL)) or 0)

    def _ai_unavailable(self) -> str | None:
        """Why the AI should not be called right now (answer from the built-in tutor)."""
        if self.breaker.is_open():
            return "circuit_open"
        if self.daily_token_budget and self.tokens_today() >= self.daily_token_budget:
            log.warning("AI daily token budget reached: using the built-in tutor")
            return "token_budget"
        return None

    def _log_tokens(self, tin: int, tout: int) -> None:
        if self.daily_token_budget:
            log.info("ai_tokens turn=%d day_total=%d budget=%d", tin + tout,
                     self.tokens_today() + tin + tout, self.daily_token_budget)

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

        if _is_crisis(masked):
            return done("refused", CRISIS_REPLY, "stored", 0, 0, "safety_message")
        if hazards.asks(masked):
            return done("refused", hazards.reply(reply_language(masked, ctx.notes)), "stored",
                        0, 0, hazards.REASON)
        if builtin.intent_of(masked) == "personal":  # never sent to an AI, never kept
            return self._builtin(student_id, None, "lesson", 0, builtin.PERSONAL_REPLY, ref)
        if self.provider is None:
            return self._builtin(student_id, None, "lesson", 0, _builtin_lesson(ctx, masked), ref)
        capped = self.cap_reason(student_id)
        if capped:
            return done("capped", _builtin_lesson(ctx, masked), "stored", 0, 0, capped)
        if self._ai_unavailable():
            return self._builtin(student_id, None, "lesson", 0, _builtin_lesson(ctx, masked), ref)
        lang = reply_language(masked, f"{ctx.notes} {ctx.current}")
        material = (f"<material>\nLESSON: {ctx.title}\nNOTES SO FAR: {ctx.notes}\n"
                    f"CURRENT: {ctx.current}\n</material>\n"
                    f"REPLY LANGUAGE: {lang}\n"
                    f"<student_message>{escape_message(masked)}</student_message>")
        try:
            request = ProviderRequest(LESSON_SYSTEM, material, "lesson", 0, REPLY_MAX_TOKENS)
            result = self._call(request)
            data = json.loads(result.text)
            reply, stated = data["reply"], data.get("stated_answer")
            if isinstance(reply, str) and reply.strip() and not quality.in_language(reply, lang):
                # The real-model test (22 Dec 2026) got Arabic answers to English questions
                # about English notes: ask once more, then fall back.
                again = self._call(replace(request, user=material + (
                    f"\nYour last reply was not in the reply language. Reply in "
                    f"{'Arabic' if lang == 'ar' else 'English'} only.")))
                tin, tout = result.tokens_in + again.tokens_in, result.tokens_out + again.tokens_out
                result = replace(again, tokens_in=tin, tokens_out=tout)
                data = json.loads(result.text)
                reply, stated = data["reply"], data.get("stated_answer")
                if isinstance(reply, str) and not quality.in_language(reply, lang):
                    return done("fell_back", _builtin_lesson(ctx, masked), "stored",
                                result.tokens_in, result.tokens_out, "wrong_language")
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("empty reply")
            if data.get("risky") is True or \
                    hazards.unsafe_reply(reply, f"{ctx.notes} {ctx.current}"):
                return done("refused", hazards.reply(lang), "stored", result.tokens_in,
                            result.tokens_out, hazards.REASON)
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
        if masked and _is_crisis(masked):
            reply = self._finish(student_id, version_id, mode, level, masked, "refused",
                                 CRISIS_REPLY, "stored", 0, 0, "safety_message")
            return TutorReply(reply.text, reply.source, reply.outcome, reply.prompt_version,
                              CRISIS_SUGGESTIONS, crisis=True)
        if masked and hazards.asks(masked):
            return self._finish(student_id, version_id, mode, level, masked, "refused",
                                hazards.reply(reply_language(masked, "")), "stored", 0, 0,
                                hazards.REASON)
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
        capped = self.cap_reason(student_id)
        if capped:
            return self._chips(self._finish(student_id, version_id, mode, level, masked, "capped",
                                            stored, "stored", 0, 0, capped), chips)
        if self._ai_unavailable():
            return self._builtin(student_id, version_id, mode, level, stored, suggestions=chips)
        request = ProviderRequest(SYSTEM, _material(ctx, mode, masked, level, step), mode, level,
                                  HINT_MAX_TOKENS if mode == "hint" else REPLY_MAX_TOKENS)
        try:
            result = self._call(request)
            data = json.loads(result.text)
            reply, stated = data["reply"], data.get("stated_answer")
            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("empty reply")
            if masked and data.get("risky") is True:
                return self._finish(student_id, version_id, mode, level, masked, "refused",
                                    hazards.reply(reply_language(masked, "")), "stored",
                                    result.tokens_in, result.tokens_out, hazards.REASON)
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
    def _call(self, request: ProviderRequest) -> ProviderResult:
        """One provider call, no retry. Provider failures feed the circuit breaker."""
        if self.provider is None:
            raise ProviderError("no provider")
        try:
            result = self.provider.complete(request)
        except ProviderError:
            self.breaker.record_failure()
            raise
        self.breaker.record_success()
        self._log_tokens(result.tokens_in, result.tokens_out)
        return result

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
        if TutorGateway._leaks_final_value(low, ctx):
            return True
        key = ctx.correct_answer.strip()
        if len(key) == 1:  # a lone letter: only an upper-case one beside a pointing word counts
            words = "choose|pick|select|option|choice|answer|is|go with"
            return bool(re.search(rf"\b(?i:{words})\s*\(?{re.escape(key)}\)?\b", reply))
        return any(key.lower() == tok for tok in re.findall(r"[\w./-]+", low))

    @staticmethod
    def _leaks_final_value(low: str, ctx: GroundedContext) -> bool:
        """The reply repeats the final value or a whole solution step (S5-22). The value is the
        text of the correct option (for a letter key) or the key itself, found as a whole token;
        a value the question itself already shows is not a leak."""
        key = ctx.correct_answer.strip()
        value = key
        if len(key) == 1:
            for opt in ctx.options:
                m = re.match(rf"\s*\(?{re.escape(key)}[).:]\s*(.+)$", opt, re.IGNORECASE)
                if m:
                    value = m.group(1).strip()
        value = value.lower()
        shown = f"{ctx.stem} {ctx.stimulus or ''}".lower()
        if (len(value) > 1 or value.isdigit()) and value != key.lower():
            pat = rf"(?<![\w.]){re.escape(value)}(?![\w])"
            if re.search(pat, low) and not re.search(pat, shown):
                return True
        return any(len(st.strip()) >= 15 and st.strip().lower() in low for st in ctx.steps)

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
        return TutorReply(text, source, outcome, prompt_version,
                          crisis=reason == "safety_message")


_URL = re.compile(r"https?://\S+|www\.\S+")
_HANDLE = re.compile(r"@\w+")
_LONG_NUMBER = re.compile(r"\d{5,}")
_NAMEISH = re.compile(r"\b[A-Z][a-z]{2,}\b")


def scrub_for_research(text: str) -> str:
    """Best-effort removal of anything that could identify a person from free text: links,
    handles, long numbers, and capitalised words that are not the first word of a sentence."""
    text = _LONG_NUMBER.sub("[number]", _HANDLE.sub("[handle]", _URL.sub("[link]", text)))

    def name(m: re.Match[str]) -> str:
        before = text[:m.start()].rstrip()
        return m.group(0) if not before or before[-1] in ".!?:\n" else "[name]"

    return _NAMEISH.sub(name, text)


def purge_expired(db: Session, at: datetime) -> dict[str, int]:
    """The daily retention job: at 90 days a tutor record is de-identified (or deleted, for a
    safety message); an anonymous record is deleted after ANON_KEEP."""
    deleted = db.execute(delete(TutorInteraction).where(
        TutorInteraction.expires_at <= at,
        (TutorInteraction.student_profile_id == ANON_STUDENT)
        | (TutorInteraction.fallback_reason == "safety_message")))
    rows = list(db.scalars(select(TutorInteraction).where(
        TutorInteraction.expires_at <= at,
        TutorInteraction.student_profile_id != ANON_STUDENT)))
    for r in rows:
        r.student_profile_id = ANON_STUDENT
        r.student_message = scrub_for_research(r.student_message) if r.student_message else None
        r.reply = scrub_for_research(r.reply) if r.reply else None
        r.expires_at = at + ANON_KEEP
    db.flush()
    return {"deleted": int(getattr(deleted, "rowcount", 0) or 0), "deidentified": len(rows)}


def erase_student(db: Session, student_id: UUID) -> int:
    """Delete every tutor record of a student (called when a guardian deletes the student).

    The table has no foreign key, so the cascade from the student profile does not reach it.
    """
    result = db.execute(delete(TutorInteraction).where(
        TutorInteraction.student_profile_id == student_id))
    db.flush()
    return int(getattr(result, "rowcount", 0) or 0)
