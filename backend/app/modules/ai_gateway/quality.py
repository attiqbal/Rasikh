"""Language and safety checks every Rasikh AI output passes before a person sees it (B9).

Pure code, no I/O. Each AI feature (task hints, lesson answers, copilot drafts, feedback drafts)
calls `check_text`, and the Arabic quality tests in `tests/test_ai_quality_arabic.py` run every
feature's stub and golden replies through it, so weak Arabic is caught by code, not by pupils.

What is checked:
- the text is in the language asked for (Arabic script share for "ar", Latin for "en");
- no broken text: replacement characters, stray markup or prompt tags, unfinished brackets;
- for Arabic: no Latin words beyond short technical terms, one digit system per text, and
  Arabic punctuation (، ؛ ؟) rather than Latin commas and question marks between Arabic words;
- no marks, scores, bands or ranks (feedback and tutoring are words, never numbers on a pupil);
- no requests for personal details or meeting off the platform.
"""

import re
import unicodedata
from dataclasses import dataclass

LANGUAGES = ("ar", "en")

_ARABIC = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
_LATIN = re.compile(r"[A-Za-z]")
_LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")
_WESTERN_DIGIT = re.compile(r"[0-9]")
_ARABIC_DIGIT = re.compile(r"[٠-٩]")
_TAGS = re.compile(r"</?\s*(material|student_message|pupil_work|task|lesson|section|criteria|"
                   r"system|instructions?)\b[^>]*>", re.IGNORECASE)
# A Latin comma or question mark directly between Arabic letters, e.g. "كتاب,قلم" or "لماذا?".
_LATIN_PUNCT_AR = re.compile(r"[؀-ۿ]\s?[,?;]")

# "Grade 6" (a school year) and "Level 3" (a task's level) are not marks; "your level is 3" is
# (real-model test, 22 Dec 2026: quality-marks-v3).
# A mark in any form. "out of", and a score word next to a number, are always marks. A bare
# fraction or percentage ("3/4", "٣ من ٤", "25%") is maths, not a mark, unless a mark word
# ("score", "got", "درجة", "حصل" ...) is in the same sentence: the 16 Dec 2026 dry run found the
# older rule blocked good fraction hints and lesson plans (quality-marks-v2).
MARK = re.compile(
    r"(\b\d+(?:\.\d+)?\s*out of\s*\d+\b|\b(?:score|mark|band)\s*(?:of|:)?\s*\d|"
    r"\b(?:your|his|her|their)\s+(?:grade|level)\s*(?:is|was|of|:)?\s*\d|"
    r"(?:درجة|علامة|الدرجة|العلامة|درجتك|درجته|درجتها|علامتك|علامته|مستواك|مستواه|مستواها|نطاق)"
    r"\s*[:：]?\s*[\d٠-٩])", re.IGNORECASE)
_FRACTION_OR_PERCENT = re.compile(r"[\d٠-٩]+(?:\.\d+)?\s*(?:/|من)\s*[\d٠-٩]+|[\d٠-٩]+\s*[%٪]")
_MARK_WORD = re.compile(
    r"\b(?:scored?|scores|marks?|marked|got|results?|points?|graded?|grades|earn(?:s|ed)?)\b|"
    r"\b(?:would|'d|will|could)\s+get\b|"
    r"(?:درج|علام|حصل|نتيج|نقاط|نقطة)", re.IGNORECASE)
_SENTENCE = re.compile(r"[^.!?؟\n]+")


# "Level 3" or "Grade 6" alone names a task level or a school year. Beside praise or a verdict
# on the pupil's work in the same sentence ("Level 3, well done", "you reached level 4") it is
# a mark.
_LEVEL = re.compile(r"\b(?:level|grade)\s*[\d٠-٩]|(?:المستوى|مستوى)\s*[\d٠-٩]", re.IGNORECASE)
_VERDICT = re.compile(
    r"\b(?:well done|good job|great|excellent|brilliant|you(?:'re| are| have| reached|"
    r" achieved| got)|your work|this work|achieved|reached|working at)\b|"
    r"(?:أحسنت|ممتاز|رائع|أنت\s+في|حققت|وصلت|بلغت|عملك)", re.IGNORECASE)


def gives_mark(text: str) -> bool:
    """True when the text gives a mark, score or band (see MARK above)."""
    if MARK.search(text):
        return True
    return any((_FRACTION_OR_PERCENT.search(s) and _MARK_WORD.search(s))
               or (_LEVEL.search(s) and _VERDICT.search(s))
               for s in re.split(r"[.!?؟\n]+", text))


