"""What the tutor may use, as plain data supplied by the caller. No personal data.

Kept apart from the gateway so the built-in tutor and the AI path read the same shapes.
"""

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SkillHelp:
    """The skill's playbook (curriculum): skill-level, so it never holds an item's answer."""

    name: str
    big_idea: str
    hints: tuple[str, ...]
    method: tuple[str, ...]
    fast_tip: str
    self_check: str


@dataclass(frozen=True)
class TrapNote:
    """The trap a wrong option sets, from the trap library. Given only after answering."""

    name: str
    one_liner: str
    quick_check: str
    checklist: tuple[str, ...] = ()
    caught: int = 0  # how often this trap has caught this student in practice
    often: bool = False  # one of the student's top traps (trap-profile-v1)


@dataclass(frozen=True)
class GroundedContext:
    """Everything the tutor may use for one practice question."""

    stem: str
    stimulus: str | None
    options: list[str]
    correct_answer: str
    explanation: str
    student_answer: str | None
    matches_key: Callable[[str], bool]
    hints: tuple[str, ...] = ()  # human-written ladder from the item, levels 1 to 3
    rationales: dict[str, str] = field(default_factory=dict)  # why each wrong choice is wrong
    steps: tuple[str, ...] = ()  # human-written solution steps
    skill: SkillHelp | None = None
    traps: dict[str, TrapNote] = field(default_factory=dict)  # wrong letter -> its trap
    confidence: str | None = None  # sure, think or guess, as the student said before checking


@dataclass(frozen=True)
class Suggestion:
    """A follow-up the student can tap. `message` is sent as if typed; `step` drives the
    one-step-at-a-time walkthrough."""

    label: str
    message: str
    step: int = 0
