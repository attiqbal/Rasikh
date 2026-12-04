"""Tutor endpoint (application layer). This is where the rules that need several modules meet:
consent and ownership (identity), the paid add-on (entitlements), no help during a mock
(assessment), and the question material (question bank). The gateway itself knows none of them.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    check_origin,
    current_principal,
    get_db,
    get_identity,
    get_limiter,
    limit,
)
from app.api.tutor_access import ai_provider_for, block_reason
from app.config import Settings, get_settings
from app.core import idempotency
from app.core.email import EmailDeliveryError
from app.core.mail import MailContext
from app.core.mail import catalog as mail
from app.core.ratelimit import RateLimiter
from app.modules.admin_audit import service as audit
from app.modules.ai_gateway.models import TutorInteraction
from app.modules.ai_gateway.provider import DEFAULT_ANTHROPIC_MODEL, SHARED_BREAKER
from app.modules.ai_gateway.tutor import (
    GroundedContext,
    LessonContext,
    SkillHelp,
    Suggestion,
    TrapNote,
    TutorGateway,
    fixed_hint,
    hint_source,
)
from app.modules.assessment import practice as pr
from app.modules.assessment.api import get_practice
from app.modules.assessment.service import has_active_mock
from app.modules.curriculum import playbooks
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import lessons, skills, trap_profile, traps
from app.modules.question_bank import service as qb
from app.modules.scoring import marking

log = logging.getLogger("examutor.tutor")
router = APIRouter(prefix="/api/v1", tags=["tutor"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


class TutorAsk(BaseModel):
    mode: str = Field(pattern="^(hint|explain)$")
    level: int = Field(default=1, ge=1, le=3)
    message: str = Field(default="", max_length=600)
    step: int = Field(default=0, ge=0, le=12)  # the walkthrough step a "Next step" tap asks for


def _gateway(db: Session, provider: Any, settings: Settings) -> TutorGateway:
    return TutorGateway(db, provider, settings.ai_model or DEFAULT_ANTHROPIC_MODEL,
                        settings.ai_tutor_daily_cap, None, settings.ai_tutor_monthly_cap,
                        settings.ai_daily_token_budget, SHARED_BREAKER)


def _skill_help(settings: Settings, skill_id: str) -> SkillHelp | None:
    pb = playbooks.for_skill(settings, skill_id)
    if pb is None:
        return None
    name = next((s.name for s in skills.catalogue() if s.skill_id == skill_id), skill_id)
    return SkillHelp(name, pb.big_idea, pb.hints, pb.method, pb.fast_tip, pb.self_check)


def _trap_notes(db: Session, settings: Settings, qv: Any, student_id: UUID) -> dict[str, TrapNote]:
    """Wrong letter -> its trap page, with how often that trap has caught this student. Only
    called once the student has answered, so nothing about the options leaks early."""
    codes = qb.trap_codes(qv)
    if not codes:
        return {}
    raw = trap_profile.counts(db, student_id)
    library = traps.visible(settings)
    top = set(trap_profile.profile(raw, {}, library)["top"])
    out: dict[str, TrapNote] = {}
    for letter, code in codes.items():
        page = next((t for t in library if t.code == code and t.kind == "trap"), None)
        if page is not None:
            caught = raw.get(code, {}).get("caught", 0)
            out[letter] = TrapNote(page.name, page.one_liner, page.quick_check, page.checklist,
                                   caught, code in top)
    return out


def _links(db: Session, settings: Settings, qv: Any, student_id: UUID, answer: str | None,
           skill_id: str) -> list[dict[str, Any]]:
    """Where to go next: the trap page for the choice picked, the skill's lesson (with its
    videos), and a short practice set on the same skill."""
    out: list[dict[str, Any]] = []
    if answer is not None:
        code = qb.trap_codes(qv).get(answer.strip().upper())
        page = traps.find(settings, code) if code else None
        if page is not None and page.kind == "trap":
            out.append({"kind": "trap", "label": f"Trap: {page.name}",
                        "href": f"/app/traps/{page.code}"})
    lesson = next((x for x in lessons.visible(settings) if x.skill_id == skill_id), None)
    if lesson is not None:
        out.append({"kind": "lesson", "label": "Open the lesson",
                    "href": f"/app/s/{student_id}/lessons/{lesson.lesson_id}"})
    if answer is not None and skill_id != "unknown":
        out.append({"kind": "practice", "label": "Try 3 like this", "skill_id": skill_id,
                    "student_id": str(student_id)})
    return out


ALERT_ADDED = (" We have also let your parent or guardian know, so someone can check in with you.")


def alert_guardian(db: Session, identity: IdentityService, student_id: UUID) -> bool:
    """When the safety message is shown to a child, email their guardian (once a day at most).
    No message text is sent. An adult studying on their own account has no guardian to tell."""
    profile = db.get(StudentProfile, student_id)
    if profile is None or profile.guardian_user_id is None:
        return False
    if profile.login_user_id == profile.guardian_user_id:  # an adult on their own account
        return False
    guardian = db.get(User, profile.guardian_user_id)
    if guardian is None:
        return False
    recent = db.scalar(select(func.count()).select_from(TutorInteraction).where(
        TutorInteraction.student_profile_id == student_id,
        TutorInteraction.fallback_reason == "safety_message",
        TutorInteraction.created_at >= datetime.now(UTC) - timedelta(days=1))) or 0
    if recent > 1:  # one email a day, however many messages
        return True
    try:
        ctx = MailContext.from_settings(identity.settings)
        identity.mailer.send(mail.build(ctx, "safety_alert", guardian.email,
                                        student=profile.nickname))
    except (EmailDeliveryError, KeyError):
        log.error("safety alert email not sent")
        return False
    audit.record(db, None, "tutor.guardian_alerted", "student_profile", str(student_id))
    return True


def _chips(suggestions: tuple[Suggestion, ...]) -> list[dict[str, Any]]:
    return [{"label": s.label, "message": s.message, "step": s.step} for s in suggestions]


def _context(qv: Any, answer: str | None, *, skill: SkillHelp | None = None,
             trap_notes: dict[str, TrapNote] | None = None,
             confidence: str | None = None) -> GroundedContext:
    content = qv.content
    key = qb.answer_key(qv)
    accepted = qb.accepted_answers(qv)

    def matches(stated: str) -> bool:
        return marking.mark_typed(
            qv.answer_type, marking.normalise_answer(qv.answer_type, stated) or "", key, accepted)

    return GroundedContext(
        stem=str(content.get("stem", "")), stimulus=content.get("stimulus"),
        options=[str(o) for o in content.get("options") or []], correct_answer=key,
        explanation=str(content.get("explanation") or ""), student_answer=answer,
        matches_key=matches, hints=qb.stored_list(qv, "hints", 3),
        rationales={str(k).strip().upper(): str(v) for k, v in
                    (content.get("distractor_rationales") or {}).items()
                    if isinstance(v, str) and v.strip()},
        steps=qb.stored_list(qv, "solution_steps", 12), skill=skill,
        traps=trap_notes or {}, confidence=confidence)


@router.post("/practice-sets/{set_id}/items/{position}/tutor")
def ask_tutor(
    set_id: UUID, position: int, body: TutorAsk, request: Request, who: Me,
    practice: Annotated[pr.PracticeService, Depends(get_practice)],
    db: Annotated[Session, Depends(get_db)],
    identity: Annotated[IdentityService, Depends(get_identity)],
    settings: Annotated[Settings, Depends(get_settings)],
    limiter: Annotated[RateLimiter, Depends(get_limiter)],
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    try:
        pset, qv, answer = practice.item_for_help(who.user, set_id, position)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    student_id = pset.student_profile_id
    blocked = block_reason(db, identity, settings, student_id)
    if blocked:
        raise HTTPException(*blocked)
    if body.mode == "hint" and answer is not None:
        raise HTTPException(409, "Hints are for questions you have not answered yet.")
    if body.mode == "explain" and answer is None:
        raise HTTPException(409, "Answer the question first, then ask for an explanation.")
    limit(request, limiter, "tutor", str(who.user.id), 20, 60)

    def action() -> tuple[int, dict[str, Any]]:
        provider = ai_provider_for(identity, settings, student_id)
        gateway = _gateway(db, provider, settings)
        skill_id, _domain = qb.skill_and_domain(db, qv)
        after = answer is not None
        ctx = _context(
            qv, answer, skill=_skill_help(settings, skill_id),
            trap_notes=_trap_notes(db, settings, qv, student_id) if after else None,
            confidence=practice.confidence_of(who.user, set_id, position) if after else None)
        reply = gateway.ask(student_id, qv.id, ctx, body.mode, body.level, body.message,
                            body.step)
        practice.record_help(who.user, set_id, position,
                             hint_level=body.level if body.mode == "hint" else 0, tutor=True)
        text = reply.text + (ALERT_ADDED if reply.crisis and alert_guardian(
            db, identity, student_id) else "")
        return 200, {"reply": text, "source": reply.source, "outcome": reply.outcome,
                     "prompt_version": reply.prompt_version,
                     "suggestions": _chips(reply.suggestions),
                     "links": _links(db, settings, qv, student_id, answer, skill_id)
                     if reply.outcome != "refused" else []}

    try:
        _code, payload = idempotency.run_once(
            db, who.user.id, idempotency_key, "POST", f"/practice-sets/{set_id}/{position}/tutor",
            body.model_dump(), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    return payload



class LessonAsk(BaseModel):
    block: int = Field(ge=0, le=100)  # the section the student is on
    message: str = Field(min_length=1, max_length=600)


@router.post("/students/{student_id}/lessons/{lesson_id}/ask")
def ask_about_lesson(
    student_id: UUID, lesson_id: str, body: LessonAsk, request: Request, who: Me,
    db: Annotated[Session, Depends(get_db)],
    identity: Annotated[IdentityService, Depends(get_identity)],
    settings: Annotated[Settings, Depends(get_settings)],
    limiter: Annotated[RateLimiter, Depends(get_limiter)],
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    """Ask a question from inside a lesson. Answered from the lesson notes the student has
    reached; same consent, mock lock, AI rules and daily cap as the practice tutor."""
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    lesson = next((x for x in lessons.visible(settings) if x.lesson_id == lesson_id), None)
    if lesson is None or body.block >= len(lesson.blocks):
        raise HTTPException(404, "Not found")
    blocked = block_reason(db, identity, settings, profile.id)
    if blocked:
        raise HTTPException(*blocked)
    limit(request, limiter, "tutor", str(who.user.id), 20, 60)
    before, current = lessons.notes_upto(lesson, body.block)
    ctx = LessonContext(
        ref=lesson.lesson_id, title=lesson.title, notes=before, current=current)

    def action() -> tuple[int, dict[str, Any]]:
        provider = ai_provider_for(identity, settings, profile.id)
        gateway = _gateway(db, provider, settings)
        reply = gateway.ask_lesson(profile.id, ctx, body.message)
        text = reply.text + (ALERT_ADDED if reply.crisis and alert_guardian(
            db, identity, profile.id) else "")
        return 200, {"reply": text, "source": reply.source, "outcome": reply.outcome,
                     "prompt_version": reply.prompt_version}

    try:
        _code, payload = idempotency.run_once(
            db, who.user.id, idempotency_key, "POST",
            f"/students/{student_id}/lessons/{lesson_id}/ask", body.model_dump(), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    return payload


@router.get("/practice-sets/{set_id}/items/{position}/hint")
def get_hint(
    set_id: UUID, position: int, who: Me,
    practice: Annotated[pr.PracticeService, Depends(get_practice)],
    db: Annotated[Session, Depends(get_db)],
    identity: Annotated[IdentityService, Depends(get_identity)],
    settings: Annotated[Settings, Depends(get_settings)],
    request: Request,
    limiter: Annotated[RateLimiter, Depends(get_limiter)],
    level: Annotated[int, Query(ge=1, le=3)] = 1,
) -> dict[str, Any]:
    """Stored, written hints: the item's own ladder, else the skill playbook's. No AI, no extra
    consent, never the answer. After the last hint, the skill's lesson is offered.

    A GET on purpose (S5-36): the only state it writes is the highest hint level seen, which is
    a max() and so the same however often it is repeated (invariant 6), and it is rate limited.
    """
    limit(request, limiter, "hint", str(who.user.id), 60, 60)
    try:
        pset, qv, answer = practice.item_for_help(who.user, set_id, position)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    student_id = pset.student_profile_id
    if not identity.has_consent(student_id, "guardian_consent"):
        raise HTTPException(403, "A guardian must confirm consent first.")
    if has_active_mock(db, student_id):
        raise HTTPException(409, "Hints are off during a mock exam.")
    if answer is not None:
        raise HTTPException(409, "Hints are for questions you have not answered yet.")
    skill_id, _domain = qb.skill_and_domain(db, qv)
    ctx = _context(qv, None, skill=_skill_help(settings, skill_id))
    practice.record_help(who.user, set_id, position, hint_level=level)
    return {"level": level, "text": fixed_hint(ctx, level), "levels": 3,
            "source": hint_source(ctx, level),
            "links": _links(db, settings, qv, student_id, None, skill_id) if level == 3 else []}
