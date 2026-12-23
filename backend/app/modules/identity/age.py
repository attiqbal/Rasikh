"""Age checks at account creation (docs/product/AGE_AND_FAMILY_ACCESS.md).

Pure functions, no I/O. Signals come from what the person tells us, what a parent tells us, the
birthday on their Google account (only when that scope is switched on) and the email address
itself. The outcome is an age band; a birth date is never stored.
"""

from dataclasses import dataclass
from datetime import date
from typing import Any

MIN_AGE = 13
ADULT_AGE = 18

# Email domains run by schools for pupils. A school address means "probably under 18", so the
# person cannot sign themselves up as an adult; a parent can still add them with it. University
# domains (.edu, .ac.uk) are left out on purpose: most of their users are adults.
SCHOOL_LABELS = ("k12",)  # district.k12.ca.us, pupils.k12.tr ...
SCHOOL_SUFFIXES = (".sch.uk", ".sch.ae", ".sch.id", ".school.nz", ".schools.nsw.edu.au",
                   ".eq.edu.au", ".education.vic.gov.au")


class TooYoung(ValueError):
    """Under 13: exam preparation cannot be used at all. Schools have their own sign-in."""


@dataclass(frozen=True)
class AgeCheck:
    """What we concluded and from which signal. Saved on the consent record, never a date."""

    band: str | None  # "13-15", "16-17", "18+", or None when the signal says nothing
    source: str  # "google_birthday", "parent_birth_date", "school_email", "none"

    @property
    def is_minor(self) -> bool:
        return self.band in ("13-15", "16-17") or self.source == "school_email"

    def detail(self) -> dict[str, Any]:
        return {"source": self.source, "band": self.band}


def age_on(birth: date, today: date) -> int:
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def band_for(birth: date, today: date) -> str:
    """The age band for a birth date. Raises TooYoung under 13."""
    age = age_on(birth, today)
    if age < MIN_AGE:
        raise TooYoung("Exam preparation is for students aged 13 and over. "
                       "Younger pupils sign in with the username their school gives them.")
    if age < 16:
        return "13-15"
    return "16-17" if age < ADULT_AGE else "18+"


def turns_18_month(birth: date) -> date | None:
    """First day of the month they turn 18 (what the profile keeps instead of the birth date)."""
    try:
        return date(birth.year + ADULT_AGE, birth.month, 1)
    except ValueError:  # pragma: no cover - day 1 always exists
        return None


def is_school_email(email: str, hosted_domain: str | None = None) -> bool:
    for domain in filter(None, (email.rpartition("@")[2], hosted_domain)):
        d = domain.lower().strip(".")
        if any(label in SCHOOL_LABELS for label in d.split(".")):
            return True
        if any(d.endswith(s) or d == s[1:] for s in SCHOOL_SUFFIXES):
            return True
    return False


def check_self_sign_up(email: str, today: date, birth: date | None = None,
                       hosted_domain: str | None = None) -> AgeCheck:
    """Signals for someone creating their own adult account. Raises TooYoung under 13.

    A known birthday wins. Without one, a school email counts as a minor. Otherwise the
    result is unknown and the person's own "I am 18 or older" stands.
    """
    if birth is not None:
        return AgeCheck(band_for(birth, today), "google_birthday")
    if is_school_email(email, hosted_domain):
        return AgeCheck(None, "school_email")
    return AgeCheck(None, "none")
