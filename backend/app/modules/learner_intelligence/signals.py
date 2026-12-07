"""Learning-profile signals: how the pupil's work on a standard is going, read from their answers.

Every signal describes the work, never the child ("rushing on this standard", not "careless
pupil"). No ability, IQ or learning-style label exists here, and nothing from outside the work is
used: no background data, no wellbeing answers. Deterministic and versioned (`SIGNALS_VERSION`).

Pacing per standard, from the last answers on it:
- rushing: answers much faster than the pupil's own usual time, and mostly wrong
- stuck: answers much slower than usual, and mostly wrong
- slow_but_sure: slower than usual, and mostly right
- steady: anything else, or too few timed answers to tell
Help: the share of recent answers where a hint was used.

The practice kind follows from the signal: a slow-down prompt for rushing, worked steps for stuck,
a "twin" question (same skill, new item) after a recent miss, plain practice otherwise.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from statistics import median
from uuid import UUID

from app.modules.learner_intelligence.mastery import RECENT, Evidence

SIGNALS_VERSION = "signals-v1"
MIN_TIMED = 4  # timed answers needed before pacing is read
FAST = 0.5  # below half the pupil's usual time
SLOW = 1.8  # above 1.8 times the usual time
MOSTLY_WRONG = 0.5
MOSTLY_RIGHT = 0.75
HINT_HEAVY = 0.5


class Pacing(StrEnum):
    STEADY = "steady"
    RUSHING = "rushing"
    STUCK = "stuck"
    SLOW_BUT_SURE = "slow_but_sure"


class PracticeKind(StrEnum):
    PRACTICE = "practice"
    TWIN = "twin_question"
    SLOW_DOWN = "slow_down_prompt"
    WORKED_STEPS = "worked_steps"


@dataclass(frozen=True)
class Signals:
    standard_id: UUID
    pacing: Pacing
    hint_share: float | None
    last_was_wrong: bool
    practice_kind: PracticeKind
    version: str = SIGNALS_VERSION


def _pacing(recent: Sequence[Evidence], usual_ms: float | None) -> Pacing:
    timed = [e for e in recent if e.time_ms is not None]
    if usual_ms is None or usual_ms <= 0 or len(timed) < MIN_TIMED:
        return Pacing.STEADY
    fast = [e for e in timed if e.time_ms is not None and e.time_ms < FAST * usual_ms]
    slow = [e for e in timed if e.time_ms is not None and e.time_ms > SLOW * usual_ms]
    if len(fast) * 2 >= len(timed) and _wrong(fast) >= MOSTLY_WRONG:
        return Pacing.RUSHING
    if len(slow) * 2 >= len(timed):
        if _wrong(slow) >= MOSTLY_WRONG:
            return Pacing.STUCK
        if 1 - _wrong(slow) >= MOSTLY_RIGHT:
            return Pacing.SLOW_BUT_SURE
    return Pacing.STEADY


def _wrong(es: Sequence[Evidence]) -> float:
    return sum(not e.is_correct for e in es) / len(es) if es else 0.0


def read(evidence: Iterable[Evidence]) -> dict[UUID, Signals]:
    """Signals per standard. The pupil's usual time is their own median over all standards, so
    a pupil is only ever compared with themselves here."""
    es = sorted(evidence, key=lambda e: e.at)
    times = [e.time_ms for e in es if e.time_ms is not None]
    usual = float(median(times)) if len(times) >= MIN_TIMED else None
    by_std: dict[UUID, list[Evidence]] = {}
    for e in es:
        by_std.setdefault(e.standard_id, []).append(e)
    out: dict[UUID, Signals] = {}
    for sid in sorted(by_std, key=str):
        recent = by_std[sid][-RECENT:]
        pacing = _pacing(recent, usual)
        hints = sum(1 for e in recent if e.hints_used) / len(recent)
        last_wrong = not recent[-1].is_correct
        if pacing is Pacing.RUSHING:
            kind = PracticeKind.SLOW_DOWN
        elif pacing is Pacing.STUCK or hints >= HINT_HEAVY:
            kind = PracticeKind.WORKED_STEPS
        elif last_wrong:
            kind = PracticeKind.TWIN
        else:
            kind = PracticeKind.PRACTICE
        out[sid] = Signals(sid, pacing, hints, last_wrong, kind)
    return out
