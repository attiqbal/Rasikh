"""Spaced review of flashcards: Leitner boxes, deterministic (no AI).

A card the pupil knew moves up one box and comes back later; a card they did not know goes back
to box 1 and comes back tomorrow. Gaps in days by box: 1, 2, 4, 8, 16. Spacing and retrieval
practice are among the strongest study habits we know of (Dunlosky et al. 2013; Rosenshine's
principle of weekly and monthly review). The pupil rates themself: nothing here is a mark.
"""

from dataclasses import dataclass
from datetime import date, timedelta

METHOD_VERSION = "leitner-v1"
GAPS = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16}
RESULTS = ("knew", "again")


@dataclass(frozen=True)
class CardState:
    box: int
    due_on: date
    reviews: int
    lapses: int


def first(today: date) -> CardState:
    """A card the pupil has not met yet: due today, box 1."""
    return CardState(1, today, 0, 0)


def step(state: CardState, result: str, today: date) -> CardState:
    if result not in RESULTS:
        raise ValueError("result must be knew or again")
    if result == "knew":
        box = min(state.box + 1, 5)
        return CardState(box, today + timedelta(days=GAPS[box]), state.reviews + 1, state.lapses)
    return CardState(1, today + timedelta(days=GAPS[1]), state.reviews + 1, state.lapses + 1)
