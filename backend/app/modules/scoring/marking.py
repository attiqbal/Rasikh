"""Marking: decide whether an answer is correct. Pure and deterministic (invariant 1).

`mark_multiple_choice` compares the chosen letter with the key. `mark_student_produced` parses
what the student typed under the rules in docs/product/test-day-simulation.md section 2.5
(allowed characters digits, one `.`, one `/`, leading `-`; at most 5 characters, 6 with a minus
sign) and compares its exact value with the exact value of every accepted answer, so 0.75, .75
and 3/4 are the same answer. Non-terminating values such as 1/3 are only correct in the forms an
item lists in `accepted_answers`, because a rounded decimal is not exactly equal.
"""

import re
from collections.abc import Sequence
from fractions import Fraction

SPR_NORMALISER_VERSION = "spr-v1"
_ALLOWED = re.compile(r"^-?(\d+\.?\d*|\.\d+|\d+/\d+)$")
LETTERS = ("A", "B", "C", "D")


def parse_student_produced(raw: str) -> Fraction | None:
    """Exact value of an entry, or None if it is not a valid entry."""
    text = raw.strip().replace(" ", "")
    limit = 6 if text.startswith("-") else 5
    if not text or len(text) > limit or not _ALLOWED.match(text):
        return None
    try:
        if "/" in text:
            num, den = text.split("/")
            if int(den) == 0:
                return None
            return Fraction(int(num), int(den))
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def mark_student_produced(answer: str | None, accepted: Sequence[str]) -> bool:
    if answer is None:
        return False
    value = parse_student_produced(answer)
    if value is None:
        return False
    for form in accepted:
        # Accepted forms the real test could not take (for example "8,000") are skipped here.
        target = parse_student_produced(form)
        if target is not None and target == value:
            return True
    return False


def mark_multiple_choice(answer: str | None, key: str) -> bool:
    return answer is not None and answer.strip().upper() == key.strip().upper() and \
        answer.strip().upper() in LETTERS


def normalise_answer(answer_type: str, answer: str | None) -> str | None:
    """Canonical text to store for an entry (letters upper case, spaces removed)."""
    if answer is None:
        return None
    cleaned = answer.strip()
    if answer_type == "multiple_choice":
        return cleaned.upper()
    return cleaned.replace(" ", "")
