"""Mock pacing: where the time went in one mock exam, and the trend across mocks.

A study aid only. The seconds per question come from the exam page (`dwell_ms`: the time the
question was on screen up to the student's last change to it), so they are an honest guess, not
a clock: the server clock alone still decides when a module ends (invariant 5), and nothing here
changes marking, routing, scores or access (invariant 1). The target for a question is its
module's own allowed time divided by its questions, so a student with extended time is compared
with their own allowance. Versioned as `mock-pace-v1` and stored on every result (invariant 3).
"""

import statistics
from typing import Any, TypedDict

MOCK_PACE_VERSION = "mock-pace-v1"
RUSHED_BELOW = 0.4  # under 40% of the target: answered in a hurry
SLOW_ABOVE = 1.75  # over 175% of the target: a time sink


class Timed(TypedDict):
    section: str
    seconds: int | None  # None: no time was recorded for this question
    target: int  # seconds this module allows per question
    correct: bool


def seconds_of(dwell_ms: int | None) -> int | None:
    """Whole seconds from a recorded dwell; None when nothing was recorded."""
    if not dwell_ms or dwell_ms <= 0:
        return None
    return max(1, round(dwell_ms / 1000))


def target_seconds(allowed_seconds: float, questions: int) -> int:
    return max(1, round(allowed_seconds / questions)) if questions > 0 else 0


def label(seconds: int | None, target: int) -> str | None:
    """"rushed", "steady" or "slow" against the target; None when there is no time or target."""
    if seconds is None or target <= 0:
        return None
    if seconds < RUSHED_BELOW * target:
        return "rushed"
    if seconds > SLOW_ABOVE * target:
        return "slow"
    return "steady"


def summarise(rows: list[Timed]) -> dict[str, Any]:
    """Per section: the target, the median time, and how many misses were rushed or slow."""
    sections: dict[str, dict[str, Any]] = {}
    for section in dict.fromkeys(r["section"] for r in rows):  # keeps the order met
        mine = [r for r in rows if r["section"] == section]
        timed = [r for r in mine if r["seconds"] is not None]
        labels = [(label(r["seconds"], r["target"]), r["correct"]) for r in timed]
        targets = [r["target"] for r in mine if r["target"] > 0]
        sections[section] = {
            "target_seconds": round(statistics.mean(targets)) if targets else None,
            "questions": len(mine),
            "timed": len(timed),
            "median_seconds": (round(statistics.median(r["seconds"] or 0 for r in timed))
                               if timed else None),
            "rushed_misses": sum(1 for lab, ok in labels if lab == "rushed" and not ok),
            "slow_misses": sum(1 for lab, ok in labels if lab == "slow" and not ok),
            "slow_correct": sum(1 for lab, ok in labels if lab == "slow" and ok),
        }
    return {"pace_version": MOCK_PACE_VERSION,
            "timed": sum(s["timed"] for s in sections.values()), "sections": sections}


def trend_row(counts: dict[str, Any]) -> dict[str, Any]:
    """What one finished mock adds to the trend: exact counts per section and in all."""
    sections = {name: {"correct": int(v.get("correct", 0)), "scored": int(v.get("scored", 0))}
                for name, v in (counts.get("sections") or {}).items()}
    routes = [m.get("route") for v in (counts.get("sections") or {}).values()
              for m in v.get("modules", {}).values() if m.get("route")]
    bands = [m["band"] for v in (counts.get("sections") or {}).values()
             for m in v.get("modules", {}).values() if m.get("band") is not None]
    correct = sum(v["correct"] for v in sections.values())
    scored = sum(v["scored"] for v in sections.values())
    return {"sections": sections, "correct": correct, "scored": scored,
            "percent": round(100 * correct / scored) if scored else None,
            # What explains a raw count: the route reached (SAT, GRE) or the band (GMAT).
            "route": "/".join(routes) if routes else None,
            "band": round(sum(bands) / len(bands), 1) if bands else None,
            "incomplete": bool(counts.get("incomplete"))}
