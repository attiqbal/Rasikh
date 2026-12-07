"""calibration-v1: how well a pupil's own "sure / think / guess" matches their results.

Metacognitive monitoring (EEF: plan, monitor, evaluate). The learning loop already asks pupils
how sure they are when they answer a practice question (`loop.ask_confidence`). This turns their
recent answers into one gentle message for the pupil. It is a study aid: never a score, never
reported, never compared with other pupils, never shown to parents.

Rules (v1):
- Practice answers with a confidence mark from the last LOOKBACK_DAYS; rapid guesses left out.
- Fewer than `min_answers` marked answers: "not_enough".
- At least LEVEL_MIN "sure" answers and fewer than SURE_LOW of them right: "check_sure".
- Else at least LEVEL_MIN "guess" answers and at least GUESS_HIGH of them right: "trust_yourself".
- Else at least LEVEL_MIN "sure" answers and at least SURE_HIGH right: "well_matched".
- Else "keep_noticing".
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

METHOD_VERSION = "calibration-v1"
LOOKBACK_DAYS = 60
LEVEL_MIN = 5
SURE_LOW = 0.6
SURE_HIGH = 0.8
GUESS_HIGH = 0.7
LEVELS = ("sure", "think", "guess")


class Marked(Protocol):
    @property
    def is_correct(self) -> bool: ...
    @property
    def at(self) -> datetime: ...
    @property
    def tier(self) -> str: ...
    @property
    def rapid_guess(self) -> bool: ...
    @property
    def confidence(self) -> str | None: ...


@dataclass(frozen=True)
class Calibration:
    message: str
    counts: dict[str, tuple[int, int]]  # level -> (answers, right)
    total: int
    method_version: str = METHOD_VERSION

    def params(self) -> dict[str, int]:
        s, g = self.counts["sure"], self.counts["guess"]
        return {"sure_n": s[0], "sure_correct": s[1], "guess_n": g[0], "guess_correct": g[1]}


def calibrate(rows: Iterable[Marked], now: datetime, min_answers: int) -> Calibration:
    since = now - timedelta(days=LOOKBACK_DAYS)
    counts = {lvl: [0, 0] for lvl in LEVELS}
    for r in rows:
        if (r.tier != "practice" or r.rapid_guess or r.confidence not in counts
                or not since <= r.at <= now):
            continue
        c = counts[r.confidence]
        c[0] += 1
        c[1] += int(r.is_correct)
    total = sum(n for n, _ in counts.values())
    frozen = {k: (v[0], v[1]) for k, v in counts.items()}
    sure_n, sure_ok = frozen["sure"]
    guess_n, guess_ok = frozen["guess"]
    if total < min_answers:
        msg = "not_enough"
    elif sure_n >= LEVEL_MIN and sure_ok / sure_n < SURE_LOW:
        msg = "check_sure"
    elif guess_n >= LEVEL_MIN and guess_ok / guess_n >= GUESS_HIGH:
        msg = "trust_yourself"
    elif sure_n >= LEVEL_MIN and sure_ok / sure_n >= SURE_HIGH:
        msg = "well_matched"
    else:
        msg = "keep_noticing"
    return Calibration(msg, frozen, total)
