"""Skill playbooks: the built-in tutor's per-skill teaching notes.

One entry per skill in `content/<exam>/tutor/skill_playbooks.json` (SAT and GMAT today; an exam
without the file simply has none): a three-step hint ladder, the
method, a speed tip and a self-check question. They are written for the skill, never for one
question, so they cannot contain an item's answer. The tutor uses them when a question has no
written hints or steps of its own (most Reading and Writing items), and to coach after an answer.

Like lessons and trap pages they are drafts until reviewed: students see an entry only once its
status is `approved`, or, in a private test with `EXAMUTOR_SERVE_UNREVIEWED_ITEMS`, as a draft.
A change after approval bumps the entry's version (invariant 3).
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.config import Settings

CONTENT = Path(__file__).resolve().parents[4] / "content"
SERVABLE = ("approved",)


class PlaybookError(ValueError):
    pass


@dataclass(frozen=True)
class Playbook:
    skill_id: str
    version: int
    status: str
    big_idea: str
    hints: tuple[str, str, str]
    method: tuple[str, ...]
    fast_tip: str
    self_check: str


def _validate(raw: dict[str, object]) -> Playbook:
    try:
        hints = tuple(str(h).strip() for h in raw["hints"])  # type: ignore[attr-defined]
        method = tuple(str(m).strip() for m in raw["method"])  # type: ignore[attr-defined]
        texts = [str(raw[k]).strip() for k in ("big_idea", "fast_tip", "self_check")]
    except KeyError as exc:
        raise PlaybookError(f"missing field {exc}") from exc
    if len(hints) != 3 or not all(hints):
        raise PlaybookError(f"{raw.get('skill_id')}: needs exactly three hints")
    if not 3 <= len(method) <= 6 or not all(method) or not all(texts):
        raise PlaybookError(f"{raw.get('skill_id')}: method needs 3 to 6 steps, no empty text")
    return Playbook(str(raw["skill_id"]), int(raw["version"]), str(raw["status"]),  # type: ignore[call-overload]
                    texts[0], (hints[0], hints[1], hints[2]), method, texts[1], texts[2])


def _load_file(path: Path) -> dict[str, Playbook]:
    out: dict[str, Playbook] = {}
    for raw in json.loads(path.read_text())["playbooks"]:
        pb = _validate(raw)
        if pb.skill_id in out:
            raise PlaybookError(f"duplicate playbook {pb.skill_id}")
        out[pb.skill_id] = pb
    return out


@lru_cache
def load_exam(exam: str) -> dict[str, Playbook]:
    """The playbooks of one exam's content folder (empty when it has none)."""
    path = CONTENT / exam / "tutor" / "skill_playbooks.json"
    return _load_file(path) if path.exists() else {}


@lru_cache
def load_all() -> dict[str, Playbook]:
    """Every exam's playbooks by skill id (ids carry the exam prefix, so they never collide)."""
    out: dict[str, Playbook] = {}
    for path in sorted(CONTENT.glob("*/tutor/skill_playbooks.json")):
        for skill_id, pb in _load_file(path).items():
            if skill_id in out:
                raise PlaybookError(f"duplicate playbook {skill_id}")
            out[skill_id] = pb
    return out


def for_skill(settings: Settings, skill_id: str | None) -> Playbook | None:
    """The playbook students may see for this skill, or None."""
    pb = load_all().get(skill_id or "")
    if pb is None or (pb.status not in SERVABLE and not settings.serve_unreviewed_items):
        return None
    return pb
