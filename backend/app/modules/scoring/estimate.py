"""Examutor score estimate, method `score-estimate-anchor-v1` (pure functions, no I/O).

Item difficulty comes from its 1-7 band, anchored to the SAT scale by College Board's
published Skills Insight score bands; ability is the EAP estimate under a 3PL model with
the SAT population (annual report mean and SD) as the prior. Every number this produces
is an Examutor estimate, never an official score. Design: docs/assessment/SCORING_MODEL.md.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

SCORE_METHOD_VERSION = "score-estimate-anchor-v1"

# Model constants, fitted in scripts/scoring/fit_anchor.py against the official
# linear-form conversion tables (content/sat/scoring/official_anchors.json).
DEFAULT_A = 1.5  # discrimination on the population-theta scale
RESPONSE_PROBABILITY = 0.55  # chance a student at a band's midpoint answers a band item correctly
MC_GUESS = 0.2  # lower asymptote for four-option multiple choice; typed answers have none

_GRID = [i / 20 for i in range(-100, 101)]  # theta from -5 to 5
_PRIOR = [math.exp(-t * t / 2) for t in _GRID]


@dataclass(frozen=True)
class ItemParams:
    a: float
    b: float
    c: float


@dataclass(frozen=True)
class SectionScale:
    """Population scale of one section: theta = (score - mean) / sd."""

    mean: float
    sd: float
    bands: Sequence[tuple[int, int]]  # Skills Insight score range per band 1-7

    def theta(self, score: float) -> float:
        return (score - self.mean) / self.sd

    def score(self, theta: float) -> float:
        return self.mean + self.sd * theta


@dataclass(frozen=True)
class Estimate:
    score: int
    low: int
    high: int
    theta: float
    theta_sd: float
    method_version: str = SCORE_METHOD_VERSION


def item_from_band(
    band: int,
    multiple_choice: bool,
    scale: SectionScale,
    a: float = DEFAULT_A,
    rp: float = RESPONSE_PROBABILITY,
) -> ItemParams:
    """Place an item so a student at its band's midpoint answers correctly with chance rp."""
    lo, hi = scale.bands[band - 1]
    target = scale.theta((lo + hi) / 2)
    c = MC_GUESS if multiple_choice else 0.0
    p = (rp - c) / (1 - c)
    return ItemParams(a=a, b=target - math.log(p / (1 - p)) / a, c=c)


def p_correct(theta: float, item: ItemParams) -> float:
    return item.c + (1 - item.c) / (1 + math.exp(-item.a * (theta - item.b)))


def eap(responses: Sequence[tuple[ItemParams, bool]]) -> tuple[float, float]:
    """Posterior mean and SD of theta given scored responses (pattern scoring)."""
    post = list(_PRIOR)
    for item, correct in responses:
        for i, t in enumerate(_GRID):
            p = p_correct(t, item)
            post[i] *= p if correct else 1 - p
    total = sum(post)
    mean = sum(t * w for t, w in zip(_GRID, post, strict=True)) / total
    var = sum((t - mean) ** 2 * w for t, w in zip(_GRID, post, strict=True)) / total
    return mean, math.sqrt(var)


def _round10(x: float) -> int:
    return int(min(800, max(200, 10 * math.floor(x / 10 + 0.5))))


def section_estimate(
    responses: Sequence[tuple[ItemParams, bool]],
    scale: SectionScale,
    reached_harder_module: bool,
) -> Estimate:
    """Section estimate with a one-SD range. Omitted answers must be passed as incorrect."""
    theta, sd = eap(responses)
    score = scale.score(theta)
    if responses and all(ok for _, ok in responses) and reached_harder_module:
        score = 800.0  # a perfect section on the harder route is the top of the scale
    if responses and not any(ok for _, ok in responses):
        score = 200.0
    half = scale.sd * sd
    return Estimate(
        score=_round10(score),
        low=_round10(score - half),
        high=_round10(score + half),
        theta=theta,
        theta_sd=sd,
    )


def summed_score_posteriors(items: Sequence[ItemParams]) -> list[tuple[float, float]]:
    """EAP theta (mean, SD) for each raw score 0..n on these items (Lord-Wingersky)."""
    n = len(items)
    like = [[1.0 if r == 0 else 0.0 for r in range(n + 1)] for _ in _GRID]
    for item in items:
        for i, t in enumerate(_GRID):
            p = p_correct(t, item)
            row = like[i]
            for r in range(n, -1, -1):
                row[r] = row[r] * (1 - p) + (row[r - 1] * p if r > 0 else 0.0)
    out = []
    for r in range(n + 1):
        w = [_PRIOR[i] * like[i][r] for i in range(len(_GRID))]
        total = sum(w)
        mean = sum(t * x for t, x in zip(_GRID, w, strict=True)) / total
        var = sum((t - mean) ** 2 * x for t, x in zip(_GRID, w, strict=True)) / total
        out.append((mean, math.sqrt(var)))
    return out


def routing_cut(module1_scored: Sequence[ItemParams], scale: SectionScale, median: float) -> int:
    """Smallest Module 1 raw score whose estimate reaches the population median score.

    College Board states the routing break point sits near the median section score.
    """
    target = scale.theta(median)
    for raw, (theta, _) in enumerate(summed_score_posteriors(module1_scored)):
        if theta >= target:
            return raw
    return len(module1_scored)
