"""Deck schedule, `spaced-v1` (pure and deterministic, so every due date can be reproduced).

The student rates each card after seeing the answer: again, hard, good or easy. A card's state is
its interval (days until it is due again) and its ease (how fast the interval grows). "Again"
brings the card back in ten minutes and makes it grow more slowly; "easy" pushes it further out
and makes it grow faster. This is a study aid: it never reaches scoring.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

SCHEDULE_VERSION = "spaced-v1"
RATINGS = ("again", "hard", "good", "easy")
START_EASE = 2.5
MIN_EASE, MAX_EASE = 1.3, 3.0
MAX_DAYS = 180.0
AGAIN_WAIT = timedelta(minutes=10)
MASTERED_DAYS = 21.0  # a card due three weeks or more out counts as mastered
FIRST_DAYS = {"hard": 1.0, "good": 1.0, "easy": 4.0}
EASE_STEP = {"again": -0.2, "hard": -0.15, "good": 0.0, "easy": 0.15}


@dataclass(frozen=True)
class CardSchedule:
    interval_days: float  # 0 = still being learned (due again within the session)
    ease: float


NEW = CardSchedule(0.0, START_EASE)


def next_state(state: CardSchedule, rating: str, now: datetime) -> tuple[CardSchedule, datetime]:
    """The new state and due time after one rating."""
    if rating not in RATINGS:
        raise ValueError(rating)
    ease = round(min(MAX_EASE, max(MIN_EASE, state.ease + EASE_STEP[rating])), 2)
    if rating == "again":
        return CardSchedule(0.0, ease), now + AGAIN_WAIT
    if state.interval_days <= 0:
        days = FIRST_DAYS[rating]
    elif rating == "hard":
        days = max(1.0, state.interval_days * 1.2)
    elif rating == "good":
        days = state.interval_days * ease
    else:
        days = state.interval_days * ease * 1.3
    days = round(min(MAX_DAYS, days), 1)
    return CardSchedule(days, ease), now + timedelta(days=days)


def preview(state: CardSchedule, now: datetime) -> dict[str, str]:
    """What each button would do, as short labels ("10 min", "1 d", "2 wk")."""
    return {r: label(next_state(state, r, now)[1] - now) for r in RATINGS}


def label(wait: timedelta) -> str:
    minutes = wait.total_seconds() / 60
    if minutes < 60:
        return f"{round(minutes)} min"
    days = minutes / 1440
    if days < 1:
        return f"{round(minutes / 60)} h"
    if days < 14:
        return f"{round(days)} d"
    if days < 60:
        return f"{round(days / 7)} wk"
    return f"{round(days / 30)} mo"


def stage(state: CardSchedule | None) -> str:
    """new (never studied), learning, or mastered."""
    if state is None:
        return "new"
    return "mastered" if state.interval_days >= MASTERED_DAYS else "learning"
