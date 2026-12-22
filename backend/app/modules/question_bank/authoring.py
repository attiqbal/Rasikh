"""Questions written by schools and authorities, stored in the question bank.

The bank owns the rows and the version rules (invariant 4): a draft can change, a published
version never does, and an edit of a published question is a new version that replaces it when
published. Who may do what, and which standards a question assesses, is decided by the caller
(school_questions). These questions carry exam code and section "school", so the exam engine
never serves them.
"""

import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.question_bank.importer import hash_of
from app.modules.question_bank.models import Question, QuestionReview, QuestionVersion

SCHOOL = "school"  # exam code, section and tier of a school-written question
CHECKLIST = "school-item-v1"


@dataclass(frozen=True)
class Written:
    """What an author gives for one question; already checked by the caller."""

    subject: str
    answer_type: str  # multiple_choice | numeric_entry
    difficulty: int
    content: dict[str, Any]
    use: str = "practice"  # practice | check


def create(db: Session, w: Written, *, scope_level: int, scope_id: UUID,
           organisation_id: UUID | None, author: UUID, status: str,
           question_id: str | None = None) -> QuestionVersion:
    q = Question(id=question_id or f"SQ-{uuid.uuid4().hex}", exam_code=SCHOOL,
                 section=SCHOOL, domain=w.subject, skill_id=SCHOOL,
                 scope_level=scope_level, scope_id=scope_id, organisation_id=organisation_id,
                 use=w.use, created_by=author)
    db.add(q)
    db.flush()
    return _add_version(db, q, w, 1, status)


def _add_version(db: Session, q: Question, w: Written, version: int, status: str
                 ) -> QuestionVersion:
    qv = QuestionVersion(question_id=q.id, version=version, status=status, tier=SCHOOL,
                         provenance="written by school or authority staff",
                         answer_type=w.answer_type, difficulty=w.difficulty,
                         difficulty_basis="author", content=w.content,
                         content_hash=hash_of(w.content))
    db.add(qv)
    db.flush()
    return qv


def latest(db: Session, question_id: str) -> QuestionVersion | None:
    return db.scalar(select(QuestionVersion).where(QuestionVersion.question_id == question_id)
                     .order_by(QuestionVersion.version.desc()).limit(1))


def owned(db: Session, question_id: str) -> Question | None:
    """The question row, if a school or authority wrote it."""
    q = db.get(Question, question_id)
    return q if q is not None and q.scope_id is not None else None


def revise(db: Session, q: Question, w: Written) -> QuestionVersion:
    """Change a draft in place, or start the next version of a published question. Whether the
    question is for practice or for checks is fixed once it has been published: pupils may have
    practised it already."""
    now = latest(db, q.id)
    if now is None:
        raise LookupError(q.id)
    if now.status not in ("draft", "in_review"):
        return _add_version(db, q, w, now.version + 1, "draft")
    if now.version == 1:
        q.use, q.domain = w.use, w.subject
    now.content, now.content_hash = w.content, hash_of(w.content)
    now.answer_type, now.difficulty, now.status = w.answer_type, w.difficulty, "draft"
    db.flush()
    return now


def publish(db: Session, qv: QuestionVersion, now: datetime) -> None:
    """Publish a version and retire the one it replaces, so only one is ever served."""
    for old in db.scalars(select(QuestionVersion).where(
            QuestionVersion.question_id == qv.question_id, QuestionVersion.id != qv.id,
            QuestionVersion.status == "published")):
        old.status, old.retired_at = "retired", now
    qv.status, qv.published_at = "published", now
    db.flush()


def retire(db: Session, question_id: str, now: datetime) -> None:
    for qv in db.scalars(select(QuestionVersion).where(
            QuestionVersion.question_id == question_id)):
        if qv.status == "published":
            qv.status, qv.retired_at = "retired", now
        elif qv.status in ("draft", "in_review"):
            db.delete(qv)
    db.flush()


def add_review(db: Session, qv: QuestionVersion, reviewer: UUID, accept: bool, note: str | None
               ) -> None:
    db.add(QuestionReview(question_version_id=qv.id, reviewer_label="school staff",
                          reviewer_user_id=reviewer, role="subject_reviewer",
                          verdict="accept" if accept else "fix", checklist_version=CHECKLIST,
                          notes={"note": note} if note else None))
    db.flush()


def last_notes(db: Session, version_ids: Iterable[UUID]) -> dict[UUID, str]:
    """The newest "please change" note on each version."""
    ids = list(version_ids)
    out: dict[UUID, str] = {}
    if ids:
        for r in db.scalars(select(QuestionReview).where(
                QuestionReview.question_version_id.in_(ids), QuestionReview.verdict == "fix")
                .order_by(QuestionReview.created_at)):
            out[r.question_version_id] = str((r.notes or {}).get("note", ""))
    return out


def in_scopes(db: Session, scopes: Sequence[UUID], *, subject: str | None = None,
              version_ids: Iterable[UUID] | None = None, statuses: Sequence[str] | None = None,
              limit: int = 200) -> list[tuple[Question, QuestionVersion]]:
    """Each question written at one of `scopes` with its newest version, newest first."""
    top = (select(QuestionVersion.question_id, func.max(QuestionVersion.version).label("v"))
           .group_by(QuestionVersion.question_id).subquery())
    stmt = (select(Question, QuestionVersion)
            .join(top, top.c.question_id == Question.id)
            .join(QuestionVersion, (QuestionVersion.question_id == Question.id)
                  & (QuestionVersion.version == top.c.v))
            .where(Question.scope_id.in_(list(scopes))))
    if subject:
        stmt = stmt.where(Question.domain == subject)
    if statuses:
        stmt = stmt.where(QuestionVersion.status.in_(list(statuses)))
    if version_ids is not None:
        stmt = stmt.where(QuestionVersion.id.in_(list(version_ids)))
    rows = db.execute(stmt.order_by(QuestionVersion.created_at.desc(), Question.id).limit(limit))
    return [(q, qv) for q, qv in rows.unique().all()]


def live(db: Session, question_ids: Iterable[str]) -> set[str]:
    """Which of these questions have a published version."""
    ids = list(question_ids)
    return set(db.scalars(select(QuestionVersion.question_id).where(
        QuestionVersion.question_id.in_(ids), QuestionVersion.status == "published"))) \
        if ids else set()


def known_hashes(db: Session, scope_id: UUID, hashes: Iterable[str]) -> set[str]:
    """Which of these contents the scope already has, so a repeated import adds nothing."""
    return set(db.scalars(select(QuestionVersion.content_hash).join(
        Question, Question.id == QuestionVersion.question_id).where(
        Question.scope_id == scope_id, QuestionVersion.content_hash.in_(list(hashes)))))
