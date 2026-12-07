"""Per-standard attainment from one sitting: deterministic code, versioned (invariants 1 and 3).

For each standard: N scored answers (rapid guesses excluded and counted), the share correct, a
95% Wilson interval, the band of the share and the bands at each end of the interval. A small N
gives a wide band range, which screens show instead of a falsely exact band.

Practice sittings may be scored the same way to plan practice, but the tier and the reportable
flag travel with every result (`evidence.py`), and only reportable results feed reports.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from app.modules.learning_loop.bands import BandProfile

METHOD_VERSION = "attainment-v1"
Z95 = 1.959964
MIN_N = 3  # below this a standard's result is shown as "too few answers", band range only


@dataclass(frozen=True)
class MarkedAnswer:
    standard_id: UUID
    is_correct: bool
    rapid_guess: bool = False


@dataclass(frozen=True)
class StandardResult:
    standard_id: UUID
    n: int  # answers scored
    correct: int
    excluded: int  # rapid guesses, not scored
    share: float | None
    lower: float | None
    upper: float | None
    band: int | None
    band_best: int | None  # band of the upper end of the interval
    band_worst: int | None  # band of the lower end
    below_minimum: bool
    low_n: bool
    method_version: str
    profile_key: str


def wilson(correct: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n <= 0 or not 0 <= correct <= n:
        raise ValueError("need 0 <= correct <= n and n > 0")
    p = correct / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def score(answers: Iterable[MarkedAnswer], profile: BandProfile) -> list[StandardResult]:
    """One result per standard seen, in a stable order (by standard id)."""
    counts: dict[UUID, list[int]] = {}
    for a in answers:
        c = counts.setdefault(a.standard_id, [0, 0, 0])  # n, correct, excluded
        if a.rapid_guess:
            c[2] += 1
        else:
            c[0] += 1
            c[1] += int(a.is_correct)
    out = []
    for sid in sorted(counts, key=str):
        n, k, x = counts[sid]
        if n == 0:
            out.append(StandardResult(sid, 0, 0, x, None, None, None, None, None, None, False,
                                      True, METHOD_VERSION, profile.key))
            continue
        share = k / n
        lo, hi = wilson(k, n)
        band = profile.band(share)
        out.append(StandardResult(
            sid, n, k, x, share, lo, hi, band, profile.band(hi), profile.band(lo),
            profile.below_minimum(band), n < MIN_N, METHOD_VERSION, profile.key))
    return out
