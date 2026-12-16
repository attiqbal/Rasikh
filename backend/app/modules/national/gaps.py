"""Where is there room to improve? Gap rules (gaps-v1). Ranks gaps, never schools.

Each gap carries its size, its range, the pupils it covers, pointers for experts ("is it weak in
every curriculum or one?") and the levers the ministry already controls. Pointers are evidence
laid side by side, not verdicts, and Rasikh never picks a lever: people decide.

Trends compare raw shares between periods. Until check-in forms are linked by calibrated anchor
items, every trend says `equating: none`, so a change can be a harder form as much as learning.
"""

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

from app.modules.curriculum.exams import CONTENT
from app.modules.national.aggregate import Z95, Cell, Key

GAPS_VERSION = "gaps-v1"
LEVERS_FILE = CONTENT / "national" / "levers.json"
GROUP_KINDS = {"curriculum": "curriculum_gap", "region": "region_gap", "voucher": "voucher_gap"}
WIDENING = 0.03  # a track gap that grew by 3 points or more is marked widening


@dataclass(frozen=True)
class Thresholds:
    weak_reaching: float = 0.40
    gap: float = 0.15


@cache
def levers() -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = json.loads(LEVERS_FILE.read_text(encoding="utf-8"))["levers"]
    return data


def levers_for(kind: str) -> list[str]:
    return [lv["id"] for lv in levers() if kind in lv["applies_to"]]


def _shown(c: Cell | None) -> bool:
    return c is not None and c.suppressed is None and c.reaching is not None


def _reach(c: Cell | None) -> float | None:
    """The share reaching the expected band, if the figure is published."""
    return c.reaching if c is not None and c.suppressed is None else None


def _se(c: Cell, attr: str = "") -> float | None:
    lo, hi = (c.reaching_lower, c.reaching_upper) if attr == "reaching" else (c.lower, c.upper)
    if lo is None or hi is None:
        return None
    return (hi - lo) / (2 * Z95)


def _ref(c: Cell) -> dict[str, Any]:
    k = c.key
    return {"breakdown": k.breakdown, "value": k.value or None, "grade": k.grade or None,
            "track": k.track or None, "standard_id": k.standard or None}


def _fig(c: Cell) -> dict[str, Any]:
    return {"reaching": c.reaching, "reaching_lower": c.reaching_lower,
            "reaching_upper": c.reaching_upper, "pupils": c.pupils, "schools": c.schools}


