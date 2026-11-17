"""HTTP API of learn: flashcards, progress, the skill map and lessons (with their videos)."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.api.tutor_access import ai_provider_for, block_reason
from app.config import Settings, get_settings
from app.core import idempotency
from app.modules.assessment.service import answers_per_day
from app.modules.curriculum import exams, videos
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import lessons, progress, skills, writing
from app.modules.learn.flashcards import FlashcardService
from app.modules.learn.models import LessonProgress, VideoProgress
from app.modules.question_bank.service import count_by_skill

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
def review_card(
    card_id: UUID, body: ReviewIn, who: Me, cards: Cards,
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(min_length=8, max_length=128)] = None,
) -> dict[str, Any]:
    """Rate one card. The installed app queues reviews made offline and sends them later, each
    with its own Idempotency-Key, so a resend after a lost answer cannot move the card twice
    (invariant 6). Calls without a key (older pages) still work and simply run."""

    def action() -> tuple[int, dict[str, Any]]:
        return 200, cards.review(who.user, card_id, body.recalled)

    try:
        if idempotency_key is None:
            return action()[1]
        _, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                          f"/flashcards/{card_id}/review",
                                          body.model_dump(mode="json"), action)
        return payload
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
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
    settings: Annotated[Settings, Depends(get_settings)],
    exam: str = "sat",
) -> dict[str, Any]:
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    exam = _known_exam(exam)
    out = skills.skill_map(db, profile.id, exam)
    lesson_of = {x.skill_id: x.lesson_id for x in lessons.visible(settings, exam)}
    counts = count_by_skill(db, settings, exam)
    for row in out["skills"]:
        row["lesson_id"] = lesson_of.get(row["skill_id"])
        row["questions"] = counts.get(row["skill_id"], 0)
        row["videos"] = len(videos.for_skill(row["skill_id"]))
    return out


def _known_exam(exam: str) -> str:
    try:
        return exams.get(exam).id
    except exams.UnknownExam as exc:
        raise HTTPException(404, "Not found") from exc


class LessonStep(BaseModel):
    furthest_block: int = Field(ge=0, le=100)
    completed: bool = False


def _lesson_or_404(lesson_id: str, settings: Settings) -> lessons.Lesson:
    found = next((x for x in lessons.visible(settings) if x.lesson_id == lesson_id), None)
    if found is None:
        raise HTTPException(404, "Not found")
    return found


def _watched(db: Session, profile_id: UUID) -> dict[str, VideoProgress]:
    return {p.video_label: p for p in db.scalars(select(VideoProgress).where(
        VideoProgress.student_profile_id == profile_id))}


def _video(v: videos.Video, settings: Settings,
           watched: dict[str, VideoProgress]) -> dict[str, Any]:
    """A video as the catalogue shows it, plus this student's watch progress."""
    row = watched.get(v.label)
    return {**videos.public(v, settings),
            "watched": bool(row and row.completed_at),
            "seconds_watched": row.seconds_watched if row else 0}


@router.get("/students/{student_id}/writing")
def writing_task(student_id: UUID, who: Me,
                 identity: Annotated[IdentityService, Depends(get_identity)],
                 settings: Annotated[Settings, Depends(get_settings)],
                 exam: Annotated[str, Query(max_length=16)] = "gre") -> dict[str, Any]:
    """The essay prompts and self-check list of a course's writing task. The essay itself is
    written and kept on the student's device; nothing about it is stored here."""
    try:
        identity.owned_profile(who.user, student_id)
        exams.get(exam)
    except (NotFound, exams.UnknownExam) as exc:
        raise HTTPException(404, "Not found") from exc
    task = writing.task(settings, exam)
    if task is None or not task["prompts"]:
        raise HTTPException(404, "This course has no writing task.")
    return task


