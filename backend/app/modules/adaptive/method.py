"""adaptive-pick-v1: order a standard's practice items for one pupil.

The target difficulty (1-7, the question bank's scale) starts at START and walks a two-up,
one-down staircase over the pupil's last HISTORY practice answers on the standard, oldest first.
Items are then ordered: not yet seen before seen, nearest the target first, and on a tie the
slightly easier item first (a pupil who is struggling meets success before challenge). Items
without a difficulty are treated as sitting on the target.
"""

from collections.abc import Hashable, Sequence
from dataclasses import dataclass

METHOD = "adaptive-pick-v1"
# Re-choosing the questions not yet answered after each practice answer, with the same staircase
# over history that now includes this session (the learning loop's `_replan_practice`).
LIVE_METHOD = "adaptive-live-v1"
START = 3
LOWEST, HIGHEST = 1, 7
HISTORY = 12  # only recent answers steer the staircase

@dataclass(frozen=True)
class Past:
    difficulty: int | None
    correct: bool


def target_difficulty(history: Sequence[Past], start: int = START) -> int:
    """Two right in a row: one step harder. One wrong: one step easier."""
    t = max(LOWEST, min(HIGHEST, start))
    streak = 0
    for p in history[-HISTORY:]:
        if p.correct:
            streak += 1
            if streak == 2:
                t, streak = min(HIGHEST, t + 1), 0
        else:
            t, streak = max(LOWEST, t - 1), 0
    return t


def order_items[K: Hashable](items: Sequence[tuple[K, int | None]], target: int,
                            seen: set[K] | frozenset[K] = frozenset()) -> list[K]:
    """Item ids in the order to offer them (stable for equal keys)."""
    def key(pos_item: tuple[int, tuple[K, int | None]]) -> tuple[int, int, int, int]:
        pos, (item, difficulty) = pos_item
        d = target if difficulty is None else difficulty
        return (int(item in seen), abs(d - target), int(d > target), pos)

    return [item for _, (item, _) in sorted(enumerate(items), key=key)]
