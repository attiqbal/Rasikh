"""rasikh-mastery-v1: a per-standard study-aid estimate from a pupil's own recent answers.

Deterministic and versioned (invariants 1 and 3). Like Examutor's mastery-v1 (app/modules/learn),
it uses recent answers with minimum counts; it adds item difficulty and hint use, and shows the
result as one of the attainment bands of the class's band profile (WS4).

It may use practice answers, because it only plans practice. It is never reported evidence: the
result carries no `reportable` flag, and reports read WS4's check attainment, never this
(red-team C1). It never labels a child: it describes how secure the work on one standard is.

Rules (v1):
- The last RECENT answers per standard count; rapid guesses are left out.
- A correct answer earns 1, or HINT_CREDIT if the pupil used a hint first; a wrong answer 0.
- Each answer is weighted by its item's difficulty (1-7): 0.6 + 0.1 x difficulty, so a hard item
  counts a little more than an easy one. Unknown difficulty counts as 4.
- Fewer than EARLY answers: shown as an early estimate.
- A secure standard (band better than the profile's focus band) not practised for REVIEW_DAYS
  comes back as review (memory: does it hold up after a few weeks?).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.modules.learning_loop.bands import BandProfile

METHOD_VERSION = "rasikh-mastery-v1"
RECENT = 10
EARLY = 5
HINT_CREDIT = 0.5
REVIEW_DAYS = 21
DEFAULT_DIFFICULTY = 4


@dataclass(frozen=True)
class Evidence:
    standard_id: UUID
    is_correct: bool
    at: datetime
    difficulty: int | None = None
    hints_used: int = 0
    rapid_guess: bool = False
    time_ms: int | None = None
    tier: str = "practice"


@dataclass(frozen=True)
class Mastery:
    standard_id: UUID
    n: int  # answers counted
    correct: int  # of those, right (with or without a hint)
    share: float | None  # weighted credit, 0..1
    band: int | None
    early: bool  # fewer than EARLY answers: an early estimate
    secure: bool
    review_due: bool
    last_at: datetime | None
    method_version: str
    profile_key: str


def _weight(difficulty: int | None) -> float:
    d = DEFAULT_DIFFICULTY if difficulty is None else min(7, max(1, difficulty))
    return 0.6 + 0.1 * d


def estimate(evidence: Iterable[Evidence], profile: BandProfile, now: datetime
             ) -> list[Mastery]:
    """One estimate per standard seen, ordered by standard id."""
    by_std: dict[UUID, list[Evidence]] = {}
    for e in evidence:
        by_std.setdefault(e.standard_id, []).append(e)
    out: list[Mastery] = []
    for sid in sorted(by_std, key=str):
        everything = sorted(by_std[sid], key=lambda e: e.at)
        last_at = everything[-1].at
        counted = [e for e in everything if not e.rapid_guess][-RECENT:]
        if not counted:
            out.append(Mastery(sid, 0, 0, None, None, True, False, False, last_at,
                               METHOD_VERSION, profile.key))
            continue
        total = sum(_weight(e.difficulty) for e in counted)
        credit = sum(_weight(e.difficulty) * (0.0 if not e.is_correct else
                                              HINT_CREDIT if e.hints_used else 1.0)
                     for e in counted)
        share = credit / total
        band = profile.band(share)
        early = len(counted) < EARLY
        secure = not early and band < profile.focus_from_band
        review = secure and now - last_at >= timedelta(days=REVIEW_DAYS)
        out.append(Mastery(sid, len(counted), sum(e.is_correct for e in counted), share, band,
                           early, secure, review, last_at, METHOD_VERSION, profile.key))
    return out


def by_standard(ms: Sequence[Mastery]) -> dict[UUID, Mastery]:
    return {m.standard_id: m for m in ms}
