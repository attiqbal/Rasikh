"""School-year calendars: semesters or terms, set at nation, region or school level.

The lowest level that sets a calendar for a year wins, unless a higher level has locked its own:
then every school below follows it. Qatar's state schools run two semesters, many private schools
three terms; neither is hard-coded (Atif, 6 Dec: policy choices are settings). Assessment windows
(WS4) and period-end snapshots (WS5) read their periods from here.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.policy.store import ScopeChain
from app.modules.schools.models import Calendar, Term
from app.modules.tenancy.scopes import Level

STRUCTURES = {"two_semesters": (2, 2), "three_terms": (3, 3), "custom": (1, 6)}
YEAR_RE = re.compile(r"^(\d{4})-(\d{4})$")


class CalendarError(ValueError):
    pass


class CalendarLocked(CalendarError):
    pass


@dataclass(frozen=True)
class TermIn:
    name: str
    starts_on: date
    ends_on: date
    name_ar: str | None = None


@dataclass(frozen=True)
class TermOut:
    seq: int
    name: str
    name_ar: str | None
    starts_on: date
    ends_on: date


@dataclass(frozen=True)
class EffectiveCalendar:
    academic_year: str
    structure: str
    source: Level  # which level's calendar applies
    locked_at: Level | None
    terms: tuple[TermOut, ...]

    def term_on(self, day: date) -> TermOut | None:
        return next((t for t in self.terms if t.starts_on <= day <= t.ends_on), None)


def year_bounds(academic_year: str) -> tuple[date, date]:
    m = YEAR_RE.match(academic_year)
    if not m or int(m.group(2)) != int(m.group(1)) + 1:
        raise CalendarError("The school year looks like 2026-2027.")
    first = int(m.group(1))
    return date(first, 7, 1), date(first + 1, 8, 31)


def validate(academic_year: str, structure: str, terms: Sequence[TermIn]) -> None:
    if structure not in STRUCTURES:
        raise CalendarError(f"Choose one of {', '.join(STRUCTURES)}.")
    lo, hi = STRUCTURES[structure]
    if not lo <= len(terms) <= hi:
        raise CalendarError(f"{structure} needs {lo if lo == hi else f'{lo} to {hi}'} periods.")
    start, end = year_bounds(academic_year)
    prev: date | None = None
    for t in terms:
        if not t.name.strip():
            raise CalendarError("Every period needs a name.")
        if t.starts_on > t.ends_on:
            raise CalendarError(f"{t.name} ends before it starts.")
        if t.starts_on < start or t.ends_on > end:
            raise CalendarError(f"{t.name} falls outside the {academic_year} school year.")
        if prev is not None and t.starts_on <= prev:
            raise CalendarError("Periods must be in order and must not overlap.")
        prev = t.ends_on


def _calendars(db: Session, chain: ScopeChain, academic_year: str) -> dict[Level, Calendar]:
    ids: dict[Level, UUID] = {lvl: sid for lvl, sid in chain.ids().items()
                              if lvl is not Level.CLASS}
    if not ids:
        return {}
    rows = db.scalars(select(Calendar).where(Calendar.academic_year == academic_year,
                                             Calendar.scope_id.in_(list(ids.values()))))
    return {Level(r.scope_level): r for r in rows if ids.get(Level(r.scope_level)) == r.scope_id}


def _locked_above(found: dict[Level, Calendar], level: Level) -> Level | None:
    return next((lvl for lvl in sorted(found) if lvl < level and found[lvl].locked), None)


def effective(db: Session, chain: ScopeChain, academic_year: str) -> EffectiveCalendar | None:
    found = _calendars(db, chain, academic_year)
    if not found:
        return None
    locked_at = next((lvl for lvl in sorted(found) if found[lvl].locked), None)
    source = locked_at if locked_at is not None else max(found)
    cal = found[source]
    terms = db.scalars(select(Term).where(Term.calendar_id == cal.id).order_by(Term.seq))
    return EffectiveCalendar(academic_year, cal.structure, source, locked_at, tuple(
        TermOut(t.seq, t.name, t.name_ar, t.starts_on, t.ends_on) for t in terms))


def own(db: Session, level: Level, scope_id: UUID, academic_year: str
        ) -> tuple[Calendar, list[Term]] | None:
    cal = db.scalar(select(Calendar).where(
        Calendar.scope_level == int(level), Calendar.scope_id == scope_id,
        Calendar.academic_year == academic_year))
    if cal is None:
        return None
    return cal, list(db.scalars(select(Term).where(Term.calendar_id == cal.id)
                                .order_by(Term.seq)))


def write(db: Session, chain: ScopeChain, level: Level, scope_id: UUID, academic_year: str,
          structure: str, terms: Sequence[TermIn], *, locked: bool, actor_id: UUID) -> bool:
    """Set the calendar of one level. Returns False when nothing changed (invariant 6)."""
    if level not in (Level.NATION, Level.REGION, Level.SCHOOL):
        raise CalendarError("Calendars are set by a nation, region or school.")
    if level is Level.SCHOOL and locked:
        raise CalendarError("A school's calendar has nothing below it to lock.")
    validate(academic_year, structure, terms)
    above = _locked_above(_calendars(db, chain, academic_year), level)
    if above is not None:
        raise CalendarLocked(f"The {academic_year} calendar is locked at {above.name.lower()} "
                             "level.")
    current = own(db, level, scope_id, academic_year)
    wanted = [(i + 1, t.name.strip(), t.name_ar, t.starts_on, t.ends_on)
              for i, t in enumerate(terms)]
    if current is not None:
        cal, rows = current
        have = [(t.seq, t.name, t.name_ar, t.starts_on, t.ends_on) for t in rows]
        if cal.structure == structure and cal.locked == locked and have == wanted:
            return False
        cal.structure, cal.locked, cal.updated_by = structure, locked, actor_id
        db.execute(delete(Term).where(Term.calendar_id == cal.id))
    else:
        cal = Calendar(scope_level=int(level), scope_id=scope_id, academic_year=academic_year,
                       structure=structure, locked=locked, updated_by=actor_id)
        db.add(cal)
    db.flush()
    for seq, name, name_ar, s, e in wanted:
        db.add(Term(calendar_id=cal.id, seq=seq, name=name, name_ar=name_ar, starts_on=s,
                    ends_on=e))
    audit.record(db, actor_id, "calendar_set", "schools_calendar", str(cal.id),
                 {"level": int(level), "scope_id": str(scope_id), "year": academic_year,
                  "structure": structure, "locked": locked,
                  "terms": [[str(s), str(e)] for _, _, _, s, e in wanted]})
    db.flush()
    return True


def remove(db: Session, level: Level, scope_id: UUID, academic_year: str, actor_id: UUID) -> bool:
    current = own(db, level, scope_id, academic_year)
    if current is None:
        return False
    cal, _ = current
    audit.record(db, actor_id, "calendar_removed", "schools_calendar", str(cal.id),
                 {"level": int(level), "scope_id": str(scope_id), "year": academic_year})
    db.delete(cal)
    db.flush()
    return True
