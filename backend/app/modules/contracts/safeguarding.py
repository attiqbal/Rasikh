"""contracts.safeguarding: raising a welfare concern flag (B6 implements the queue; B5 messages,
B9 AI features and teachers' screens call it).

A flag is a pointer, not a copy: `excerpt_ref` says where the words are (a message, a draft, a
tutor turn) so only the welfare team, on a need-to-know basis, opens them through the owning
module. Never pass the pupil's words, a name or a diagnosis in `reason` or `note`.

Raising a flag must never be lost, so with no implementation bound this raises `NotBound`
(B6 merges before B5 and B9, the first callers).
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


class FlagSource(StrEnum):
    TEACHER = "teacher"  # a member of staff raised it by hand
    MESSAGE = "message"  # a parent-teacher or school message (B5)
    AI_TUTOR = "ai_tutor"  # tutor mode or ask-this-lesson (B9)
    AI_DRAFT = "ai_draft"  # a pupil's draft read for AI feedback (WS13, B9)
    PUPIL = "pupil"  # the pupil asked for help
    SYSTEM = "system"  # a deterministic rule (e.g. attendance pattern), explained


class FlagReason(StrEnum):
    """Machine reason codes; the welfare team sees the wording in their language."""

    SELF_HARM = "self_harm"
    ABUSE = "abuse"
    BULLYING = "bullying"
    DISTRESS = "distress"
    INAPPROPRIATE_CONTACT = "inappropriate_contact"
    ATTENDANCE = "attendance"
    OTHER = "other"


@dataclass(frozen=True)
class ExcerptRef:
    kind: str  # "<stream>.<object>", e.g. "b5.message", "b9.tutor_turn", "ws13.draft"
    id: uuid.UUID


@dataclass(frozen=True)
class FlagReceipt:
    flag_id: uuid.UUID
    duplicate: bool = False  # the same source + excerpt was already flagged (idempotent)


class SafeguardingQueue(Protocol):
    def raise_flag(self, source: FlagSource, subject_ids: Sequence[uuid.UUID],
                   reason: FlagReason, excerpt_ref: ExcerptRef | None, *,
                   organisation_id: uuid.UUID, raised_by: uuid.UUID | None = None,
                   note: str | None = None) -> FlagReceipt:
        """`subject_ids` are schools_pupils ids. Joins the caller's transaction."""
        ...


class QueueFactory(Protocol):
    def __call__(self, db: "Session") -> SafeguardingQueue: ...


QUEUE: Slot[QueueFactory] = Slot("safeguarding")


def raise_flag(db: "Session", source: FlagSource, subject_ids: Sequence[uuid.UUID],
               reason: FlagReason, excerpt_ref: ExcerptRef | None, *,
               organisation_id: uuid.UUID, raised_by: uuid.UUID | None = None,
               note: str | None = None) -> FlagReceipt:
    return QUEUE.get()(db).raise_flag(source, subject_ids, reason, excerpt_ref,
                                      organisation_id=organisation_id, raised_by=raised_by,
                                      note=note)
