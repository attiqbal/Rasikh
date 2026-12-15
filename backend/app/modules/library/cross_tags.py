"""Cross-cutting tags (cross-tags-v1): the QNCF competencies and the AI-literacy and
data-science strand (content/tags/cross-cutting.json). Lessons and resources carry them beside
their Qatar standard tags, so a school can show where each competency is taught (MOE-2, MOE-6).
They are labels for teaching material, never scores for pupils.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parents[4] / "content" / "tags" / "cross-cutting.json"
MAX_TAGS = 10


@dataclass(frozen=True)
class CrossTag:
    code: str
    group: str
    ar: str
    en: str


@cache
def _load() -> tuple[str, dict[str, CrossTag], tuple[dict[str, Any], ...]]:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    tags = {t["code"]: CrossTag(t["code"], g["code"], t["ar"], t["en"])
            for g in data["groups"] for t in g["tags"]}
    groups = tuple({"code": g["code"], "provenance": g["provenance"], "title": g["title"],
                    "tags": [{"code": t["code"], "ar": t["ar"], "en": t["en"]}
                             for t in g["tags"]]} for g in data["groups"])
    return data["version"], tags, groups


def version() -> str:
    return _load()[0]


def known(code: str) -> bool:
    return code in _load()[1]


def check(codes: list[str] | tuple[str, ...]) -> list[str]:
    """The codes in order, without repeats; ValueError for an unknown code or too many."""
    out = list(dict.fromkeys(codes))
    if len(out) > MAX_TAGS:
        raise ValueError("at most 10 competency and strand tags")
    if bad := [c for c in out if not known(c)]:
        raise ValueError(f"unknown tag {bad[0]}")
    return out


def catalogue() -> dict[str, Any]:
    v, _, groups = _load()
    return {"version": v, "groups": list(groups)}


def labels(codes: list[str]) -> list[dict[str, str]]:
    tags = _load()[1]
    return [{"code": c, "group": tags[c].group, "ar": tags[c].ar, "en": tags[c].en}
            for c in codes if c in tags]
