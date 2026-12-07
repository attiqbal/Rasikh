"""Assessment windows: when a check can be sat, by whom, and under which rules.

A window is created at one level (nation, region or school) and applies to every class below it
in the given subject and grade. An authority (nation or region) may push a window and lock it:
schools below then cannot move, shorten or delete it, and only locked, supervised authority
windows produce national evidence (evidence.py). Server time is the only clock (invariant 5).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.modules.learning_loop.bands import PROFILES
from app.modules.tenancy.scopes import Level

MAX_WINDOW = timedelta(days=42)
MIN_WINDOW = timedelta(minutes=30)
WINDOW_LEVELS = frozenset({Level.NATION, Level.REGION, Level.SCHOOL})


class WindowKind(StrEnum):
    DIAGNOSTIC = "diagnostic"  # start of a period: check against the minimum and grade standards
    RECHECK = "recheck"  # short re-check for pupils still below the minimum
    CHECK_IN = "check_in"  # a periodic check an authority runs across schools


class WindowRefused(ValueError):
    pass


@dataclass(frozen=True)
class WindowRules:
    kind: WindowKind
    scope_level: Level
    opens_at: datetime
    closes_at: datetime
    supervised: bool
    locked: bool
    measurement_profile: str


def check_new(w: WindowRules) -> None:
    if w.scope_level not in WINDOW_LEVELS:
        raise WindowRefused(f"windows are created at nation, region or school level, not "
                            f"{w.scope_level.name}")
    if w.opens_at.tzinfo is None or w.closes_at.tzinfo is None:
        raise WindowRefused("window times must carry a time zone")
    span = w.closes_at - w.opens_at
    if span < MIN_WINDOW or span > MAX_WINDOW:
        raise WindowRefused("a window is open for between 30 minutes and 6 weeks")
    if w.measurement_profile not in PROFILES:
        raise WindowRefused(f"{w.measurement_profile} is not an approved measurement profile")
    if w.kind is WindowKind.CHECK_IN and not w.scope_level.is_authority:
        raise WindowRefused("check-ins are pushed by an authority")
    if w.locked and not w.scope_level.is_authority:
        raise WindowRefused("only an authority can lock a window for the schools below it")


def check_edit(w: WindowRules, actor_level: Level, now: datetime) -> None:
    """May someone acting at `actor_level` change or delete this window?"""
    if actor_level > w.scope_level and w.locked:
        raise WindowRefused("this window is locked by the authority that pushed it")
    if actor_level > w.scope_level:
        raise WindowRefused("a window is changed at the level that created it")
    if now >= w.opens_at:
        raise WindowRefused("a window cannot be changed once it has opened")


def is_open(w: WindowRules, now: datetime) -> bool:
    return w.opens_at <= now < w.closes_at
