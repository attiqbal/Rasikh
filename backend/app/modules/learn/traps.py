"""Trap library: one page per trap a wrong answer can set, plus a safe-answer routine per section.

Pages live in `content/sat/traps/*.json` so people review them like questions. Reading and
Writing codes match `distractor_traps` on bank items (21 codes); Math codes (`m-...`) follow the
taxonomy in docs/product/PERSONALIZED_LEARNING.md 4.1 A and are not on Math items yet. A page is
shown to students only once its status is `approved`, or, for private testing with
`EXAMUTOR_SERVE_UNREVIEWED_ITEMS`, while it is still a draft, clearly labelled.

The text is a study aid. It never decides an answer key, a score or which option is correct
(invariant 1): the server reads trap codes from the item version, never from this file.
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import Settings
from app.modules.curriculum import exams

TRAP_DIR = exams.content_dir("sat") / "traps"
SERVABLE = ("approved",)
KINDS = ("trap", "routine")
SECTIONS = ("reading_writing", "math")
FAMILIES = ("meaning", "support", "logic", "grammar", "math", "routine")
FAMILY_NAMES = {
    "meaning": "Word meaning and tone", "support": "What the text supports",
    "logic": "Goals, links and data", "grammar": "Grammar and punctuation",
    "math": "Math pitfalls", "routine": "Safe-answer routines",
}


class TrapError(ValueError):
    pass


@dataclass(frozen=True)
class Trap:
    code: str
    kind: str
    section: str
    family: str
    name: str
    one_liner: str
    definition: str
    how_it_fools_you: str
    checklist: tuple[str, ...]
    quick_check: str
    examples: tuple[dict[str, str], ...]
    skills: tuple[str, ...]
    status: str
    version: int

    @property
    def unreviewed(self) -> bool:
        return self.status not in SERVABLE


EXAMPLE_FIELDS = ("text", "question", "trap_choice", "better_choice", "why")


def validate(raw: dict[str, Any]) -> Trap:
    try:
        trap = Trap(
            code=raw["code"], kind=raw["kind"], section=raw["section"], family=raw["family"],
            name=raw["name"], one_liner=raw["one_liner"], definition=raw["definition"],
            how_it_fools_you=raw["how_it_fools_you"], checklist=tuple(raw["checklist"]),
            quick_check=raw["quick_check"],
            examples=tuple({k: str(e[k]) for k in EXAMPLE_FIELDS} for e in raw["examples"]),
            skills=tuple(raw["skills"]), status=raw["status"], version=int(raw["version"]))
    except KeyError as exc:
        raise TrapError(f"missing field {exc}") from exc
    if trap.kind not in KINDS or trap.section not in SECTIONS or trap.family not in FAMILIES:
        raise TrapError(f"{trap.code}: bad kind, section or family")
    if not 3 <= len(trap.checklist) <= 6 or not all(s.strip() for s in trap.checklist):
        raise TrapError(f"{trap.code}: a checklist needs 3 to 6 steps")
    if trap.kind == "trap" and not trap.examples:
        raise TrapError(f"{trap.code}: a trap page needs at least one example")
    return trap


@lru_cache
def _load(directory: Path) -> tuple[Trap, ...]:
    traps = tuple(validate(json.loads(p.read_text())) for p in sorted(directory.glob("*.json")))
    codes = [t.code for t in traps]
    if len(codes) != len(set(codes)):
        raise TrapError("duplicate trap code")
    return traps


def load_all(directory: Path = TRAP_DIR) -> tuple[Trap, ...]:
    return _load(directory)


def visible(settings: Settings) -> list[Trap]:
    return [t for t in load_all() if not t.unreviewed or settings.serve_unreviewed_items]


def find(settings: Settings, code: str) -> Trap | None:
    return next((t for t in visible(settings) if t.code == code), None)


def routine_for(settings: Settings, section: str) -> Trap | None:
    return next((t for t in visible(settings) if t.kind == "routine" and t.section == section),
                None)


def summary(trap: Trap) -> dict[str, Any]:
    return {"code": trap.code, "kind": trap.kind, "section": trap.section, "family": trap.family,
            "family_name": FAMILY_NAMES[trap.family], "name": trap.name,
            "one_liner": trap.one_liner, "quick_check": trap.quick_check,
            "unreviewed": trap.unreviewed, "version": trap.version}


def page(trap: Trap) -> dict[str, Any]:
    return {**summary(trap), "definition": trap.definition,
            "how_it_fools_you": trap.how_it_fools_you, "checklist": list(trap.checklist),
            "examples": list(trap.examples), "skills": list(trap.skills)}


def card(trap: Trap) -> dict[str, Any]:
    """The short safety card shown after a miss: name, quick check and checklist only."""
    return {"code": trap.code, "name": trap.name, "one_liner": trap.one_liner,
            "quick_check": trap.quick_check, "checklist": list(trap.checklist),
            "unreviewed": trap.unreviewed}
