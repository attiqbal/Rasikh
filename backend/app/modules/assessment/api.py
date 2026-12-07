"""HTTP API of assessment: practice sets (the mock exam engine arrives in a later PR)."""

import random
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.core import idempotency
from app.modules.assessment import pace
from app.modules.assessment import practice as pr
from app.modules.curriculum import exams, learning_path, videos
from app.modules.identity.service import IdentityService, NotFound
from app.modules.question_bank.service import Selection

router = APIRouter(prefix="/api/v1", tags=["practice"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
DAILY_COUNT = 10


def get_practice(
    db: Annotated[Session, Depends(get_db)],
    identity: Annotated[IdentityService, Depends(get_identity)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> pr.PracticeService:
    return pr.PracticeService(db, identity, settings, random.Random())  # noqa: S311


Practice = Annotated[pr.PracticeService, Depends(get_practice)]


class NewSet(BaseModel):
    section: str | None = Field(default=None, pattern="^[A-Za-z_]{2,24}$")
    domain: str | None = Field(default=None, max_length=48)
    skill_id: str | None = Field(default=None, max_length=40)
    count: int = Field(default=10, ge=1, le=pr.MAX_SET_SIZE)
    # The practice set that goes with a lecture video. When given, the server decides the skill,
    # number of questions and difficulty band from the committed exercise file; the other fields
    # are ignored.
    exercise_id: str | None = Field(default=None, max_length=64)
    # A unit check from the learning path: the server picks the skills and the number of
    # questions per skill (learning_path.unit_check_plan).
    unit_id: str | None = Field(default=None, max_length=16)
    # The course the questions come from (content/exams.json id); the SAT unless stated.
    exam: str = Field(default="sat", max_length=16)
    # Set builder: easier, medium or harder questions (practice.LEVELS decides the bands).
    level: Literal["easy", "medium", "hard"] | None = None
    # A timed set shows a per-question clock at test pace. A study aid: marking is unchanged.
    timed: bool = False


class AnswerIn(BaseModel):
    answer: str = Field(max_length=32)
    time_ms: int | None = Field(default=None, ge=0, le=pr.MAX_TIME_MS)
    confidence: str | None = Field(default=None, pattern="^(sure|think|guess)$")


@router.post("/students/{student_id}/practice-sets", status_code=status.HTTP_201_CREATED)
def create_set(
    student_id: UUID, body: NewSet, response: Response, who: Me, practice: Practice,
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        try:
            exams.get(body.exam)
        except exams.UnknownExam as exc:
            raise NotFound from exc
        if body.exercise_id:
            ex = videos.exercise(body.exercise_id)
            if ex is None:
                raise NotFound
            pset = practice.create_set(
                who.user, student_id,
                Selection(skill_id=ex.skill_id, difficulty_min=ex.difficulty_min,
                          difficulty_max=ex.difficulty_max),
                ex.questions, exercise_id=ex.exercise_id)
        elif body.unit_id:
            u = learning_path.unit(body.unit_id)
            plan = learning_path.unit_check_plan(u) if u else []
            if u is None or not plan:
                raise NotFound
            pset = practice.create_set(
                who.user, student_id, Selection(exam=u.exam), sum(n for _, n in plan),
                mix=[(Selection(skill_id=s, exam=u.exam), n) for s, n in plan],
                unit={"unit_id": u.unit_id, "unit_check": learning_path.UNIT_CHECK_VERSION,
                      "path_version": learning_path.version(u.exam)})
        else:
            pick = Selection(body.section, body.domain, body.skill_id, exam=body.exam)
            pset = practice.create_set(who.user, student_id, pick, body.count, timed=body.timed,
                                       level=body.level)
        return 201, practice.view(pset)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             f"/students/{student_id}/practice-sets",
                                             body.model_dump(), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except pr.ConsentRequired as exc:
        raise HTTPException(403, "A guardian must confirm consent before practice.") from exc
    except pr.NoQuestions as exc:
        raise HTTPException(404, "No questions are available for that choice yet.") from exc
    except pr.BadAnswer as exc:
        raise HTTPException(422, str(exc)) from exc
    response.status_code = code
    return payload


@router.post("/students/{student_id}/daily-set")
def daily_set(student_id: UUID, who: Me, practice: Practice,
              tz: Annotated[str, Query(max_length=64)] = "UTC",
              exam: Annotated[str, Query(max_length=16)] = "sat") -> dict[str, Any]:
    """Today's Daily 10 of one course for the student's local day. Asking again returns the same
    set."""
    try:
        today = datetime.now(UTC).astimezone(ZoneInfo(tz)).date()
        exam = exams.get(exam).id
        return practice.view(practice.daily_set(who.user, student_id, today, DAILY_COUNT, exam))
    except exams.UnknownExam as exc:
        raise HTTPException(404, "Not found") from exc
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(422, "Unknown time zone.") from exc
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except pr.ConsentRequired as exc:
        raise HTTPException(403, "A guardian must confirm consent before practice.") from exc
    except pr.NoQuestions as exc:
        raise HTTPException(404, "No questions are available yet.") from exc


@router.get("/practice-sets/{set_id}")
def get_set(set_id: UUID, who: Me, practice: Practice) -> dict[str, Any]:
    try:
        return practice.view(practice.owned_set(who.user, set_id))
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.put("/practice-sets/{set_id}/items/{position}")
def answer(set_id: UUID, position: int, body: AnswerIn, who: Me,
           practice: Practice) -> dict[str, Any]:
    try:
        return practice.answer(who.user, set_id, position, body.answer, body.time_ms,
                               body.confidence)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except pr.AlreadyAnswered as exc:
        raise HTTPException(409, "This question already has a final answer.") from exc
    except pr.BadAnswer as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/practice-sets/{set_id}/finish")
def finish(set_id: UUID, who: Me, practice: Practice) -> dict[str, Any]:
    try:
        return practice.finish(who.user, set_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/students/{student_id}/pace")
def student_pace(
    student_id: UUID, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
    exam: Annotated[str, Query(max_length=16)] = "sat",
) -> dict[str, Any]:
    """Seconds per question by skill (last 10 practice answers) and the pace of one course's
    test."""
    try:
        profile = identity.owned_profile(who.user, student_id)
        exam = exams.get(exam).id
    except (NotFound, exams.UnknownExam) as exc:
        raise HTTPException(404, "Not found") from exc
    return pace.student_pace(db, profile.id, exam)
