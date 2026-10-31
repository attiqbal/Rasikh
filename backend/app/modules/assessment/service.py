"""Questions other modules may ask assessment, kept small so they need not know its tables."""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assessment.models import ExamAttempt

LIVE_STATUSES = ("created", "in_progress", "break")


def has_active_mock(db: Session, student_id: UUID) -> bool:
    """True while a mock exam is open, during which no help of any kind is given."""
    return db.scalar(select(ExamAttempt.id).where(
        ExamAttempt.student_profile_id == student_id, ExamAttempt.mode == "mock",
        ExamAttempt.status.in_(LIVE_STATUSES)).limit(1)) is not None


def missed_versions(db: Session, student_id: UUID) -> list[UUID]:
    """Question versions the student got wrong in finished practice answers or scored mocks."""
    from app.modules.assessment.models import (
        ModuleAttempt,
        PracticeItem,
        PracticeSet,
        Response,
    )

    practice = select(PracticeItem.question_version_id).join(
        PracticeSet, PracticeSet.id == PracticeItem.practice_set_id).where(
        PracticeSet.student_profile_id == student_id, PracticeItem.is_correct.is_(False))
    mocks = select(Response.question_version_id).join(
        ModuleAttempt, ModuleAttempt.id == Response.module_attempt_id).join(
        ExamAttempt, ExamAttempt.id == ModuleAttempt.exam_attempt_id).where(
        ExamAttempt.student_profile_id == student_id, ExamAttempt.status == "scored",
        ExamAttempt.counts_in_reports.is_(True), Response.is_correct.is_(False),
        Response.is_pretest.is_(False))
    return list(dict.fromkeys([*db.scalars(practice), *db.scalars(mocks)]))


def answers_per_day(db: Session, student_id: UUID, tz: ZoneInfo,
                    since: datetime) -> dict[date, int]:
    """Practice questions answered per local calendar day since `since`."""
    from sqlalchemy import func

    from app.modules.assessment.models import PracticeItem, PracticeSet

    local_day = func.date(func.timezone(tz.key, PracticeItem.answered_at))
    rows = db.execute(
        select(local_day, func.count()).join(
            PracticeSet, PracticeSet.id == PracticeItem.practice_set_id).where(
            PracticeSet.student_profile_id == student_id,
            PracticeItem.answered_at.is_not(None), PracticeItem.answered_at >= since)
        .group_by(local_day)).all()
    return {d: int(n) for d, n in rows}


def skill_results(db: Session, student_id: UUID) -> list[tuple[UUID, bool, datetime]]:
    """(question version, correct?, when) for every answer that counts, oldest first.

    Practice answers count as they are made; mock answers count once the mock is scored
    (unscored pretest slots and restarted attempts are left out).
    """
    from app.modules.assessment.models import (
        ModuleAttempt,
        PracticeItem,
        PracticeSet,
        Response,
    )

    practice = db.execute(
        select(PracticeItem.question_version_id, PracticeItem.is_correct,
               PracticeItem.answered_at).join(
            PracticeSet, PracticeSet.id == PracticeItem.practice_set_id).where(
            PracticeSet.student_profile_id == student_id,
            PracticeItem.is_correct.is_not(None), PracticeItem.answered_at.is_not(None))).all()
    mocks = db.execute(
        select(Response.question_version_id, Response.is_correct, ExamAttempt.submitted_at)
        .join(ModuleAttempt, ModuleAttempt.id == Response.module_attempt_id)
        .join(ExamAttempt, ExamAttempt.id == ModuleAttempt.exam_attempt_id)
        .where(ExamAttempt.student_profile_id == student_id, ExamAttempt.status == "scored",
               ExamAttempt.counts_in_reports.is_(True), Response.is_correct.is_not(None),
               Response.is_pretest.is_(False), ExamAttempt.submitted_at.is_not(None))).all()
    rows = [(v, bool(c), t) for v, c, t in [*practice, *mocks] if t is not None]
    return sorted(rows, key=lambda r: r[2])


def practice_choices(db: Session, student_id: UUID) -> list[tuple[UUID, str, bool]]:
    """(question version, chosen answer, correct?) for every answered practice question."""
    from app.modules.assessment.models import PracticeItem, PracticeSet

    rows = db.execute(
        select(PracticeItem.question_version_id, PracticeItem.answer, PracticeItem.is_correct)
        .join(PracticeSet, PracticeSet.id == PracticeItem.practice_set_id)
        .where(PracticeSet.student_profile_id == student_id,
               PracticeItem.answered_at.is_not(None), PracticeItem.answer.is_not(None),
               PracticeItem.is_correct.is_not(None))
        .order_by(PracticeItem.answered_at)).all()
    return [(v, str(a), bool(c)) for v, a, c in rows]
