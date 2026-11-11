"""Question-by-question sections (GMAT Focus) on top of the mock exam engine.

A GMAT form holds, per section, one module whose items are a pool across difficulty bands
(`forms._assemble_pool_form`). The section is run here:

- The first question is the pool item nearest the start band (`gmat_flow.START_BAND`). After each
  answer the server marks it and moves the target band one step up or down
  (`gmat_flow.next_band`); the next question is picked from the unused pool items at most one
  band further from the target than the nearest one: the question type (domain) served least so
  far wins, so a section mixes its question types (Data Sufficiency, Table Analysis and so on),
  then the nearer band, the easier one, the lower pool position. The same answers always give the
  same questions (invariant 1).
- The test taker must answer the current question before the next one is served, and cannot go
  back while answering (bookmarks are kept).
- After the last question, if time remains, the section enters Question Review & Edit: any
  question may be revisited and at most `gmat_flow.MAX_EDITS` answers changed
  (`gmat_flow.apply_edit`). Edits never change which questions were served.
- Unreached questions count as wrong when the section is scored.

The state lives in `ModuleAttempt.routing_inputs` with the policy version (invariant 3).
"""

from collections import Counter
from dataclasses import dataclass
from typing import Any

from app.modules.scoring import gmat_flow

ANSWERING, REVIEW = "answering", "review"


@dataclass(frozen=True)
class PoolItem:
    position: int
    difficulty: int
    domain: str = ""


def pick(pool: list[PoolItem], used: set[int], target: int) -> int | None:
    """Pool position of the next item for band `target` (rule in the module docstring)."""
    free = [p for p in pool if p.position not in used]
    if not free:
        return None
    nearest = min(abs(p.difficulty - target) for p in free)
    near = [p for p in free if abs(p.difficulty - target) <= nearest + 1]
    served = Counter(p.domain for p in pool if p.position in used)
    best = min(near, key=lambda p: (served[p.domain], abs(p.difficulty - target), p.difficulty,
                                    p.position))
    return best.position


def start_state(pool: list[PoolItem], questions: int) -> dict[str, Any]:
    first = pick(pool, set(), gmat_flow.START_BAND)
    if first is None:
        raise ValueError("empty pool")
    return {"policy": gmat_flow.GMAT_ROUTING_VERSION, "questions": questions,
            "served": [first], "bands": [gmat_flow.START_BAND], "results": [],
            "phase": ANSWERING, "edits_used": 0, "original": {}}


def advance(state: dict[str, Any], pool: list[PoolItem], was_correct: bool,
            answers: dict[int, str | None]) -> dict[str, Any]:
    """New state after the current question was answered (pure: returns a copy)."""
    s = {**state, "served": list(state["served"]), "bands": list(state["bands"]),
         "results": [*state["results"], was_correct]}
    if len(s["served"]) >= s["questions"]:
        s["phase"] = REVIEW
        s["original"] = {str(p): answers.get(p) for p in s["served"]}
        return s
    band = gmat_flow.next_band(s["bands"][-1], was_correct)
    nxt = pick(pool, set(s["served"]), band)
    if nxt is None:  # pool exhausted (cannot happen with a full pool): go straight to review
        s["phase"] = REVIEW
        s["original"] = {str(p): answers.get(p) for p in s["served"]}
        return s
    s["served"].append(nxt)
    s["bands"].append(band)
    return s


def current(state: dict[str, Any]) -> int | None:
    """Position the test taker must answer now (None during review)."""
    return state["served"][-1] if state["phase"] == ANSWERING else None


def edit(state: dict[str, Any], answers: dict[int, str | None], position: int,
         new_answer: str | None) -> tuple[bool, str | None, dict[str, Any]]:
    """Apply one review-phase change: (accepted, reason, new state)."""
    original = {int(k): v for k, v in state["original"].items()}
    current_answers = {p: answers.get(p) for p in original}
    res = gmat_flow.apply_edit(original, current_answers, position, new_answer,
                               state["edits_used"], state["phase"] == REVIEW)
    return res.accepted, res.reason, {**state, "edits_used": res.edits_used}
