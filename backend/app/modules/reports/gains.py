"""Progress between two periods (gain-v1). Never shown as raw before-and-after (red-team C1).

Pupils are matched on the standards they were measured on in both periods. Each matched pupil's
start and end share are pooled over those standards. Two figures are reported:

- the group's mean gain with a 95% range, over matched pupils only;
- for pupils who started below the minimum, the gain adjusted for regression to the mean. Pupils
  picked because they scored low at the start would, on average, score higher next time even
  with no learning, because part of a low score is bad luck. The expected end score with no
  growth is the group mean plus `reliability * (start - group mean)`; the adjusted gain is the
  mean of `end - expected`. Reliability is estimated from the data (the share of start-score
  variance that is not binomial noise). It is a placeholder estimate until items are calibrated.

Below `MIN_MATCHED` matched pupils nothing is computed; the report says so.
"""

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.modules.learning_loop.attainment import Z95

METHOD_VERSION = "gain-v1"
MIN_MATCHED = 5


@dataclass(frozen=True)
class PupilResult:
    pupil_id: UUID
    standard_id: UUID
    n: int
    correct: int
    below_minimum: bool


@dataclass(frozen=True)
class Gain:
    matched: int
    mean_gain: float | None
    lower: float | None
    upper: float | None
    started_below: int
    below_adjusted_gain: float | None
    below_lower: float | None
    below_upper: float | None
    reliability: float | None
    common_standards: int
    method_version: str = METHOD_VERSION
    note: str | None = None


def _pool(rows: Iterable[PupilResult], keep: set[UUID]) -> dict[UUID, tuple[int, int, bool]]:
    acc: dict[UUID, list[int]] = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        if r.standard_id in keep:
            a = acc[r.pupil_id]
            a[0] += r.n
            a[1] += r.correct
            a[2] |= int(r.below_minimum)
    return {p: (n, k, bool(b)) for p, (n, k, b) in acc.items() if n > 0}


def _mean_ci(xs: Sequence[float]) -> tuple[float | None, float | None, float | None]:
    if not xs:
        return None, None, None
    m = statistics.fmean(xs)
    if len(xs) < 2:
        return m, None, None
    half = Z95 * statistics.stdev(xs) / math.sqrt(len(xs))
    return m, m - half, m + half


def gain(before: Sequence[PupilResult], after: Sequence[PupilResult]) -> Gain:
    pairs_before = {(r.pupil_id, r.standard_id) for r in before}
    common_pairs = {(r.pupil_id, r.standard_id) for r in after} & pairs_before
    common_std = {s for _, s in common_pairs}
    keep_b = [r for r in before if (r.pupil_id, r.standard_id) in common_pairs]
    keep_a = [r for r in after if (r.pupil_id, r.standard_id) in common_pairs]
    b = _pool(keep_b, common_std)
    a = _pool(keep_a, common_std)
    pupils = sorted(set(b) & set(a), key=str)
    if len(pupils) < MIN_MATCHED:
        return Gain(len(pupils), None, None, None, 0, None, None, None, None, len(common_std),
                    note="too few pupils measured on the same standards in both periods")
    x = {p: b[p][1] / b[p][0] for p in pupils}
    y = {p: a[p][1] / a[p][0] for p in pupils}
    m, lo, hi = _mean_ci([y[p] - x[p] for p in pupils])
    # Reliability: 1 - (mean binomial error variance) / (observed variance of start shares).
    xs = list(x.values())
    var = statistics.pvariance(xs)
    err = statistics.fmean(x[p] * (1 - x[p]) / b[p][0] for p in pupils)
    rel = 1.0 if var == 0 else min(1.0, max(0.0, 1 - err / var))
    mx = statistics.fmean(xs)
    low = [p for p in pupils if b[p][2]]
    adj = [y[p] - (mx + rel * (x[p] - mx)) for p in low]
    am, alo, ahi = _mean_ci(adj) if len(low) >= MIN_MATCHED else (None, None, None)
    note = None if len(low) >= MIN_MATCHED or not low else \
        "too few pupils started below the minimum to show their adjusted gain"
    return Gain(len(pupils), m, lo, hi, len(low), am, alo, ahi, rel, len(common_std), note=note)
