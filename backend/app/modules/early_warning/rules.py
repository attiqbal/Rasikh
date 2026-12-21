"""Early-warning rules, versioned (invariant 3). Pure functions of learning signals only.

The inputs deliberately hold nothing about who the pupil is (no gender, nationality, language
at home, needs or wellbeing answers), so a flag can only ever come from what happened in their
learning (MCIT AI principles: fairness; tests check the inputs stay that way). A flag is a
prompt for a teacher to look and talk, never a label, a score or a rank: it lists the reasons in
plain numbers and asks for a human follow-up.

ew-v2 (21 Dec 2026):
- missed_work: at least 3 tasks were due in the last 14 days and at least half were missed
  (and at least 2);
- falling_checkins: on the last supervised check-ins the band fell twice in a row, or the
  latest is 2 or more bands below the better of the two before it. Bands are numbered as in
  WS4: band 1 is the most secure, so a fall is a rising band number;
- no_practice (supporting reason only, never a flag on its own): no practice in 28 days.

ew-v1 read bands the other way round (higher is better). It never ran on real signals (no
signal source was wired before ew-v2), so no ew-v1 flag exists to re-read.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

RULES_VERSION = "ew-v2"


@dataclass(frozen=True)
class PupilSignals:
    pupil_id: UUID
    tasks_due_14d: int
    tasks_missed_14d: int
    checkin_bands: tuple[int, ...]  # last supervised check-in bands (1 = most secure), oldest first
    practice_days_28d: int


def reasons(s: PupilSignals) -> list[dict[str, Any]]:
    """The reasons this pupil is flagged (empty when not flagged)."""
    out: list[dict[str, Any]] = []
    due, missed = s.tasks_due_14d, s.tasks_missed_14d
    if due >= 3 and missed >= 2 and missed * 2 >= due:
        out.append({"code": "missed_work", "missed": missed, "due": due, "days": 14})
    b = s.checkin_bands[-3:]
    if len(b) == 3 and (b[0] < b[1] < b[2] or b[2] - min(b[0], b[1]) >= 2):
        out.append({"code": "falling_checkins", "bands": list(b)})
    elif len(b) == 2 and b[1] - b[0] >= 2:
        out.append({"code": "falling_checkins", "bands": list(b)})
    if out and s.practice_days_28d == 0:
        out.append({"code": "no_practice", "days": 28})
    return out
