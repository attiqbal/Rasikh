"""Tutor endpoint (application layer). This is where the rules that need several modules meet:
consent and ownership (identity), the paid add-on (entitlements), no help during a mock
(assessment), and the question material (question bank). The gateway itself knows none of them.
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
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
from app.core.ratelimit import RateLimiter
from app.modules.ai_gateway.tutor import GroundedContext, LessonContext, TutorGateway, fixed_hint
from app.modules.assessment import practice as pr
from app.modules.assessment.api import get_practice
from app.modules.assessment.service import has_active_mock
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import lessons
from app.modules.question_bank import service as qb
from app.modules.scoring import marking

router = APIRouter(prefix="/api/v1", tags=["tutor"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


class TutorAsk(BaseModel):
    mode: str = Field(pattern="^(hint|explain)$")
    level: int = Field(default=1, ge=1, le=3)
    message: str = Field(default="", max_length=600)


def _context(qv: Any, answer: str | None) -> GroundedContext:
    content = qv.content
    key = qb.answer_key(qv)
    accepted = qb.accepted_answers(qv)

    def matches(stated: str) -> bool:
        if qv.answer_type == "multiple_choice":
            return marking.mark_multiple_choice(marking.normalise_answer(qv.answer_type, stated)
                                                or "", key)
        return marking.mark_student_produced(
            marking.normalise_answer(qv.answer_type, stated) or "", accepted)

    return GroundedContext(
        stem=str(content.get("stem", "")), stimulus=content.get("stimulus"),
        options=[str(o) for o in content.get("options") or []], correct_answer=key,
        explanation=str(content.get("explanation") or ""), student_answer=answer,
        matches_key=matches, hints=qb.stored_list(qv, "hints", 3),
        rationales={str(k).strip().upper(): str(v) for k, v in
                    (content.get("distractor_rationales") or {}).items()
                    if isinstance(v, str) and v.strip()},
        steps=qb.stored_list(qv, "solution_steps", 12))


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
        gateway = TutorGateway(db, provider, settings.ai_provider, settings.ai_tutor_daily_cap)
        reply = gateway.ask(student_id, qv.id, _context(qv, answer), body.mode, body.level,
                            body.message)
        practice.record_help(who.user, set_id, position,
                             hint_level=body.level if body.mode == "hint" else 0, tutor=True)
        return 200, {"reply": reply.text, "source": reply.source, "outcome": reply.outcome,
                     "prompt_version": reply.prompt_version}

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
        gateway = TutorGateway(db, provider, settings.ai_provider, settings.ai_tutor_daily_cap)
        reply = gateway.ask_lesson(profile.id, ctx, body.message)
        return 200, {"reply": reply.text, "source": reply.source, "outcome": reply.outcome,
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
    level: Annotated[int, Query(ge=1, le=3)] = 1,
) -> dict[str, Any]:
    """Stored, human-written hints: no AI, no extra consent, never the answer."""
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
    ctx = _context(qv, None)
    practice.record_help(who.user, set_id, position, hint_level=level)
    return {"level": level, "text": fixed_hint(ctx, level), "levels": 3,
            "source": "stored" if len(ctx.hints) >= level else "generic"}
