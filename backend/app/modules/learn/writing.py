"""Essay prompts for a course's writing task (the GRE's Analyze an Issue).

Prompts live in `content/<exam>/writing/issue_prompts.json`, original to Examutor and reviewed like
any other content: a prompt is shown only once its status is `approved` (or, in a private test with
`serve_unreviewed_items`, labelled as unreviewed). The student's essay is never sent to the
server: the page times it and shows a self-check list, so there is no essay data to keep, and no
mark is given (invariant 1: nothing here is scored).
"""

import json
from functools import lru_cache
from typing import Any

from app.config import Settings
from app.modules.curriculum import exams

SERVABLE = ("approved", "published")
# What a reader looks for, as a self-check after writing. Not a score.
SELF_CHECK = (
    "My first paragraph ends with a clear position of my own, not a restatement of the claim.",
    "I did exactly what the instruction asked (for example, discussed the strongest objection).",
    "Each body paragraph gives one reason as a claim someone could disagree with.",
    "Each reason has a specific example, not a general statement.",
    "After each example I explained how it supports the claim.",
    "I raised one serious counterpoint and answered it.",
    "I left time to proofread, and fixed missing words and run-on sentences.",
)


@lru_cache(maxsize=8)
def _raw(exam: str) -> dict[str, Any] | None:
    path = exams.content_dir(exam) / "writing" / "issue_prompts.json"
    if not path.is_file():
        return None
    data: dict[str, Any] = json.loads(path.read_text())
    return data


def task(settings: Settings, exam: str) -> dict[str, Any] | None:
    """The writing task of a course with its prompts, or None if the course has none."""
    raw = _raw(exam)
    if raw is None:
        return None
    prompts = [
        {"prompt_id": p["prompt_id"], "skill_id": p["skill_id"], "claim": p["claim"],
         "instruction": p["instruction"], "unreviewed": p["status"] not in SERVABLE}
        for p in raw["prompts"]
        if p["status"] in SERVABLE or settings.serve_unreviewed_items]
    return {"exam": exam, "task": raw["task"], "minutes": int(raw["minutes"]),
            "spec": raw["spec"], "prompts": prompts, "self_check": list(SELF_CHECK)}
