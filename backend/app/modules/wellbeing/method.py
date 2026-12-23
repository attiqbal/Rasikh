"""The questions and the one rule about answers, as plain code (invariant 3: versioned).

Every answer is 1 (fine), 2 (in between) or 3 (hard). Nothing is added up: the only thing worked
out is which answers are a reason for an adult to look in on the pupil.
"""

from collections.abc import Mapping
from datetime import date, timedelta

METHOD_VERSION = "checkin-v1"
QUESTIONS = ("belonging", "worry", "sleep")
FINE, BETWEEN, HARD = 1, 2, 3


def reasons(answers: Mapping[str, int | None], wants_talk: bool) -> list[str]:
    """Why an adult might look in: the pupil asked, or gave the hardest answer to a question."""
    return (["asked"] if wants_talk else []) + [q for q in QUESTIONS if answers.get(q) == HARD]


def week_of(day: date) -> date:
    """The Sunday the school week starts on."""
    return day - timedelta(days=(day.weekday() + 1) % 7)


def is_due(last_week: date | None, today: date, every_weeks: int) -> bool:
    return last_week is None or week_of(today) - last_week >= timedelta(weeks=every_weeks)
