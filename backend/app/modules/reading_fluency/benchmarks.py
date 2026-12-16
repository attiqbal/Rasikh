"""Benchmark profiles: the measurement profiles `fluency.benchmark_profile` chooses from.

A benchmark says whether a pupil's reading is on track for their grade, against the benchmark,
never against other pupils. There are three words, not numbers or ranks: on track, developing,
needs support. Accuracy comes before speed: below the accuracy floor a reading is "needs
support" whatever its rate, and the next step is accuracy.

No official Arabic oral reading fluency benchmarks exist for Qatar. Published Arabic studies
(e.g. Gulf private schools, grades 1-6, vowelled text) report rates well below English charts and
wide spreads within a grade, so English norms must not be borrowed. The placeholder below is
drafted by Rasikh for practice and demos only; it never feeds reported evidence until a partner
or the ministry supplies an official profile.
"""

from dataclasses import dataclass
from enum import StrEnum

from app.modules.standards.provenance import Provenance


class Kind(StrEnum):
    LETTER_SOUNDS = "letter_sounds"  # vowelled letters (letter + short vowel), KG-1
    WORDS = "words"  # familiar vowelled words, grades 1-3
    NONWORDS = "nonwords"  # made-up vowelled words: decoding without memory, grades 1-3
    PASSAGE = "passage"  # connected vowelled text read aloud, with comprehension, grades 1-3


class Band(StrEnum):
    ON_TRACK = "on_track"
    DEVELOPING = "developing"
    NEEDS_SUPPORT = "needs_support"


@dataclass(frozen=True)
class Cut:
    on_track_from: float  # correct per minute at or above: on track
    support_below: float  # below: needs support; between: developing

    def __post_init__(self) -> None:
        if not 0 < self.support_below <= self.on_track_from:
            raise ValueError("support_below must be positive and at most on_track_from")


@dataclass(frozen=True)
class Profile:
    key: str  # stored on every reading; new cut-offs are a new key
    provenance: Provenance
    accuracy_floor: float
    cuts: dict[tuple[Kind, int], Cut]  # (kind, grade) -> cut; grade 0 is KG
    note: str

    def band(self, kind: Kind, grade: int, per_minute: float,
             accuracy: float | None) -> Band | None:
        """None when this profile has no benchmark for the kind and grade."""
        cut = self.cuts.get((kind, grade))
        if cut is None:
            return None
        if accuracy is not None and accuracy < self.accuracy_floor:
            return Band.NEEDS_SUPPORT
        if per_minute >= cut.on_track_from:
            return Band.ON_TRACK
        if per_minute < cut.support_below:
            return Band.NEEDS_SUPPORT
        return Band.DEVELOPING


def _cuts(table: dict[Kind, dict[int, tuple[float, float]]]) -> dict[tuple[Kind, int], Cut]:
    return {(k, g): Cut(*v) for k, by_grade in table.items() for g, v in by_grade.items()}


PLACEHOLDER = Profile(
    key="placeholder-fluency-v1",  # gitleaks:allow (a profile name, not a secret)
    provenance=Provenance.PLACEHOLDER,
    accuracy_floor=0.9,
    cuts=_cuts({
        Kind.LETTER_SOUNDS: {0: (20, 10), 1: (40, 20)},
        Kind.WORDS: {1: (20, 10), 2: (35, 20), 3: (45, 30)},
        Kind.NONWORDS: {1: (12, 6), 2: (20, 10), 3: (28, 15)},
        Kind.PASSAGE: {1: (20, 10), 2: (45, 25), 3: (65, 40)},
    }),
    note="Placeholder drafted by Rasikh, end-of-year figures for vowelled Modern Standard "
         "Arabic; not official. Replace with an official profile before any reporting.",
)

PROFILES: dict[str, Profile] = {p.key: p for p in (PLACEHOLDER,)}


# What to do next, for the teacher. Short, practical, in both languages; no pupil sees these.
NEXT_STEPS: dict[tuple[Kind, Band], tuple[str, str]] = {
    (Kind.LETTER_SOUNDS, Band.NEEDS_SUPPORT): (
        "Five minutes a day on the letter sounds missed today, two or three at a time, "
        "with the short vowels.",
        "خمس دقائق يوميًا على أصوات الحروف التي أخطأ فيها اليوم، حرفين أو ثلاثة في كل مرة، "
        "مع الحركات القصيرة."),
    (Kind.LETTER_SOUNDS, Band.DEVELOPING): (
        "Practise the missed sounds, then blend them into two-letter syllables.",
        "تدرّب على الأصوات التي أخطأ فيها، ثم ادمجها في مقاطع من حرفين."),
    (Kind.WORDS, Band.NEEDS_SUPPORT): (
        "Go back to letter sounds and blending; read short vowelled words together daily.",
        "ارجع إلى أصوات الحروف والدمج؛ اقرأ معه كلمات قصيرة مشكولة يوميًا."),
    (Kind.WORDS, Band.DEVELOPING): (
        "Repeated reading of the missed words in short daily rounds.",
        "قراءة متكررة للكلمات التي أخطأ فيها في جولات يومية قصيرة."),
    (Kind.NONWORDS, Band.NEEDS_SUPPORT): (
        "Decoding practice: sound out each letter with its vowel, then blend; check harakat.",
        "تدريب على فك الترميز: انطق كل حرف بحركته ثم ادمج؛ انتبه للحركات."),
    (Kind.NONWORDS, Band.DEVELOPING): (
        "Mix made-up and real vowelled words so the pupil decodes rather than guesses.",
        "اخلط كلمات حقيقية ومصنوعة مشكولة حتى يفك الترميز بدل التخمين."),
    (Kind.PASSAGE, Band.NEEDS_SUPPORT): (
        "Accuracy first: paired or echo reading of short vowelled texts, then reread.",
        "الدقة أولًا: قراءة مزدوجة أو قراءة بالترديد لنصوص قصيرة مشكولة، ثم إعادة القراءة."),
    (Kind.PASSAGE, Band.DEVELOPING): (
        "Repeated reading of the same short passage three or four times across the week.",
        "قراءة متكررة للنص القصير نفسه ثلاث أو أربع مرات خلال الأسبوع."),
}
ACCURACY_FIRST = (
    "Accuracy first: slow down and read every vowel; speed follows accuracy.",
    "الدقة أولًا: اقرأ ببطء وانتبه لكل حركة؛ السرعة تأتي بعد الدقة.")


def next_step(kind: Kind, band: Band | None, accuracy: float | None,
              profile: Profile) -> tuple[str, str] | None:
    if band is None or band is Band.ON_TRACK:
        return None
    if accuracy is not None and accuracy < profile.accuracy_floor:
        return ACCURACY_FIRST
    return NEXT_STEPS.get((kind, band))
