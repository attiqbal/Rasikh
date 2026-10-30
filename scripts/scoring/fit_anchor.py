"""Fit and stress-test the score-estimate-anchor-v1 constants against official data.

Usage (from backend/): uv run python ../scripts/scoring/fit_anchor.py

1. Fit: pick discrimination `a` and response probability `rp` so the model, applied to a
   linear form with a typical band mix, reproduces the official linear-form raw-to-scale
   conversions (averaged midpoints of four College Board practice-test scoring guides).
2. Simulate the adaptive mock: Module 1 routing cut at the population median (as College
   Board describes), the easier-route ceiling, and accuracy against simulated true scores.
"""

import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.modules.scoring.estimate import (
    ItemParams,
    SectionScale,
    item_from_band,
    routing_cut,
    section_estimate,
    summed_score_posteriors,
)

ANCHORS = json.loads((ROOT / "content/sat/scoring/official_anchors.json").read_text())
# Assumed band mix of an official linear form (not published); centred on band 4.
LINEAR_MIX = [0.05, 0.12, 0.2, 0.26, 0.2, 0.12, 0.05]
# Examutor mock form design (scored items per module, by band 1-7).
MODULE1 = [1, 3, 5, 7, 5, 3, 1]
EASIER_M2 = [3, 6, 7, 5, 3, 1, 0]
HARDER_M2 = [0, 1, 3, 5, 7, 6, 3]
SECTIONS = {
    "reading_writing": {"linear_n": 66, "mc_share": 1.0, "per_module": 25,
                        "key": "reading_writing_raw_0_to_66"},
    "math": {"linear_n": 54, "mc_share": 0.72, "per_module": 20, "key": "math_raw_0_to_54"},
}


def scale(sec: str) -> SectionScale:
    p = ANCHORS["section_population"][sec]
    bands = [(lo, hi) for lo, hi in ANCHORS["skills_insight_bands"][sec]]
    return SectionScale(p["mean"], p["sd"], bands)


def build(counts: list[int], sec: str, a: float, rp: float, mc_share: float) -> list[ItemParams]:
    items = []
    for band, k in enumerate(counts, 1):
        for j in range(k):
            items.append(item_from_band(band, j < round(k * mc_share), scale(sec), a, rp))
    return items


def scaled(counts_total: int, mix: list[float]) -> list[int]:
    counts = [round(w * counts_total) for w in mix]
    counts[mix.index(max(mix))] += counts_total - sum(counts)
    return counts


def fit(sec: str) -> tuple[float, float, float]:
    cfg = SECTIONS[sec]
    official = ANCHORS["linear_form_conversion_midpoints"][cfg["key"]]
    sc, best = scale(sec), (1e9, 0.0, 0.0)
    for a in [1.0 + 0.1 * i for i in range(15)]:
        for rp in [0.35 + 0.05 * i for i in range(8)]:
            items = build(scaled(cfg["linear_n"], LINEAR_MIX), sec, a, rp, cfg["mc_share"])
            pred = [min(800.0, max(200.0, sc.score(t))) for t, _ in summed_score_posteriors(items)]
            pred[-1] = 800.0
            err = [p - o for p, o in zip(pred[3:], official[3:], strict=True)]
            rmse = math.sqrt(sum(e * e for e in err) / len(err))
            if rmse < best[0]:
                best = (rmse, a, rp)
    return best


def simulate(sec: str, a: float, rp: float, students: int = 3000) -> dict:
    cfg, sc = SECTIONS[sec], scale(sec)
    n = cfg["per_module"]

    def design(counts: list[int]) -> list[ItemParams]:
        return build(scaled(n, [c / sum(counts) for c in counts]), sec, a, rp, cfg["mc_share"])

    m1, easy, hard = design(MODULE1), design(EASIER_M2), design(HARDER_M2)
    cut = routing_cut(m1, sc, ANCHORS["section_population"][sec]["p50"])
    ceiling = section_estimate([(i, True) for i in m1[: cut - 1] + easy]
                               + [(i, False) for i in m1[cut - 1 :]], sc, False).score
    rng = random.Random(7)
    errs, covered = [], 0
    for _ in range(students):
        theta = rng.gauss(0, 1)
        resp = [(i, rng.random() < i.c + (1 - i.c) / (1 + math.exp(-i.a * (theta - i.b))))
                for i in m1]
        harder = sum(ok for _, ok in resp) >= cut
        for i in hard if harder else easy:
            resp.append((i, rng.random() < i.c + (1 - i.c) / (1 + math.exp(-i.a * (theta - i.b)))))
        est = section_estimate(resp, sc, harder)
        true = min(800, max(200, sc.score(theta)))
        errs.append(est.score - true)
        covered += est.low <= true <= est.high
    return {
        "routing_cut": f"{cut} of {len(m1)} scored Module 1 items "
                       f"(about {cut + 1} of {len(m1) + 2} with pretest items)",
        "easier_route_best_score": ceiling,
        "mean_abs_error": round(sum(abs(e) for e in errs) / students),
        "range_covers_true_score": f"{covered / students:.0%}",
    }


def main() -> None:
    for sec in SECTIONS:
        rmse, a, rp = fit(sec)
        print(f"{sec}: fit a={a:.1f} rp={rp:.2f}, error vs official linear tables {rmse:.0f} points")
        print("  simulation:", simulate(sec, a, rp))


if __name__ == "__main__":
    main()
