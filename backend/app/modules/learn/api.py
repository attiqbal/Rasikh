"""HTTP API of learn: the flashcard deck."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.assessment.service import answers_per_day
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import progress, skills
from app.modules.learn.flashcards import FlashcardService

router = APIRouter(prefix="/api/v1", tags=["learn"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


def get_cards(db: Annotated[Session, Depends(get_db)],
              identity: Annotated[IdentityService, Depends(get_identity)]) -> FlashcardService:
    return FlashcardService(db, identity)


Cards = Annotated[FlashcardService, Depends(get_cards)]


class ReviewIn(BaseModel):
    recalled: bool


@router.post("/students/{student_id}/flashcards/sync")
def sync_cards(student_id: UUID, who: Me, cards: Cards) -> dict[str, Any]:
    try:
        return cards.sync(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/students/{student_id}/flashcards/due")
def due_cards(student_id: UUID, who: Me, cards: Cards,
              limit: Annotated[int, Query(ge=1, le=30)] = 10) -> dict[str, Any]:
    try:
        return cards.due(who.user, student_id, limit)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.post("/flashcards/{card_id}/review")
def review_card(card_id: UUID, body: ReviewIn, who: Me, cards: Cards) -> dict[str, Any]:
    try:
        return cards.review(who.user, card_id, body.recalled)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(422, "Unknown time zone.") from exc


@router.get("/students/{student_id}/progress")
def get_progress(
    student_id: UUID, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
    tz: Annotated[str, Query(max_length=64)] = "UTC",
) -> dict[str, Any]:
    zone = _zone(tz)
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    now = datetime.now(UTC)
    per_day = answers_per_day(db, profile.id, zone, now - timedelta(days=progress.WINDOW_DAYS))
    return progress.summary(per_day, now.astimezone(zone))


@router.get("/students/{student_id}/skills")
def get_skill_map(
    student_id: UUID, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    return skills.skill_map(db, profile.id)
