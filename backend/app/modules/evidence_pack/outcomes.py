"""Deterministic rules for teacher-judged supervised evidence (invariants 1 and 3).

A teacher judges each pupil on each standard of a check with one of four outcomes. The score
that goes with an outcome is fixed by `METHOD_VERSION`, never by an AI, and is stored on every
result so a past result can always be explained.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

METHOD_VERSION = "teacher-judgement-v1"
# v2: a section counts towards a criterion only once it holds something (v1 counted empty ones),
# and lessons, feedback and weekly family messages are connected.
PACK_VERSION = "evidence-pack-v2"


class Kind(StrEnum):
    IN_CLASS = "in_class"  # a short supervised task in the lesson: written, practical or seen
    ORAL = "oral"  # the pupil explains their thinking to the teacher


class Mode(StrEnum):
    WRITTEN = "written"
    PRACTICAL = "practical"
    OBSERVED = "observed"
    SPOKEN = "spoken"


MODES_FOR: dict[Kind, frozenset[Mode]] = {
    Kind.IN_CLASS: frozenset({Mode.WRITTEN, Mode.PRACTICAL, Mode.OBSERVED}),
    Kind.ORAL: frozenset({Mode.SPOKEN}),
}


class Outcome(StrEnum):
    SECURE = "secure"
    DEVELOPING = "developing"
    NOT_YET = "not_yet"
    ABSENT = "absent"  # no evidence either way; never counts against a pupil


SCORES: dict[Outcome, float] = {Outcome.SECURE: 1.0, Outcome.DEVELOPING: 0.5,
                                Outcome.NOT_YET: 0.0}


class Explained(StrEnum):
    """For an oral check about a piece of the pupil's own work: could they explain it in their
    own words? A prompt for a conversation, never an accusation; staff only."""

    YES = "yes"
    PARTLY = "partly"
    NO = "no"


class Source(StrEnum):
    """`contracts.evidence` sources this module produces."""

    SUPERVISED = "supervised"
    ORAL = "oral"


SOURCE_FOR: dict[Kind, Source] = {Kind.IN_CLASS: Source.SUPERVISED, Kind.ORAL: Source.ORAL}

NEXT_STEP_MAX = 280
NOTE_MAX = 280
TITLE_MAX = 120
MAX_STANDARDS = 5  # a check is short: at most five standards


def score(outcome: Outcome) -> float | None:
    """The score for an outcome; None for absent (absence is not evidence)."""
    return SCORES.get(outcome)


@dataclass(frozen=True)
class Judged:
    """One live (not superseded, not voided) result, as the rules below read it."""

    pupil_id: UUID
    standard_id: UUID
    outcome: Outcome
    at: datetime
    kind: Kind


def latest_by_standard(results: Iterable[Judged]) -> dict[tuple[UUID, UUID], Judged]:
    """The most recent non-absent judgement per (pupil, standard). Ties break on kind, so the
    answer never depends on row order."""
    out: dict[tuple[UUID, UUID], Judged] = {}
    for r in sorted(results, key=lambda r: (r.at, r.kind.value)):
        if r.outcome is Outcome.ABSENT:
            continue
        out[(r.pupil_id, r.standard_id)] = r
    return out


@dataclass(frozen=True)
class FollowUp:
    """How the school closed gaps: of the (pupil, standard) pairs first judged not yet, how many
    were judged again later, and how many of those moved to developing or secure."""

    not_yet: int
    rechecked: int
    moved_on: int


def follow_up(results: Sequence[Judged]) -> FollowUp:
    by_pair: dict[tuple[UUID, UUID], list[Judged]] = {}
    for r in sorted(results, key=lambda r: (r.at, r.kind.value)):
        if r.outcome is not Outcome.ABSENT:
            by_pair.setdefault((r.pupil_id, r.standard_id), []).append(r)
    not_yet = rechecked = moved = 0
    for rs in by_pair.values():
        first = next((i for i, r in enumerate(rs) if r.outcome is Outcome.NOT_YET), None)
        if first is None:
            continue
        not_yet += 1
        later = rs[first + 1:]
        if later:
            rechecked += 1
            if later[-1].outcome in (Outcome.SECURE, Outcome.DEVELOPING):
                moved += 1
    return FollowUp(not_yet, rechecked, moved)