@router.get("/students/{student_id}/lessons")
def list_lessons(
    student_id: UUID, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    exam: str = "sat",
) -> dict[str, Any]:
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    exam = _known_exam(exam)
    done = {p.lesson_id: p for p in db.scalars(select(LessonProgress).where(
        LessonProgress.student_profile_id == profile.id))}
    counts = count_by_skill(db, settings, exam)
    watched = _watched(db, profile.id)
    names = {s.skill_id: s for s in skills.catalogue(exam)}
    out = []
    for lesson in lessons.visible(settings, exam):
        row = done.get(lesson.lesson_id)
        info = names.get(lesson.skill_id)
        vids = videos.for_skill(lesson.skill_id)
        out.append({**lessons.public(lesson), "furthest_block": row.furthest_block if row else 0,
                    "completed": bool(row and row.completed_at),
                    "section": info.section if info else None,
                    "domain": info.domain if info else None,
                    "questions": counts.get(lesson.skill_id, 0),
                    "videos": len(vids),
                    "videos_ready": sum(videos.is_ready(settings, v.label) for v in vids),
                    "videos_watched": sum(bool(watched.get(v.label) and
                                               watched[v.label].completed_at) for v in vids)})
    return {"lessons": out,
            "orientation": [_video(v, settings, watched) for v in videos.orientation(exam)],
            "library": {g: [_video(v, settings, watched) for v in vs]
                        for g, vs in videos.library(exam).items()}}


@router.get("/students/{student_id}/lessons/{lesson_id}")
def get_lesson(
    student_id: UUID, lesson_id: str, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    lesson = _lesson_or_404(lesson_id, settings)
    row = db.scalar(select(LessonProgress).where(
        LessonProgress.student_profile_id == profile.id,
        LessonProgress.lesson_id == lesson.lesson_id))
    blocked = block_reason(db, identity, settings, profile.id)
    return {**lessons.public(lesson, detail=True),
            "videos": [_video(v, settings, _watched(db, profile.id))
                       for v in videos.for_skill(lesson.skill_id)],
            "questions": count_by_skill(db, settings).get(lesson.skill_id, 0),
            "furthest_block": row.furthest_block if row else 0,
            "completed": bool(row and row.completed_at),
            "ask": {"available": blocked is None, "reason": blocked[1] if blocked else None,
                    "ai": blocked is None
                    and ai_provider_for(identity, settings, profile.id) is not None}}


@router.put("/students/{student_id}/lessons/{lesson_id}/progress")
def save_lesson_progress(
    student_id: UUID, lesson_id: str, body: LessonStep, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    """Progress only moves forward, so a retry or an old tab can never undo it."""
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    if not identity.has_consent(profile.id, "guardian_consent"):
        # nothing is recorded about a student until a guardian has confirmed consent
        raise HTTPException(403, "A guardian must confirm consent first.")
    lesson = _lesson_or_404(lesson_id, settings)
    if body.furthest_block >= len(lesson.blocks):
        raise HTTPException(422, "That block does not exist.")
    row = db.scalar(select(LessonProgress).where(
        LessonProgress.student_profile_id == profile.id,
        LessonProgress.lesson_id == lesson.lesson_id))
    if row is None:
        row = LessonProgress(student_profile_id=profile.id, lesson_id=lesson.lesson_id,
                             lesson_version=lesson.version, furthest_block=0)
        db.add(row)
    row.furthest_block = max(row.furthest_block, body.furthest_block)
    if body.completed and row.completed_at is None:
        row.completed_at = datetime.now(UTC)
    db.flush()
    return {"furthest_block": row.furthest_block, "completed": row.completed_at is not None}


class VideoWatch(BaseModel):
    seconds: int = Field(ge=0, le=6 * 60 * 60)
    completed: bool = False


@router.put("/students/{student_id}/videos/{label}/progress")
def save_video_progress(
    student_id: UUID, label: str, body: VideoWatch, who: Me,
    identity: Annotated[IdentityService, Depends(get_identity)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """How far a student has watched. Like lesson progress it only moves forward, so a retry or
    an old tab can never undo it (invariant 6)."""
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    if not identity.has_consent(profile.id, "guardian_consent"):
        raise HTTPException(403, "A guardian must confirm consent first.")
    video = next((v for v in videos.catalogue() if v.label == label), None)
    if video is None:
        raise HTTPException(404, "Not found")
    row = db.scalar(select(VideoProgress).where(
        VideoProgress.student_profile_id == profile.id, VideoProgress.video_label == label))
    if row is None:
        row = VideoProgress(student_profile_id=profile.id, video_label=label, seconds_watched=0)
        db.add(row)
    row.seconds_watched = max(row.seconds_watched, min(body.seconds, video.seconds))
    if body.completed and row.completed_at is None:
        row.completed_at = datetime.now(UTC)
    db.flush()
    return {"seconds_watched": row.seconds_watched, "completed": row.completed_at is not None}
