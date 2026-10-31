"""Flashcard schedule, `leitner-v1` (pure, deterministic, so every due date is reproducible).

Five boxes. A card the student recalls moves up one box and waits longer; one they miss goes back
to box 1 and is due again straight away. Which box a card is in is the only state.
"""

from datetime import datetime, timedelta

SCHEDULE_VERSION = "leitner-v1"
BOX_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 21}
TOP_BOX = 5


def next_state(box: int, recalled: bool, now: datetime) -> tuple[int, datetime]:
    """The new box and due time after a review."""
    new_box = min(box + 1, TOP_BOX) if recalled else 1
    return new_box, now + timedelta(days=BOX_DAYS[new_box])
