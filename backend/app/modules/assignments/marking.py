"""mark-v1: rubric checking and points, deterministic code (invariant 1).

A rubric has one to eight criteria. Each criterion has a code, a description in Arabic or English
(or both), an optional standard and two to six levels with whole, rising, non-negative points.
The teacher picks one level per criterion; code adds the points. Without a rubric, the teacher
gives whole points out of the assignment's maximum. No AI decides any mark here.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

METHOD_VERSION = "mark-v1"
MAX_CRITERIA = 8
LEVELS = (2, 6)
CODE_RE = re.compile(r"^[a-z0-9_]{1,24}$")
TEXT_MAX = 300
MAX_POINTS_PER_LEVEL = 100


class RubricError(ValueError):
    pass


def _text(d: Mapping[str, Any], where: str) -> dict[str, str]:
    out = {}
    for lang in ("ar", "en"):
        v = d.get(lang)
        if v is None:
            continue
        if not isinstance(v, str) or not v.strip() or len(v) > TEXT_MAX:
            raise RubricError(f"{where}: {lang} text must be 1-{TEXT_MAX} characters")
        out[lang] = v.strip()
    if not out:
        raise RubricError(f"{where}: give the text in Arabic or English")
    return out


def check_criteria(raw: Sequence[Mapping[str, Any]],
                   known_standards: set[UUID] | None = None) -> list[dict[str, Any]]:
    """Validate and normalise rubric criteria. Raises RubricError with a readable reason."""
    if not 1 <= len(raw) <= MAX_CRITERIA:
        raise RubricError(f"a rubric has 1 to {MAX_CRITERIA} criteria")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for i, c in enumerate(raw):
        code = c.get("code")
        if not isinstance(code, str) or not CODE_RE.match(code) or code in seen:
            raise RubricError(f"criterion {i + 1}: code must be unique, a-z, 0-9 or _")
        seen.add(code)
        std = c.get("standard_id")
        if std is not None:
            try:
                sid = UUID(str(std))
            except ValueError as exc:
                raise RubricError(f"criterion {code}: unknown standard") from exc
            if known_standards is not None and sid not in known_standards:
                raise RubricError(f"criterion {code}: unknown standard")
            std = str(sid)
        levels = c.get("levels")
        if not isinstance(levels, list) or not LEVELS[0] <= len(levels) <= LEVELS[1]:
            raise RubricError(f"criterion {code}: {LEVELS[0]} to {LEVELS[1]} levels")
        lv: list[dict[str, Any]] = []
        last = -1
        for j, level in enumerate(levels):
            pts = level.get("points")
            if type(pts) is not int or not 0 <= pts <= MAX_POINTS_PER_LEVEL or pts <= last:
                raise RubricError(f"criterion {code}: level points must be whole numbers that "
                                  "rise from level to level")
            last = pts
            lv.append({"points": pts, **_text(level, f"criterion {code} level {j + 1}")})
        out.append({"code": code, **_text(c, f"criterion {code}"), "standard_id": std,
                    "levels": lv})
    return out


def max_points(criteria: Sequence[Mapping[str, Any]]) -> int:
    return sum(c["levels"][-1]["points"] for c in criteria)


def rubric_standards(criteria: Sequence[Mapping[str, Any]]) -> set[UUID]:
    return {UUID(c["standard_id"]) for c in criteria if c.get("standard_id")}


@dataclass(frozen=True)
class Marked:
    points: int | None
    max_points: int | None
    # {standard_id: [points, max]} for criteria tied to standards
    by_standard: dict[str, list[int]]
    levels: dict[str, int]
    method_version: str = METHOD_VERSION


def mark_with_rubric(criteria: Sequence[Mapping[str, Any]],
                     chosen: Mapping[str, int]) -> Marked:
    """Points from one chosen level per criterion. Every criterion needs a level."""
    codes = {c["code"] for c in criteria}
    if set(chosen) != codes:
        raise RubricError("choose one level for every criterion")
    total = 0
    by_std: dict[str, list[int]] = {}
    for c in criteria:
        allowed = [lv["points"] for lv in c["levels"]]
        pts = chosen[c["code"]]
        if type(pts) is not int or pts not in allowed:
            raise RubricError(f"criterion {c['code']}: choose one of its levels")
        total += pts
        if c.get("standard_id"):
            cell = by_std.setdefault(c["standard_id"], [0, 0])
            cell[0] += pts
            cell[1] += allowed[-1]
    return Marked(total, max_points(criteria), by_std, dict(chosen))


def mark_with_points(points: int | None, out_of: int | None) -> Marked:
    if out_of is None:
        if points is not None:
            raise RubricError("this assignment is not marked with points")
        return Marked(None, None, {}, {})
    if type(points) is not int or not 0 <= points <= out_of:
        raise RubricError(f"points must be a whole number from 0 to {out_of}")
    return Marked(points, out_of, {}, {})
