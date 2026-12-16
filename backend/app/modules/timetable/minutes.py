"""Weekly teaching minutes against the ministry's rules (MOE-4), method `minutes-v1`.

Source: MoEHE announcement of 2 Dec 2026 (QNA; Al Raya interview with the curriculum department):
from 2027-28 every private school and kindergarten teaches the national Arabic standards in full,
with at least 120 minutes a week in KG, 300 in grades 1-3 and 270 in grades 4-6. The preparatory
stage needs 240 minutes, phased in a grade a year (grade 7 from 2028-29, grade 8 from 2029-30,
grade 9 from 2030-31). Qatar History drops from 60 to 45 minutes a week in the primary stage (15
minutes moved to Arabic). The announcement gives no figures by nationality, so the rule applies
to every class; ministry exemptions for individual pupils are recorded elsewhere (B2).

Rules are data, versioned; the authority chooses the rule set with `timetable.minutes_rules`.
A class whose academic year is before a rule's first year shows it as "upcoming", so schools can
plan ahead. Minutes are counted from the timetable: each lesson's period length, a week A or week
B lesson counting half. Nothing here judges a teacher or a pupil.
"""

from collections.abc import Iterable
from dataclasses import dataclass

METHOD = "minutes-v1"


@dataclass(frozen=True)
class MinutesRule:
    standards_subject: str  # standards.subjects code
    grade_from: int  # 0 = KG
    grade_to: int
    minutes: int  # at least this many a week
    from_year: str  # first academic year the rule applies, "2027-2028"
    source: str


_SRC = "MoEHE, 2 Dec 2026 (QNA; Al Raya)"

RULE_SETS: dict[str, tuple[MinutesRule, ...]] = {
    "moehe_2027": (
        MinutesRule("arabic", 0, 0, 120, "2027-2028", _SRC),
        MinutesRule("arabic", 1, 3, 300, "2027-2028", _SRC),
        MinutesRule("arabic", 4, 6, 270, "2027-2028", _SRC),
        MinutesRule("arabic", 7, 7, 240, "2028-2029", _SRC),
        MinutesRule("arabic", 8, 8, 240, "2029-2030", _SRC),
        MinutesRule("arabic", 9, 9, 240, "2030-2031", _SRC),
        MinutesRule("qatar_history", 1, 6, 45, "2027-2028", _SRC),
    ),
    "none": (),
}


def rules_for(rule_set: str, grade: int) -> list[MinutesRule]:
    return [r for r in RULE_SETS.get(rule_set, ()) if r.grade_from <= grade <= r.grade_to]


def check(rule_set: str, grade: int, academic_year: str,
          minutes_by_subject: dict[str, int]) -> list[dict[str, object]]:
    """One line per rule for this grade: minutes planned, minutes required and the status
    met, short or upcoming (the rule starts in a later year; still shows if it would be met)."""
    out: list[dict[str, object]] = []
    for r in rules_for(rule_set, grade):
        have = minutes_by_subject.get(r.standards_subject, 0)
        upcoming = academic_year < r.from_year  # "YYYY-YYYY" strings compare by year
        status = "upcoming" if upcoming else ("met" if have >= r.minutes else "short")
        out.append({"subject": r.standards_subject, "required": r.minutes, "planned": have,
                    "status": status, "would_meet": have >= r.minutes,
                    "from_year": r.from_year, "source": r.source, "method": METHOD})
    return out


def weekly_minutes(lessons: Iterable[tuple[str | None, int, str]]) -> dict[str, int]:
    """(standards subject, period minutes, week) -> minutes a week per standards subject.
    Week A or B lessons count half (a two-week cycle averaged over a week)."""
    halves: dict[str, int] = {}
    for subject, minutes, week in lessons:
        if subject is None:
            continue
        halves[subject] = halves.get(subject, 0) + minutes * (2 if week == "all" else 1)
    return {k: v // 2 for k, v in halves.items()}