def _gap(kind: str, cell: Cell, size: float, *, compared_with: Cell | None = None,
         pointers: Sequence[dict[str, Any]] = (), certainty: str = "clear",
         extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return {
        "id": f"{kind}:{cell.key.breakdown}:{cell.key.value}:{cell.key.grade}:{cell.key.track}:"
              f"{cell.key.standard}",
        "kind": kind, "where": _ref(cell), "figure": _fig(cell),
        "compared_with": _fig(compared_with) if compared_with else None,
        "size": round(size, 4), "pupils": cell.pupils,
        "pupils_affected": round(size * cell.pupils), "certainty": certainty,
        "pointers": list(pointers), "levers": levers_for(kind), **(extra or {}),
    }


def _index(cells: Sequence[Cell]) -> dict[Key, Cell]:
    return {c.key: c for c in cells}


def weak_standards(cells: Sequence[Cell], t: Thresholds) -> list[dict[str, Any]]:
    idx = _index(cells)
    out = []
    for c in cells:
        k = c.key
        reach = _reach(c)
        if k.breakdown != "nation" or not k.standard or k.track or reach is None:
            continue
        if reach >= t.weak_reaching:
            continue
        pointers: list[dict[str, Any]] = []
        for b in ("curriculum", "region"):
            groups = [g for g in cells if g.key.breakdown == b and g.key.grade == k.grade
                      and g.key.standard == k.standard and not g.key.track and _shown(g)]
            if groups:
                weak = sorted(g.key.value for g in groups
                              if g.reaching is not None and g.reaching < t.weak_reaching)
                pointers.append({"kind": f"weak_in_all_{b}" if len(weak) == len(groups)
                                 else f"weak_in_some_{b}", "of": len(groups), "weak": weak})
        native = _reach(idx.get(Key("nation", "", k.grade, "native", k.standard)))
        additional = _reach(idx.get(Key("nation", "", k.grade, "additional", k.standard)))
        if native is not None and additional is not None:
            if additional < t.weak_reaching <= native:
                pointers.append({"kind": "mainly_additional_language"})
            elif native < t.weak_reaching:
                pointers.append({"kind": "weak_for_native_speakers_too"})
        certainty = ("clear" if c.reaching_upper is not None and c.reaching_upper < t.weak_reaching
                     else "borderline")
        out.append(_gap("weak_standard", c, t.weak_reaching - reach, pointers=pointers,
                        certainty=certainty, extra={"threshold": t.weak_reaching}))
    return out


def group_gaps(cells: Sequence[Cell], t: Thresholds) -> list[dict[str, Any]]:
    """A curriculum, region or voucher group well below the nation on the same figure, with
    ranges that do not overlap."""
    idx = _index(cells)
    out = []
    for c in cells:
        k = c.key
        kind = GROUP_KINDS.get(k.breakdown)
        # Curricula are compared per standard (a fit issue shows on one standard); regions and
        # voucher groups on pooled figures only, so a region is not listed once per standard.
        reach = _reach(c)
        if kind is None or k.track or reach is None or (k.standard and kind != "curriculum_gap"):
            continue
        nation = idx.get(Key("nation", "", k.grade, "", k.standard))
        n_reach = _reach(nation)
        if nation is None or n_reach is None:
            continue
        size = n_reach - reach
        if size < t.gap:
            continue
        if c.reaching_upper is None or nation.reaching_lower is None \
                or c.reaching_upper >= nation.reaching_lower:
            continue
        pointers = []
        if k.standard and n_reach >= t.weak_reaching:
            pointers.append({"kind": f"weak_in_this_{k.breakdown}_only"})
        out.append(_gap(kind, c, size, compared_with=nation, pointers=pointers))
    return out


def track_gaps(cells: Sequence[Cell], previous: Sequence[Cell], t: Thresholds
               ) -> list[dict[str, Any]]:
    """Native-speaker and additional-language pupils far apart nationally, per grade."""
    idx, prev = _index(cells), _index(previous)
    out = []
    for c in cells:
        k = c.key
        reach = _reach(c)
        if k.breakdown != "nation" or k.track != "additional" or k.standard or reach is None:
            continue
        native = idx.get(Key("nation", "", k.grade, "native", ""))
        n_reach = _reach(native)
        if native is None or n_reach is None:
            continue
        size = n_reach - reach
        if size < t.gap or c.reaching_upper is None or native.reaching_lower is None \
                or c.reaching_upper >= native.reaching_lower:
            continue
        p_add = _reach(prev.get(k))
        p_nat = _reach(prev.get(Key("nation", "", k.grade, "native", "")))
        trend = None
        if p_add is not None and p_nat is not None:
            before = p_nat - p_add
            trend = {"before": round(before, 4), "change": round(size - before, 4),
                     "widening": size - before >= WIDENING, "equating": "none"}
        out.append(_gap("track_gap", c, size, compared_with=native, extra={"trend": trend}))
    return out


def change(now: Cell | None, before: Cell | None) -> dict[str, Any] | None:
    """Change in mean share between two periods with a 95% range (independent periods)."""
    if not (now and before and now.suppressed is None and before.suppressed is None
            and now.mean is not None and before.mean is not None):
        return None
    se_now, se_before = _se(now), _se(before)
    d = now.mean - before.mean
    if se_now is None or se_before is None:
        return {"change": round(d, 4), "lower": None, "upper": None, "equating": "none"}
    half = Z95 * math.sqrt(se_now ** 2 + se_before ** 2)
    return {"change": round(d, 4), "lower": round(d - half, 4), "upper": round(d + half, 4),
            "equating": "none"}


def direction(ch: dict[str, Any] | None) -> str | None:
    if ch is None or ch["lower"] is None:
        return None
    if ch["lower"] > 0:
        return "rising"
    if ch["upper"] < 0:
        return "falling"
    return "flat"


def region_trends(history: Sequence[Sequence[Cell]]) -> list[dict[str, Any]]:
    """Regions flat or falling: over the last two changes when three periods exist, else the
    last one. `history` is oldest first, the current release last."""
    if len(history) < 2:
        return []
    idxs = [_index(h) for h in history]
    out = []
    for c in history[-1]:
        k = c.key
        if k.breakdown != "region" or k.grade or k.track or k.standard or not _shown(c):
            continue
        changes = [change(idxs[i].get(k), idxs[i - 1].get(k))
                   for i in range(max(1, len(idxs) - 2), len(idxs))]
        dirs = [direction(ch) for ch in changes]
        if None in dirs or not all(d in ("flat", "falling") for d in dirs):
            continue
        kind = "falling_region" if dirs[-1] == "falling" else "flat_region"
        last = changes[-1] or {"change": 0.0}
        out.append(_gap(kind, c, max(-last["change"], 0.0),
                        extra={"changes": changes, "periods_flat": len(dirs)}))
    return out


def rank(cells: Sequence[Cell], history: Sequence[Sequence[Cell]], t: Thresholds
         ) -> list[dict[str, Any]]:
    """All gaps, largest first by pupils affected (size times pupils covered)."""
    previous = history[-2] if len(history) >= 2 else []
    gaps = [*weak_standards(cells, t), *group_gaps(cells, t), *track_gaps(cells, previous, t),
            *region_trends(history)]
    gaps.sort(key=lambda g: (-g["pupils_affected"], g["id"]))
    for i, g in enumerate(gaps, start=1):
        g["order"] = i
    return gaps
