"""Class pulse (B9 signature feature): during a lesson, which misconceptions are showing up in the
class's answers, so the teacher can reteach now rather than after marking.

Deterministic counting, no AI: for each question, how many answered, how many were wrong, the
most common wrong answer and the misconception it is known for (from the item's distractor
rationale or trap library, through `MisconceptionLabels`), and which pupils gave it, so the
teacher can pull a small group. Shown to the class's staff only, live, and not stored.

Answers come through `AnswerFeed` (B3 check-everyone answers and WS4 practice answers); until
those adapters are added at merge, `NoAnswers` gives nothing.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

PULSE_VERSION = "pulse-v1"
MIN_ANSWERS = 3  # fewer answers than this: show counts only, no "reteach" suggestion
RETEACH_SHARE = 0.4  # this share or more wrong: suggest reteaching the question's idea


@dataclass(frozen=True)
class LiveAnswer:
    pupil_id: UUID
    question_ref: str  # the item version id or a lesson check's id
    order: int  # position in the lesson or task
    answer: str
    correct: bool


class AnswerFeed(Protocol):
    def answers(self, class_id: UUID, source_ref: UUID, since: datetime
                ) -> Sequence[LiveAnswer]: ...


class MisconceptionLabels(Protocol):
    def label(self, question_ref: str, answer: str, language: str) -> str | None: ...


class NoAnswers:
    def answers(self, class_id: UUID, source_ref: UUID, since: datetime
                ) -> Sequence[LiveAnswer]:
        return []


class NoLabels:
    def label(self, question_ref: str, answer: str, language: str) -> str | None:
        return None


def pulse(answers: Sequence[LiveAnswer], labels: MisconceptionLabels,
          language: str) -> dict[str, Any]:
    """Each pupil's latest answer per question counts once."""
    latest: dict[tuple[str, UUID], LiveAnswer] = {}
    for a in answers:
        latest[(a.question_ref, a.pupil_id)] = a
    by_q: dict[str, list[LiveAnswer]] = {}
    order: dict[str, int] = {}
    for (q, _), a in latest.items():
        by_q.setdefault(q, []).append(a)
        order[q] = a.order
    out = []
    for q in sorted(by_q, key=lambda x: (order[x], x)):
        rows = by_q[q]
        wrong = [a for a in rows if not a.correct]
        common = Counter(a.answer for a in wrong).most_common(1)
        top = None
        if common:
            ans, n = common[0]
            top = {"answer": ans, "count": n, "label": labels.label(q, ans, language),
                   "pupil_ids": sorted(str(a.pupil_id) for a in wrong if a.answer == ans)}
        share = len(wrong) / len(rows) if rows else 0.0
        out.append({"question_ref": q, "order": order[q], "answered": len(rows),
                    "wrong": len(wrong), "top_wrong": top,
                    "reteach": len(rows) >= MIN_ANSWERS and share >= RETEACH_SHARE})
    return {"version": PULSE_VERSION, "questions": out,
            "reteach_count": sum(1 for x in out if x["reteach"])}
