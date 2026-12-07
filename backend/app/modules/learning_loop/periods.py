"""Assessment periods per school (setting `loop.assessment_periods`).

Generated calendars are placeholders shaped on a Qatar school year (late August to June); a school
that needs its own dates chooses "custom" and enters them. Periods never overlap and are in order.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

CALENDAR_NOTE = "Placeholder dates: check them against the school's own calendar."


@dataclass(frozen=True)
class Period:
    seq: int  # 1-based within the school year
    name_en: str
    name_ar: str
    starts_on: date
    ends_on: date


class BadPeriods(ValueError):
    pass


def generated(kind: str, school_year: int) -> list[Period]:
    """Periods for the school year that starts in August of `school_year`."""
    y, n = school_year, school_year + 1
    if kind == "two_semesters":
        return [Period(1, "Semester 1", "الفصل الدراسي الأول", date(y, 8, 24), date(n, 1, 22)),
                Period(2, "Semester 2", "الفصل الدراسي الثاني", date(n, 1, 25), date(n, 6, 25))]
    if kind == "three_terms":
        return [Period(1, "Term 1", "الفصل الأول", date(y, 8, 24), date(y, 12, 17)),
                Period(2, "Term 2", "الفصل الثاني", date(n, 1, 4), date(n, 3, 26)),
                Period(3, "Term 3", "الفصل الثالث", date(n, 4, 12), date(n, 6, 25))]
    raise BadPeriods(f"{kind}: custom periods are entered by the school, not generated")


def validate(periods: Sequence[Period]) -> None:
    if not 1 <= len(periods) <= 6:
        raise BadPeriods("a school year has one to six periods")
    for i, p in enumerate(periods, start=1):
        if p.seq != i:
            raise BadPeriods("periods are numbered 1, 2, 3 ... in order")
        if p.ends_on <= p.starts_on:
            raise BadPeriods(f"period {i} ends before it starts")
        if not p.name_en.strip() or not p.name_ar.strip():
            raise BadPeriods(f"period {i} needs an English and an Arabic name")
        if i > 1 and p.starts_on <= periods[i - 2].ends_on:
            raise BadPeriods(f"period {i} overlaps period {i - 1}")
    if (periods[-1].ends_on - periods[0].starts_on).days > 366:
        raise BadPeriods("a school year's periods span at most a year")


def period_on(periods: Sequence[Period], day: date) -> Period | None:
    return next((p for p in periods if p.starts_on <= day <= p.ends_on), None)
