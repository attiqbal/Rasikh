"""Evidence tiers (red-team C1, ADR 0003). Not a setting: "practice_as_evidence" is a never-setting.

- PRACTICE: practice and anything unsupervised. Helps the pupil and teacher plan; never reported.
- SCHOOL_CHECK: a supervised window the school created. The school's own evidence (WS5 reports),
  never national figures.
- NATIONAL_CHECK: a supervised window an authority pushed and locked. The only source of national
  and regional aggregates (WS10), and only as aggregates.

A result is reportable only when its tier is a check AND every input is official: the band
profile, the form (its items and their standard links). Placeholder data is never reported.
"""

from enum import StrEnum

from app.modules.standards.provenance import Provenance
from app.modules.tenancy.scopes import Level


class Tier(StrEnum):
    PRACTICE = "practice"
    SCHOOL_CHECK = "school_check"
    NATIONAL_CHECK = "national_check"


REPORTED_TIERS = frozenset({Tier.SCHOOL_CHECK, Tier.NATIONAL_CHECK})


class PracticeIsNotEvidence(ValueError):
    pass


def tier_for(*, in_window: bool, supervised: bool, scope_level: Level | None,
             locked: bool) -> Tier:
    """The tier of a sitting. `scope_level` is the level that created the window."""
    if not in_window or not supervised:
        return Tier.PRACTICE
    if scope_level is not None and scope_level.is_authority and locked:
        return Tier.NATIONAL_CHECK
    return Tier.SCHOOL_CHECK


def reportable(tier: Tier, *provenances: Provenance) -> bool:
    return tier in REPORTED_TIERS and all(p is Provenance.OFFICIAL for p in provenances)


def require_reported(tier: Tier, what: str) -> None:
    """Call before any result feeds a report, export or aggregate."""
    if tier not in REPORTED_TIERS:
        raise PracticeIsNotEvidence(f"{what} comes from {tier.value}; practice is never evidence")


def require_national(tier: Tier, what: str) -> None:
    """Call before any result feeds a national or regional figure."""
    if tier is not Tier.NATIONAL_CHECK:
        raise PracticeIsNotEvidence(
            f"{what} comes from {tier.value}; national figures need a locked, supervised check-in")
