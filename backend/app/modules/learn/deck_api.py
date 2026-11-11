"""HTTP API of study decks: deck lists, study sessions, ratings and deck quizzes, per exam."""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.core import idempotency
from app.modules.assessment.service import has_active_mock
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn.deck_service import ConsentRequired, DeckService, NotEnrolled

router = APIRouter(prefix="/api/v1", tags=["decks"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
ExamQ = Annotated[str | None, Query(max_length=16)]
Rating = Literal["again", "hard", "good", "easy"]


def get_decks(db: Db, identity: Annotated[IdentityService, Depends(get_identity)],
              settings: Annotated[Settings, Depends(get_settings)]) -> DeckService:
    return DeckService(db, identity, settings.show_draft_decks)


Decks = Annotated[DeckService, Depends(get_decks)]


class ReviewIn(BaseModel):
    rating: Rating
    exam: str | None = None


class QuizIn(BaseModel):
    size: Literal[5, 10, 20] = 10
    exam: str | None = None


class AnswerIn(BaseModel):
    position: int
    choice: Literal["A", "B", "C", "D"]


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, ConsentRequired):
        return HTTPException(403, "A guardian must confirm consent before study progress is kept.")
    if isinstance(exc, NotEnrolled):
        return HTTPException(404, "This student does not study that exam.")
    if isinstance(exc, idempotency.IdempotencyConflict):
        return HTTPException(409, "This Idempotency-Key was used for a different request.")
    return HTTPException(404, "Not found")


def _no_mock(svc: DeckService, who: Me, student_id: UUID) -> None:
    """No study help of any kind while a mock exam is open."""
    profile = svc.identity.owned_profile(who.user, student_id)
    if has_active_mock(svc.db, profile.id):
        raise HTTPException(409, {"error": "exam_running"})


@router.get("/students/{student_id}/decks")
def list_decks(student_id: UUID, who: Me, svc: Decks, exam: ExamQ = None) -> dict[str, Any]:
    try:
        return svc.overview(who.user, student_id, exam)
    except (NotFound, NotEnrolled) as exc:
        raise _errors(exc) from exc


@router.get("/students/{student_id}/decks/{deck_id}")
def get_deck(student_id: UUID, deck_id: str, who: Me, svc: Decks,
             exam: ExamQ = None) -> dict[str, Any]:
    try:
        return svc.deck(who.user, student_id, exam, deck_id)
    except (NotFound, NotEnrolled) as exc:
        raise _errors(exc) from exc


@router.get("/students/{student_id}/study")
def study(student_id: UUID, who: Me, svc: Decks, exam: ExamQ = None,
          deck: Annotated[str | None, Query(max_length=64)] = None,
          limit: Annotated[int, Query(ge=1, le=60)] = 20,
          level: Annotated[Literal["easy", "medium", "hard"] | None, Query()] = None,
          mode: Annotated[Literal["due", "all"], Query()] = "due") -> dict[str, Any]:
    try:
        _no_mock(svc, who, student_id)
        return svc.study(who.user, student_id, exam, deck, limit, level, mode)
    except (NotFound, NotEnrolled) as exc:
        raise _errors(exc) from exc


@router.post("/students/{student_id}/decks/{deck_id}/cards/{card_id}/review")
def review(student_id: UUID, deck_id: str, card_id: str, body: ReviewIn, who: Me, svc: Decks,
           db: Db, idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
           ) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        return 200, svc.review(who.user, student_id, body.exam, deck_id, card_id, body.rating)

    try:
        _no_mock(svc, who, student_id)
        _, out = idempotency.run_once(
            db, who.user.id, idempotency_key, "POST",
            f"/students/{student_id}/decks/{deck_id}/cards/{card_id}/review",
            body.model_dump(), action)
        return out
    except (NotFound, NotEnrolled, ConsentRequired, idempotency.IdempotencyConflict) as exc:
        raise _errors(exc) from exc


@router.post("/students/{student_id}/decks/{deck_id}/quizzes", status_code=201)
def start_quiz(student_id: UUID, deck_id: str, body: QuizIn, who: Me, svc: Decks, db: Db,
               idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
               ) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        return 201, svc.start_quiz(who.user, student_id, body.exam, deck_id, body.size)

    try:
        _no_mock(svc, who, student_id)
        _, out = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                      f"/students/{student_id}/decks/{deck_id}/quizzes",
                                      body.model_dump(), action)
        return out
    except (NotFound, NotEnrolled, ConsentRequired, idempotency.IdempotencyConflict) as exc:
        raise _errors(exc) from exc


@router.get("/deck-quizzes/{quiz_id}")
def get_quiz(quiz_id: UUID, who: Me, svc: Decks) -> dict[str, Any]:
    try:
        return svc.get_quiz(who.user, quiz_id)
    except NotFound as exc:
        raise _errors(exc) from exc


@router.post("/deck-quizzes/{quiz_id}/answers")
def answer(quiz_id: UUID, body: AnswerIn, who: Me, svc: Decks) -> dict[str, Any]:
    """Final once given: sending the same position again returns the first result."""
    try:
        return svc.answer(who.user, quiz_id, body.position, body.choice)
    except NotFound as exc:
        raise _errors(exc) from exc

