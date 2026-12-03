"""HTTP API of the mock exam engine. Every request is checked for ownership in the service."""

import random
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.core import idempotency
from app.modules.assessment import exam as ex
from app.modules.assessment import practice as pr
from app.modules.curriculum import exams
from app.modules.identity.service import IdentityService, NotFound

router = APIRouter(prefix="/api/v1", tags=["exam"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


def get_exam(
    db: Annotated[Session, Depends(get_db)],
    identity: Annotated[IdentityService, Depends(get_identity)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ex.ExamService:
    return ex.ExamService(db, identity, settings, random.Random())  # noqa: S311


Exam = Annotated[ex.ExamService, Depends(get_exam)]


class NewExam(BaseModel):
    mode: str = Field(pattern="^(mock|practice)$")
    exam: str = Field(default="sat", max_length=16)
    # GMAT: the test taker picks the order of the three sections (optional; a default applies).
    section_order: list[str] | None = Field(default=None, max_length=3)


class ModuleRef(BaseModel):
    section: str = Field(
        pattern="^(reading_writing|math|verbal_reasoning|quantitative_reasoning|data_insights|session_1|session_2)$")
    module_no: int = Field(ge=1, le=2)


class NextIn(ModuleRef):
    after: int = Field(ge=0, le=1000)


class SaveIn(ModuleRef):
    answer: str | None = Field(default=None, max_length=32)
    revision: int = Field(ge=0, le=1_000_000)
    flagged: bool = False
    eliminated: list[str] = Field(default_factory=list, max_length=4)
    dwell_ms: int = Field(default=0, ge=0, le=3_600_000)


def _not_found(exc: Exception) -> HTTPException:
    return HTTPException(404, "Not found")


@router.post("/students/{student_id}/exams", status_code=status.HTTP_201_CREATED)
def start_exam(
    student_id: UUID, body: NewExam, response: Response, who: Me, exam: Exam,
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        attempt = exam.start(who.user, student_id, body.mode, exam=body.exam,
                             section_order=body.section_order)
        return 201, exam.state(attempt)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             f"/students/{student_id}/exams", body.model_dump(),
                                             action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except NotFound as exc:
        raise _not_found(exc) from exc
    except pr.ConsentRequired as exc:
        raise HTTPException(403, "A guardian must confirm consent before an exam.") from exc
    except ex.AttemptRunning as exc:
        raise HTTPException(409, {"error": "exam_running", "id": str(exc.attempt_id)}) from exc
    except exams.UnknownExam as exc:
        raise HTTPException(404, "Not found") from exc
    except ex.NoForm as exc:
        raise HTTPException(404, "No exam is available yet: the question bank is still "
                                 "being reviewed.") from exc
    except pr.BadAnswer as exc:
        raise HTTPException(422, str(exc)) from exc
    response.status_code = code
    return payload


@router.get("/students/{student_id}/exams/current")
def current_exam(student_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return {"exam": exam.current(who.user, student_id)}
    except NotFound as exc:
        raise _not_found(exc) from exc


@router.get("/students/{student_id}/exams/history")
def exam_history(student_id: UUID, who: Me, exam: Exam,
                 exam_code: Annotated[str | None, Query(alias="exam", pattern=r"^[a-z0-9-]{1,16}$")]
                 = None) -> dict[str, Any]:
    """Finished mocks, oldest first, for the trend on the Mock tab. Read-only."""
    try:
        return exam.history(who.user, student_id, exam_code)
    except NotFound as exc:
        raise _not_found(exc) from exc


@router.get("/exams/{attempt_id}")
def get_exam_state(attempt_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return exam.view(who.user, attempt_id)
    except NotFound as exc:
        raise _not_found(exc) from exc


@router.put("/exams/{attempt_id}/items/{position}")
def save_answer(attempt_id: UUID, position: int, body: SaveIn, who: Me,
                exam: Exam) -> dict[str, Any]:
    try:
        return exam.save(who.user, attempt_id, body.section, body.module_no, position,
                         body.answer, body.revision, body.flagged, body.eliminated, body.dwell_ms)
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc
    except pr.BadAnswer as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/exams/{attempt_id}/next")
def next_question(attempt_id: UUID, body: NextIn, who: Me, exam: Exam) -> dict[str, Any]:
    """GMAT: move on from the answered question. Idempotent through `after`."""
    try:
        return exam.next_question(who.user, attempt_id, body.section, body.module_no, body.after)
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc


@router.post("/exams/{attempt_id}/modules/finish")
def finish_module(attempt_id: UUID, body: ModuleRef, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return exam.finish_module(who.user, attempt_id, body.section, body.module_no)
    except NotFound as exc:
        raise _not_found(exc) from exc


@router.post("/exams/{attempt_id}/math/begin")
@router.post("/exams/{attempt_id}/sections/begin")
def begin_math(attempt_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return exam.begin_math(who.user, attempt_id)
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc


@router.post("/exams/{attempt_id}/restart", status_code=status.HTTP_201_CREATED)
def restart_exam(attempt_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return exam.state(exam.restart(who.user, attempt_id))
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc
    except ex.NoForm as exc:
        raise HTTPException(404, "No other exam form is available.") from exc


@router.post("/exams/{attempt_id}/abandon")
def abandon_exam(attempt_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    """End the exam for good. Idempotent: a repeat returns the same ended attempt."""
    try:
        return exam.abandon(who.user, attempt_id)
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc


@router.get("/exams/{attempt_id}/report")
def get_report(attempt_id: UUID, who: Me, exam: Exam) -> dict[str, Any]:
    try:
        return exam.report(who.user, attempt_id)
    except NotFound as exc:
        raise _not_found(exc) from exc
    except ex.Conflict as exc:
        raise HTTPException(409, {"error": str(exc)}) from exc