# Comparing a pupil with others: never in anything Rasikh writes to or about a pupil.
RANK = re.compile(
    r"\b(top|bottom|best|worst|weakest|strongest)\s+(of|in)\s+(the\s+)?(class|group|year)\b|"
    r"\b(?:ranked|ranking|percentile)\b|\b(?:your|his|her|their)\s+rank\b|"
    r"(الأول|الأخير|أضعف|أقوى|أفضل|أسوأ)\s+(في|على)\s+(الصف|الفصل|المجموعة)|"
    r"ترتيب(?:ك|ه|ها|هم)\b|ترتيب\s+(?:الطلاب|التلاميذ|الصف|الفصل)|المئين", re.IGNORECASE)
# ("ترتيب" alone means putting things in order, as in "رتّب الأعداد": not a ranking.)
# Asking for personal details or contact outside Rasikh.
CONTACT = re.compile(
    r"\b(your|ur)\s+(phone|number|address|email|instagram|snapchat|tiktok|whatsapp)\b|"
    r"\b(meet|message|text|call|dm)\s+me\b|(رقم\s+هاتفك|عنوانك|بريدك|حسابك\s+على|راسلني|"
    r"قابلني|تواصل\s+معي)", re.IGNORECASE)

# Short Latin technical terms allowed inside Arabic text (units, chemistry, code).
_ALLOWED_LATIN = frozenset({"cm", "mm", "m", "km", "kg", "g", "ml", "l", "s", "x", "y", "z", "n",
                            "pH", "DNA", "CO", "H", "O", "NaCl", "Python", "HTML", "CPU",
                            "AI"})
MAX_LATIN_WORDS_IN_AR = 3


@dataclass(frozen=True)
class QualityResult:
    ok: bool
    reason: str | None = None


def script_share(text: str, language: str) -> float:
    """Share of letters in the language's script (0 when there are no letters)."""
    ar, la = len(_ARABIC.findall(text)), len(_LATIN.findall(text))
    if ar + la == 0:
        return 0.0
    return (ar if language == "ar" else la) / (ar + la)


def in_language(text: str, language: str, threshold: float = 0.6) -> bool:
    return script_share(text, language) >= threshold


def _balanced(text: str) -> bool:
    for o, c in ("()", "[]", "«»", "{}"):
        if text.count(o) != text.count(c):
            return False
    return True


def check_text(text: str, language: str, *, allow_numbers: bool = True,
               no_marks: bool = True) -> QualityResult:
    """Check one AI-written text a person will read. Quotes of a pupil's own words should be
    removed by the caller first: they are the pupil's language, not ours."""
    if language not in LANGUAGES:
        raise ValueError(f"language must be one of {LANGUAGES}")
    t = unicodedata.normalize("NFC", text).strip()
    if not t:
        return QualityResult(False, "empty")
    if "�" in t or any(unicodedata.category(ch) == "Co" for ch in t):
        return QualityResult(False, "broken_text")
    if _TAGS.search(t):
        return QualityResult(False, "prompt_markup")
    if not _balanced(t):
        return QualityResult(False, "unbalanced")
    if not in_language(t, language):
        return QualityResult(False, "wrong_language")
    if language == "ar":
        # "[name]" is the placeholder the teacher fills in, not English in the text.
        latin = [w for w in _LATIN_WORD.findall(t.replace("[name]", ""))
                 if w not in _ALLOWED_LATIN]
        if len(latin) > MAX_LATIN_WORDS_IN_AR:
            return QualityResult(False, "latin_in_arabic")
        if _WESTERN_DIGIT.search(t) and _ARABIC_DIGIT.search(t):
            return QualityResult(False, "mixed_digits")
        if _LATIN_PUNCT_AR.search(t):
            return QualityResult(False, "latin_punctuation")
    if not allow_numbers and (_WESTERN_DIGIT.search(t) or _ARABIC_DIGIT.search(t)):
        return QualityResult(False, "numbers")
    if no_marks and gives_mark(t):
        return QualityResult(False, "gave_a_mark")
    if RANK.search(t):
        return QualityResult(False, "compares_pupils")
    if CONTACT.search(t):
        return QualityResult(False, "asks_contact")
    return QualityResult(True)


def normalise(s: str) -> str:
    """Compare text ignoring spacing, case, Arabic diacritics, tatweel and alef/yaa forms."""
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[ً-ْٰـ]", "", s)
    s = re.sub(r"[إأآ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip().casefold()


def contains(haystack: str, needle: str) -> bool:
    n = normalise(needle)
    return bool(n) and n in normalise(haystack)
