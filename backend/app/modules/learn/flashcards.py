"""Flashcards built from a student's own misses (the mistakes notebook), scheduled by Leitner boxes.

Cards show reviewed question text through the question bank's interface; the student rates their
own recall (this is a study aid, not a score, so it never reaches scoring). Ownership is checked
on every call (invariant 7).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.assessment.service import missed_versions
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import leitner
from app.modules.learn.models import CardState
from app.modules.question_bank import service as qb


@dataclass
class FlashcardService:
    db: Session
    identity: IdentityService

    def sync(self, user: User, student_id: UUID) -> dict[str, int]:
        """Add a card for every missed question that is not in the deck yet."""
        profile = self.identity.owned_profile(user, student_id)
        have = set(self.db.scalars(select(CardState.question_version_id).where(
            CardState.student_profile_id == profile.id)))
        missing = [vid for vid in missed_versions(self.db, profile.id) if vid not in have]
        added = 0
        if missing:
            now = datetime.now(UTC)
            # ON CONFLICT: two syncs at once (a double tap, React's development double effect)
            # must not both insert the same card.
            inserted = self.db.execute(
                insert(CardState)
                .values([{"student_profile_id": profile.id, "question_version_id": vid,
                          "box": 1, "reviews": 0, "lapses": 0, "due_at": now,
                          "schedule_version": leitner.SCHEDULE_VERSION} for vid in missing])
                .on_conflict_do_nothing(
                    index_elements=[CardState.student_profile_id, CardState.question_version_id])
                .returning(CardState.id)
            ).all()
            added = len(inserted)
        return {"added": added, "total": len(have) + len(missing)}

    def due(self, user: User, student_id: UUID, limit: int = 10) -> dict[str, Any]:
        profile = self.identity.owned_profile(user, student_id)
        now = datetime.now(UTC)
        rows = self.db.scalars(select(CardState).where(
            CardState.student_profile_id == profile.id, CardState.due_at <= now)
            .order_by(CardState.due_at).limit(limit)).all()
        cards = []
        for row in rows:
            qv = qb.get_version(self.db, row.question_version_id)
            if qv is None:
                continue
            cards.append({"id": str(row.id), "box": row.box, "front": qb.public_view(qv),
                          "back": qb.feedback_view(qv)})
        return {"cards": cards, "schedule_version": leitner.SCHEDULE_VERSION}

    def review(self, user: User, card_id: UUID, recalled: bool) -> dict[str, Any]:
        row = self.db.get(CardState, card_id)
        if row is None:
            raise NotFound
        self.identity.owned_profile(user, row.student_profile_id)
        now = datetime.now(UTC)
        row.box, row.due_at = leitner.next_state(row.box, recalled, now)
        row.last_reviewed_at = now
        row.reviews += 1
        row.lapses += 0 if recalled else 1
        self.db.flush()
        return {"id": str(row.id), "box": row.box, "due_at": row.due_at.isoformat()}
