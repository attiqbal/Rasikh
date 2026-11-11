"""GMAT Focus flow rules (pure, deterministic; invariant 1). Examutor's own labelled policy.

GMAC does not publish its selection algorithm, so Examutor uses a transparent one and stores its
version on every result (invariant 3):

`gmat-route-v1` (v0 was never served to a learner): a section starts at the middle difficulty
band (4 on the 1-7 scale). After each scored answer the next question's band moves one step up if
the answer was right and one step down if it was wrong, within bands 1 to 7. The same inputs
always give the same next band, so a result can be explained from the stored answers. Which
question of the band is served is decided in `assessment/adaptive.py` (content balance by
question type, then nearness).

Question Review & Edit (GMAC exam-structure page): inside a section, after the last answer and
only if time remains, a student may review any question and change up to three answers.
`apply_edit` enforces that count; the server clock decides whether time remains.
"""

from collections.abc import Sequence
from dataclasses import dataclass

GMAT_ROUTING_VERSION = "gmat-route-v1"
START_BAND = 4
MIN_BAND, MAX_BAND = 1, 7
MAX_EDITS = 3
SECTION_ORDERS = (
    ("quantitative_reasoning", "verbal_reasoning", "data_insights"),
    ("quantitative_reasoning", "data_insights", "verbal_reasoning"),
    ("verbal_reasoning", "quantitative_reasoning", "data_insights"),
    ("verbal_reasoning", "data_insights", "quantitative_reasoning"),
    ("data_insights", "quantitative_reasoning", "verbal_reasoning"),
    ("data_insights", "verbal_reasoning", "quantitative_reasoning"),
)


def next_band(current: int, was_correct: bool) -> int:
    """Difficulty band of the next question."""
    return max(MIN_BAND, min(MAX_BAND, current + (1 if was_correct else -1)))


def band_path(correct_flags: Sequence[bool]) -> list[int]:
    """Bands served for a run of answers: the first is START_BAND, then one per earlier answer."""
    bands = [START_BAND]
    for ok in correct_flags[:-1]:
        bands.append(next_band(bands[-1], ok))
    return bands


def valid_order(order: Sequence[str]) -> bool:
    """A section order the test taker may choose: each section exactly once."""
    return tuple(order) in SECTION_ORDERS


@dataclass(frozen=True)
class EditResult:
    answers: dict[int, str | None]
    edits_used: int
    accepted: bool
    reason: str | None = None


def apply_edit(original: dict[int, str | None], current: dict[int, str | None],
               position: int, new_answer: str | None, edits_used: int, review_open: bool
               ) -> EditResult:
    """Change one answer during Question Review & Edit.

    Changing a question back to its first answer gives the edit back only if that question was
    already edited; a question counts once however often it is changed. Answers can only be
    changed while the review is open.
    """
    if not review_open:
        return EditResult(current, edits_used, False, "review_closed")
    if position not in original:
        return EditResult(current, edits_used, False, "unknown_question")
    already_edited = current[position] != original[position]
    changes = new_answer != current[position]
    if not changes:
        return EditResult(current, edits_used, True)
    would_be_edited = new_answer != original[position]
    used = edits_used
    if would_be_edited and not already_edited:
        used += 1
    elif not would_be_edited and already_edited:
        used -= 1
    if used > MAX_EDITS:
        return EditResult(current, edits_used, False, "edit_limit")
    return EditResult({**current, position: new_answer}, used, True)
