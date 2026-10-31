"""HTTP API of learn: the flashcard deck."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.identity.service import IdentityService, NotFound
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
