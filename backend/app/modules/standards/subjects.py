"""The subjects Rasikh knows, and which of them the learning loop can run.

A subject is ready for the loop when official standards for it are loaded (a framework file in
content/standards/ marked official). Islamic education is loaded from the SEC 2012 edition (B2;
confirm with MoEHE that it is still in force). Qatar history is registered with a placeholder
framework until the ministry's standards are found: it appears in lists, marked
"awaiting official standards", and the loop refuses checks and practice in them. Rasikh never
drafts its own standards for those subjects.

Only Arabic has tracks (native speakers, or Arabic as an additional language).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Status(StrEnum):
    LOADED = "loaded"  # official standards loaded (wording may still need proof-reading)
    AWAITING_OFFICIAL = "awaiting_official"  # placeholder framework only, no standards
    # Standards drafted by Rasikh where no ministry standards exist (the AI subject). Loaded with
    # provenance "placeholder", so every screen labels them and they never feed reported
    # evidence; not in the learning loop until a decision puts them there.
    RASIKH_AUTHORED = "rasikh_authored"


@dataclass(frozen=True)
class Subject:
    code: str
    name_ar: str
    name_en: str
    framework: str  # default framework code (also the default of the framework setting)
    code_prefix: str  # standards codes start with this, e.g. "AR."
    status: Status
    tracks: tuple[str, ...] = ()

    @property
    def framework_setting(self) -> str:
        return f"standards.{self.code}_framework"

    @property
    def in_loop(self) -> bool:
        return self.status is Status.LOADED

    @property
    def accepts_standards(self) -> bool:
        """Whether a standards file for this subject may carry standards."""
        return self.status in (Status.LOADED, Status.RASIKH_AUTHORED)


SUBJECTS: dict[str, Subject] = {s.code: s for s in (
    Subject("arabic", "اللغة العربية", "Arabic", "qa-arabic-moehe-2018", "AR.", Status.LOADED,
            ("native", "additional")),
    Subject("english", "اللغة الإنجليزية", "English", "qa-english-moehe-2018", "EN.",
            Status.LOADED),
    Subject("maths", "الرياضيات", "Mathematics", "qa-maths-moehe-2018", "MA.", Status.LOADED),
    Subject("science", "العلوم", "Science", "qa-science-moehe-2018", "SC.", Status.LOADED),
    Subject("computing", "الحوسبة وتكنولوجيا المعلومات", "Computing and IT",
            "qa-computing-moehe-2018", "CS.", Status.LOADED),
    Subject("islamic", "التربية الإسلامية", "Islamic education", "qa-islamic-moehe-2012",
            "IS.", Status.LOADED),
    Subject("qatar_history", "تاريخ قطر والمواطنة", "Qatar History and Citizenship",
            "qa-qatar-history-placeholder",
            "QH.", Status.AWAITING_OFFICIAL),
    # B11 (Rasikh 2031): AI as a KG-12 subject, drafted from UNESCO/OECD frameworks until the
    # ministry publishes AI standards (docs/architecture/AI_SUBJECT.md).
    Subject("ai", "الذكاء الاصطناعي", "Artificial intelligence", "qa-ai-rasikh-2031", "AI.",
            Status.RASIKH_AUTHORED),
)}

LOOP_SUBJECTS: tuple[str, ...] = tuple(c for c, s in SUBJECTS.items() if s.in_loop)

# The same list for API parameters, so every endpoint accepts every loop subject; a test keeps
# the two the same.
LoopSubject = Literal["arabic", "english", "maths", "science", "computing", "islamic"]


class UnknownSubject(ValueError):
    pass


class NotInLoop(ValueError):
    pass


def get(code: str) -> Subject:
    try:
        return SUBJECTS[code]
    except KeyError:
        raise UnknownSubject(f"unknown subject {code}") from None


def require_loop(code: str) -> Subject:
    """The subject, if the learning loop can run in it; a readable refusal otherwise."""
    s = get(code)
    if not s.in_loop:
        raise NotInLoop(f"{s.name_en} has no official standards loaded yet, so Rasikh cannot "
                        "run checks or practice in it")
    return s


def subject_of_code(standard_code: str) -> Subject | None:
    """The subject a standard code belongs to, by its prefix."""
    for s in SUBJECTS.values():
        if standard_code.startswith(s.code_prefix):
            return s
    return None
