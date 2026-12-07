"""Fluency scoring, method `fluency-v1`. Pure, deterministic code (invariant 1); the method key is
stored on every reading (invariant 3).

The minute is timed by the server (invariant 5): it starts when the teacher presses start and
ends at the time limit, or earlier when the teacher presses "finished" because the pupil read
the last item. Marking follows the usual one-minute oral reading routine:

- items are read in order; `attempted` is how many the pupil reached (the last item attempted,
  counted from 1);
- each misread, skipped or teacher-supplied item is an error; a self-correction is correct;
- discontinue rule: if every one of the first `discontinue_after` items is an error, the probe
  stops and scores zero, so a pupil who cannot yet read is not kept reading for a minute;
- correct per minute = correct x 60 / seconds; accuracy = correct / attempted.

Comprehension questions (passages only) are asked only about the part the pupil read.
"""

from dataclasses import dataclass

METHOD = "fluency-v1"
MIN_SECONDS = 5.0  # a shorter reading is a mis-press, not a result
DISCONTINUE_AFTER = 10


class ScoringRefused(ValueError):
    pass


@dataclass(frozen=True)
class Marking:
    n_items: int
    attempted: int
    errors: frozenset[int]  # 0-based item positions
    seconds: float
    time_limit_s: int


@dataclass(frozen=True)
class Score:
    method: str
    attempted: int
    correct: int
    errors: int
    seconds: float
    per_minute: float
    accuracy: float | None
    discontinued: bool


def score(m: Marking, discontinue_after: int = DISCONTINUE_AFTER) -> Score:
    if not 0 <= m.attempted <= m.n_items:
        raise ScoringRefused("the last item attempted must be within the probe")
    if any(not 0 <= e < m.attempted for e in m.errors):
        raise ScoringRefused("errors can only be marked on items the pupil reached")
    if m.seconds < MIN_SECONDS:
        raise ScoringRefused("the reading was shorter than 5 seconds; start it again")
    seconds = min(float(m.seconds), float(m.time_limit_s))
    first = min(discontinue_after, m.n_items)
    discontinued = m.attempted >= first > 0 and all(i in m.errors for i in range(first))
    if discontinued or m.attempted == 0:
        return Score(METHOD, m.attempted, 0, len(m.errors), seconds, 0.0,
                     0.0 if m.attempted else None, discontinued)
    correct = m.attempted - len(m.errors)
    return Score(METHOD, m.attempted, correct, len(m.errors), seconds,
                 round(correct * 60 / seconds, 1), round(correct / m.attempted, 3), False)


def questions_to_ask(after_items: list[int], attempted: int) -> list[int]:
    """Indexes of the comprehension questions the pupil read far enough to answer."""
    return [i for i, after in enumerate(after_items) if after <= attempted]


def comprehension(asked: list[int], right: frozenset[int]) -> tuple[int, int]:
    """(right, asked) over the questions that could be asked."""
    if not right <= set(asked):
        raise ScoringRefused("only asked questions can be marked right")
    return len(right), len(asked)
