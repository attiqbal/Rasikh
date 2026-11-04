"""HTTP API for "Ask examiner". Ownership is checked in the service on every request."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.core import idempotency
from app.modules.assessment import exam as ex
from app.modules.assessment.exam_api import Exam
from app.modules.assessment.exam_help import ExamHelpService
from app.modules.identity.service import NotFound

router = APIRouter(prefix="/api/v1", tags=["exam"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


class HelpIn(BaseModel):
    topic: str = Field(pattern="^(timing|calculator|tools|break|connection|device|unwell|other)$")
    message: str = Field(min_length=1, max_length=500)


@router.post("/exams/{attempt_id}/help", status_code=status.HTTP_201_CREATED)
def ask_examiner(
    attempt_id: UUID, body: HelpIn, response: Response, who: Me, exam: Exam,
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    if not body.message.strip():
        raise HTTPException(422, "Write a short message for the examiner.")

    def action() -> tuple[int, dict[str, Any]]:
        return 201, ExamHelpService(exam).ask(who.user, attempt_id, body.topic, body.message)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             f"/exams/{attempt_id}/help", body.model_dump(),
                                             action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc
    response.status_code = code
    return payload


@router.get("/exams/{attempt_id}/help")
def list_help(attempt_id: UUID, who: Me, exam: Exam) -> list[dict[str, Any]]:
    try:
        return ExamHelpService(exam).list(who.user, attempt_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
