"""Integrity flags on answers (versioned, invariant 3). Flags never change a mark: they tell the
teacher and the period snapshot (WS5) how far a result can be trusted.

- rapid guess: answered faster than anyone could read the item. Excluded from attainment N and
  counted separately, so a pupil who clicked through is not mistaken for a pupil who struggles.
- implausible change: a sitting whose answers moved from wrong to right unusually often. Each such
  change is flagged so an adult can look; nothing is decided automatically.

Thresholds are placeholders until real answer times calibrate them per item.
"""

import math
from dataclasses import dataclass

FLAGS_VERSION = "integrity-v1"
RAPID_GUESS_FLOOR_MS = 2_000  # below this no item can be read and answered
RAPID_GUESS_SHARE = 0.10  # or under a tenth of the item's typical time, when one is known
IMPLAUSIBLE_MIN_CHANGES = 3
IMPLAUSIBLE_SHARE = 0.25


def rapid_guess(time_ms: int | None, typical_ms: int | None = None) -> bool:
    if time_ms is None:
        return False
    threshold = RAPID_GUESS_FLOOR_MS
    if typical_ms:
        threshold = max(threshold, int(typical_ms * RAPID_GUESS_SHARE))
    return time_ms < threshold


@dataclass(frozen=True)
class SittingIntegrity:
    answered: int
    rapid_guesses: int
    wrong_to_right: int
    implausible_changes: bool
    version: str = FLAGS_VERSION


def sitting_integrity(answered: int, rapid_guesses: int, wrong_to_right: int) -> SittingIntegrity:
    limit = max(IMPLAUSIBLE_MIN_CHANGES, math.ceil(IMPLAUSIBLE_SHARE * answered))
    return SittingIntegrity(answered, rapid_guesses, wrong_to_right, wrong_to_right >= limit)
