"""Skill mastery levels, `mastery-v1` (pure). Based on the last 10 counted answers in a skill.

not_started: no answers. building: fewer than 5 answers or under 70% right.
solid: at least 5 answers and 70% or more right. mastered: 10 answers and 85% or more right.
A study aid for choosing what to practise next; it is not a score and never feeds scoring.
"""

MASTERY_VERSION = "mastery-v1"
WINDOW = 10


def level(results: list[bool]) -> str:
    """`results` is oldest first."""
    recent = results[-WINDOW:]
    n = len(recent)
    if n == 0:
        return "not_started"
    accuracy = sum(recent) / n
    if n >= WINDOW and accuracy >= 0.85:
        return "mastered"
    if n >= 5 and accuracy >= 0.70:
        return "solid"
    return "building"


def accuracy(results: list[bool]) -> float | None:
    recent = results[-WINDOW:]
    return round(sum(recent) / len(recent), 2) if recent else None
