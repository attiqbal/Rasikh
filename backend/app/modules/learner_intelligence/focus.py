"""weekly-focus-v1: each pupil's focus standards for the week, with reasons. Deterministic,
versioned, and logged in full (candidates, scores, seed, picks) so the pilot can test it.

(The plan doc calls this rule `focus-v1`; WS4 had already used that name for its after-check
suggestion in `learning_loop.planning`, so this weekly rule is `weekly-focus-v1`.)

Each candidate standard is scored on:
- gap: how far below secure the pupil's study estimate is (an early estimate counts half), and
  a full gap if the pupil's latest check put it below the minimum standard;
- readiness: a standard whose prerequisite is not yet secure is not ready; its weakest
  prerequisite takes its place, with the reason "it unlocks <standard>";
- importance: the standard's weight in the grade and how many later standards depend on it;
- memory: a secure standard not practised for a few weeks comes back as review.

Red-team fix: the week's picks are drawn at random from the top five candidates, with a seed
derived from the pupil, the week and the method, and every draw is logged. Two pupils with the
same profile can get different picks, so the pilot can compare chosen and not-chosen standards
fairly. The same pupil and week always give the same draw.

Rasikh suggests; the teacher decides. A teacher-set focus is never replaced (learning_loop).
"""

import hashlib
import random
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from app.modules.learner_intelligence.mastery import Mastery
from app.modules.learner_intelligence.signals import PracticeKind, Signals
from app.modules.learning_loop.bands import BandProfile

METHOD_VERSION = "weekly-focus-v1"
TOP = 5  # draw from this many best candidates
W_GAP, W_IMPORTANCE, W_MEMORY = 0.5, 0.25, 0.25
DEFAULT_WEIGHT = 0.5  # a standard with no weight yet
MAX_DEPENDENTS = 5


@dataclass(frozen=True)
class Candidate:
    standard_id: UUID
    reason: str  # below_minimum, not_yet_secure, prerequisite, review
    score: float
    gap: float
    importance: float
    memory: float
    unlocks: tuple[UUID, ...] = ()
    # Why, in numbers a pupil and parent can read: "3 of your last 10 right; it unlocks 3.4".
    explain: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Pick:
    standard_id: UUID
    reason: str
    practice_kind: PracticeKind
    explain: dict[str, object]


@dataclass(frozen=True)
class Draw:
    method_version: str
    seed: int
    candidates: tuple[Candidate, ...]  # all scored candidates, best first
    picks: tuple[Pick, ...]  # best first


def seed_for(pupil_id: UUID, week_start: date, method: str = METHOD_VERSION) -> int:
    digest = hashlib.sha256(f"{pupil_id}|{week_start.isoformat()}|{method}".encode()).digest()
    return int.from_bytes(digest[:8], "big") >> 1  # fits a signed 64-bit column


def _importance(sid: UUID, weights: Mapping[UUID, float | None],
                dependents: Mapping[UUID, int]) -> float:
    w = weights.get(sid)
    w = DEFAULT_WEIGHT if w is None else w
    return round(0.6 * w + 0.4 * min(dependents.get(sid, 0), MAX_DEPENDENTS) / MAX_DEPENDENTS, 4)


def _gap(m: Mastery, profile: BandProfile, below_minimum: bool) -> float:
    if below_minimum:
        return 1.0
    if m.band is None or m.secure:
        return 0.0
    secure_band = profile.focus_from_band - 1
    g = max(0.0, min(1.0, (m.band - secure_band) / (profile.bands - secure_band)))
    return round(g / 2 if m.early else g, 4)


def candidates(mastery: Mapping[UUID, Mastery], profile: BandProfile, *,
               below_minimum: Collection[UUID] = (),
               prerequisites: Mapping[UUID, Sequence[UUID]] | None = None,
               weights: Mapping[UUID, float | None] | None = None,
               dependents: Mapping[UUID, int] | None = None) -> list[Candidate]:
    """Score every standard that needs work or review, best first (ties by standard id)."""
    prerequisites, weights, dependents = prerequisites or {}, weights or {}, dependents or {}
    raw: dict[UUID, Candidate] = {}
    below = set(below_minimum)
    for sid in sorted(set(mastery) | below, key=str):
        m = mastery.get(sid)
        gap = 1.0 if sid in below else (_gap(m, profile, False) if m else 0.0)
        memory = 1.0 if m is not None and m.review_due else 0.0
        if gap == 0 and memory == 0:
            continue
        imp = _importance(sid, weights, dependents)
        reason = ("below_minimum" if sid in below else "review" if gap == 0
                  else "not_yet_secure")
        explain: dict[str, object] = {"reason": reason}
        if m is not None:
            explain |= {"correct": m.correct, "of": m.n, "early": m.early, "band": m.band}
        raw[sid] = Candidate(sid, reason, _score(gap, imp, memory), gap, imp, memory,
                             explain=explain)
    # Readiness: a standard whose prerequisite is known and not secure waits for it.
    out: dict[UUID, Candidate] = {}
    for c in raw.values():
        blocking = [p for p in prerequisites.get(c.standard_id, ())
                    if p in mastery and not mastery[p].secure]
        if not blocking or c.reason == "review":
            out[c.standard_id] = _keep_best(out.get(c.standard_id), c)
            continue
        pre = min(blocking, key=lambda p: (mastery[p].share or 0.0, str(p)))
        pm = mastery[pre]
        prev = out.get(pre) or raw.get(pre)
        unlocks = tuple(sorted({*(prev.unlocks if prev else ()), c.standard_id}, key=str))
        imp = _importance(pre, weights, dependents)
        gap = max(c.gap, prev.gap if prev else 0.0)
        out[pre] = Candidate(pre, "prerequisite", _score(gap, imp, 0.0), gap, imp, 0.0, unlocks,
                             {"reason": "prerequisite", "correct": pm.correct, "of": pm.n,
                              "early": pm.early, "band": pm.band,
                              "unlocks": [str(u) for u in unlocks]})
    return sorted(out.values(), key=lambda c: (-c.score, str(c.standard_id)))


def _score(gap: float, importance: float, memory: float) -> float:
    return round(W_GAP * gap + W_IMPORTANCE * importance + W_MEMORY * memory, 4)


def _keep_best(old: Candidate | None, new: Candidate) -> Candidate:
    if old is None or new.score > old.score:
        return new
    return old


def draw(pupil_id: UUID, week_start: date, scored: Sequence[Candidate], count: int,
         signals: Mapping[UUID, Signals] | None = None) -> Draw:
    """Pick `count` of the top five candidates at random (seeded), listed best first."""
    seed = seed_for(pupil_id, week_start)
    top = list(scored[:TOP])
    # A seeded, logged draw for a fair pilot comparison, not security.
    chosen = top if len(top) <= count else random.Random(seed).sample(top, count)  # noqa: S311
    chosen.sort(key=lambda c: (-c.score, str(c.standard_id)))
    signals = signals or {}
    picks = []
    for c in chosen:
        s = signals.get(c.standard_id)
        kind = PracticeKind.PRACTICE if c.reason == "review" or s is None else s.practice_kind
        picks.append(Pick(c.standard_id, c.reason, kind, c.explain))
    return Draw(METHOD_VERSION, seed, tuple(scored), tuple(picks))
