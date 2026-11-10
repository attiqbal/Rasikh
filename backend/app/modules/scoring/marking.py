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


def parse_student_produced(raw: str, max_chars: int = 5) -> Fraction | None:
    """Exact value of an entry, or None if it is not a valid entry.

    `max_chars` is the SAT limit (5, or one more with a minus sign) unless an exam says otherwise.
    """
    text = raw.strip().replace(" ", "")
    limit = max_chars + 1 if text.startswith("-") else max_chars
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


def mark_student_produced(answer: str | None, accepted: Sequence[str],
                          max_chars: int = 5) -> bool:
    if answer is None:
        return False
    value = parse_student_produced(answer, max_chars)
    if value is None:
        return False
    for form in accepted:
        # Accepted forms the real test could not take (for example "8,000") are skipped here.
        target = parse_student_produced(form, max_chars)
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
    if answer_type in ("student_produced_response", "numeric_entry"):
        return cleaned.replace(" ", "")
    return normalise_entry(answer_type, cleaned)


# ---- Other exams' answer types (GRE, GMAT). Same rules: pure code, never a model (invariant 1).
# Canonical answer strings, all built from option letters so they can be compared exactly:
#   single choice types: "C"                     multi_select: "A,D" (sorted)
#   text_completion, two_part_analysis, graphics_interpretation: "B|A"    table_analysis: "Y|N|N"
#   numeric_entry: a number typed by the student (exact value compared, like student-produced)
ANSWER_RULES_VERSION = "answers-v1"
CHOICE_TYPES = ("multiple_choice", "quantitative_comparison", "data_sufficiency")
SEQUENCE_TYPES = ("text_completion", "two_part_analysis", "table_analysis",
                  "graphics_interpretation")
NUMERIC_ENTRY_MAX_CHARS = 12
_ALL_LETTERS = "ABCDEF"


def _letters(count: int) -> str:
    return _ALL_LETTERS[:max(1, min(count, len(_ALL_LETTERS)))]


def normalise_entry(answer_type: str, answer: str | None) -> str | None:
    """Canonical text to store: upper case, no spaces, multi-select letters sorted."""
    if answer is None:
        return None
    cleaned = answer.replace(" ", "").strip()
    if answer_type == "multi_select":
        parts = sorted(p for p in cleaned.upper().split(",") if p)
        return ",".join(parts)
    if answer_type in CHOICE_TYPES or answer_type in SEQUENCE_TYPES:
        return cleaned.upper()
    return cleaned


def entry_problem(answer_type: str, answer: str, option_count: int = 5,
                  parts: int = 1) -> str | None:
    """Why an entry cannot be accepted, or None if it is well formed."""
    value = normalise_entry(answer_type, answer) or ""
    letters = _letters(option_count)
    if answer_type in CHOICE_TYPES:
        names = ", ".join(letters[:-1]) + f" or {letters[-1]}"
        return None if len(value) == 1 and value in letters else f"Choose {names}."
    if answer_type == "multi_select":
        picked = value.split(",")
        ok = bool(value) and len(set(picked)) == len(picked) and all(p in letters for p in picked)
        return None if ok else "Choose one or more of the options."
    if answer_type in SEQUENCE_TYPES:
        pool = "YN" if answer_type == "table_analysis" else letters
        picked = value.split("|")
        ok = len(picked) == parts and all(len(p) == 1 and p in pool for p in picked)
        return None if ok else f"Give one answer for each of the {parts} parts."
    if answer_type == "student_produced_response":
        if parse_student_produced(answer) is not None:
            return None
        return "Use digits with at most one . or /, up to 5 characters (6 with a minus sign)."
    if answer_type == "numeric_entry":
        ok = parse_student_produced(answer, NUMERIC_ENTRY_MAX_CHARS) is not None
        return None if ok else "Enter a number: digits with at most one . or /."
    return "Unsupported question type."


def mark_typed(answer_type: str, answer: str | None, key: str,
               accepted: Sequence[str] | None = None) -> bool:
    """Is the entry correct for any supported answer type?"""
    if answer is None:
        return False
    if answer_type == "student_produced_response":
        return mark_student_produced(answer, accepted or [key])
    if answer_type == "numeric_entry":
        return mark_student_produced(answer, accepted or [key], NUMERIC_ENTRY_MAX_CHARS)
    given = normalise_entry(answer_type, answer)
    expected = normalise_entry(answer_type, key)
    return bool(given) and given == expected
