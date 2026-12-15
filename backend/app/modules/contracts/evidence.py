"""contracts.evidence: one shape for every piece of evidence about a pupil and a standard.

ADR 0003 and red-team C1: practice signals are never reported evidence. `practice` events feed
the pupil's own study aids and the teacher's view of practice only; reports, evidence packs,
national figures and school ratings read only the reported sources (`REPORTED_SOURCES`). Code
that builds a report must filter with `is_reported_evidence`, and a test in each such stream
must show a practice event is left out.

Scores are 0..1 (share of the standard shown) so sources can sit side by side; the owning
module keeps its own raw marks. `method` names the versioned rule that produced the score
(invariant 3), e.g. "b3.rubric-v1".
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


class EvidenceSource(StrEnum):
    PRACTICE = "practice"  # self-paced practice, retrieval, homework quizzes: never reported
    TEACHER = "teacher"  # a teacher's judgement or mark on work (rubric, gradebook)
    SUPERVISED = "supervised"  # a supervised in-class or authority-locked check-in
    ORAL = "oral"  # an oral check heard by a teacher
    PROJECT = "project"  # a marked project or portfolio piece


REPORTED_SOURCES = frozenset({EvidenceSource.TEACHER, EvidenceSource.SUPERVISED,
                              EvidenceSource.ORAL, EvidenceSource.PROJECT})


def is_reported_evidence(source: EvidenceSource | str) -> bool:
    return EvidenceSource(source) in REPORTED_SOURCES


@dataclass(frozen=True)
class EvidenceEvent:
    pupil_id: uuid.UUID  # schools_pupils.id
    standard_code: str
    source: EvidenceSource
    score: float  # 0..1
    at: datetime  # server time (invariant 5)
    framework_id: uuid.UUID | None = None
    organisation_id: uuid.UUID | None = None
    origin_kind: str | None = None  # "b3.mark", "b7.oral_check"; where to find the detail
    origin_id: uuid.UUID | None = None
    method: str | None = None  # versioned scoring rule (invariant 3)

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("evidence score must be between 0 and 1")
        object.__setattr__(self, "source", EvidenceSource(self.source))

    @property
    def reported(self) -> bool:
        return is_reported_evidence(self.source)


class EvidenceSink(Protocol):
    """Receives evidence for the learner profile (B7 binds the real one)."""

    def record(self, db: "Session", events: Sequence[EvidenceEvent]) -> None: ...


class _Discard:
    """Until the learner-profile sink is bound, evidence stays in the producing module's own
    tables (where it already lives) and this hand-off is a no-op."""

    def record(self, db: "Session", events: Sequence[EvidenceEvent]) -> None:
        return None


SINK: Slot[EvidenceSink] = Slot("evidence")
SINK.bind(_Discard())


def record_evidence(db: "Session", events: Sequence[EvidenceEvent]) -> None:
    SINK.get().record(db, events)
