import json
from pathlib import Path

from app.modules.scoring.estimate import (
    SCORE_METHOD_VERSION,
    SectionScale,
    item_from_band,
    routing_cut,
    section_estimate,
)

REPO = Path(__file__).resolve().parents[2]
ANCHORS = json.loads((REPO / "content/sat/scoring/official_anchors.json").read_text())


def scale(sec: str) -> SectionScale:
    p = ANCHORS["section_population"][sec]
    bands = [(lo, hi) for lo, hi in ANCHORS["skills_insight_bands"][sec]]
    return SectionScale(p["mean"], p["sd"], bands)


RW = scale("reading_writing")
ITEMS = [item_from_band(b, True, RW) for b in (1, 2, 3, 3, 4, 4, 4, 5, 5, 6, 7) * 2]


def test_deterministic_and_versioned() -> None:
    resp = [(it, i % 3 != 0) for i, it in enumerate(ITEMS)]
    a, b = section_estimate(resp, RW, True), section_estimate(resp, RW, True)
    assert a == b
    assert a.method_version == SCORE_METHOD_VERSION


def test_bounds_rounding_and_range() -> None:
    for k in range(len(ITEMS) + 1):
        resp = [(it, i < k) for i, it in enumerate(ITEMS)]
        e = section_estimate(resp, RW, True)
        assert 200 <= e.low <= e.score <= e.high <= 800
        assert e.score % 10 == 0


def test_extremes() -> None:
    assert section_estimate([(it, True) for it in ITEMS], RW, True).score == 800
    assert section_estimate([(it, False) for it in ITEMS], RW, True).score == 200
    # A perfect paper on the easier route is not automatically 800.
    easy = [item_from_band(b, True, RW) for b in (1, 2, 2, 3, 3, 4) * 4]
    assert section_estimate([(it, True) for it in easy], RW, False).score < 800


def test_one_more_correct_never_lowers_estimate() -> None:
    base = [(it, i % 2 == 0) for i, it in enumerate(ITEMS)]
    before = section_estimate(base, RW, True).theta
    for j, (it, ok) in enumerate(base):
        if not ok:
            flipped = base[:j] + [(it, True)] + base[j + 1 :]
            assert section_estimate(flipped, RW, True).theta >= before


def test_guessing_like_pattern_scores_lower() -> None:
    # Same raw score: missing the easy items but hitting the hard ones looks like guessing,
    # which the official description says the model takes into account.
    ranked = sorted(ITEMS, key=lambda it: it.b)
    half = len(ranked) // 2
    consistent = [(it, i < half) for i, it in enumerate(ranked)]
    guessy = [(it, i >= len(ranked) - half) for i, it in enumerate(ranked)]
    assert section_estimate(guessy, RW, True).theta < section_estimate(consistent, RW, True).theta


def test_typed_answers_have_no_guessing_floor() -> None:
    assert item_from_band(4, False, RW).c == 0.0
    assert item_from_band(4, True, RW).c > 0.0


def test_routing_cut_near_median() -> None:
    cut = routing_cut(ITEMS, RW, ANCHORS["section_population"]["reading_writing"]["p50"])
    assert 0 < cut < len(ITEMS)
