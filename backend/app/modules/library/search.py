"""search-v1: deterministic normalisation for searching the library in Arabic and English.

Arabic is written with and without short vowels, with several forms of alef and with tatweel,
so a teacher typing "مدرسه" must find "مَدْرَسَة". Both the stored text and the query go through
`normalise()`, then PostgreSQL's Arabic and English stemmers (to_tsvector 'arabic' and
'english') plus the plain 'simple' dictionary, so codes such as "AR.G05" and mixed-language
titles are found too. Query words match as prefixes, so a partly typed word finds results.
"""

import re
import unicodedata

from sqlalchemy import ColumnElement, and_, func, literal_column, or_, true

METHOD_VERSION = "search-v1"
CONFIGS = ("arabic", "english", "simple")
MAX_QUERY_WORDS = 8

_TASHKEEL = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
_ALEFS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه",
                        "ؤ": "و", "ئ": "ي"})
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_WORD = re.compile(r"[\w.]+", re.UNICODE)


def normalise(text: str) -> str:
    """Lower-case, strip Arabic short vowels and tatweel, fold alef, ya and ta marbuta forms
    and Arabic-Indic digits. Deterministic and idempotent."""
    s = unicodedata.normalize("NFKC", text)
    s = _TASHKEEL.sub("", s).replace(_TATWEEL, "")
    s = s.translate(_ALEFS).translate(_ARABIC_DIGITS)
    return " ".join(s.lower().split())


def _strip_article(word: str) -> str:
    """The Arabic definite article (ال, and وال/بال/كال/فال/لل) is dropped from longer words, so
    "الكسور" and "كسور" meet."""
    for pre in ("وال", "بال", "كال", "فال", "ال", "لل"):
        if word.startswith(pre) and len(word) - len(pre) >= 3:
            return word[len(pre):]
    return word


def document_text(*parts: str | None) -> str:
    """The text that is indexed for a resource: its fields, normalised, plus each Arabic word
    without its article."""
    text = normalise(" ".join(p for p in parts if p))
    extra = [w2 for w in text.split() if (w2 := _strip_article(w)) != w]
    return " ".join([text, *extra])


def query_words(query: str) -> list[str]:
    """The words of a query, normalised, without the article; at most MAX_QUERY_WORDS."""
    words = [_strip_article(w.strip(".")) for w in _WORD.findall(normalise(query))]
    return [w for w in words if w][:MAX_QUERY_WORDS]


def _cfg(name: str) -> ColumnElement[object]:
    if name not in CONFIGS:
        raise ValueError(name)
    return literal_column(f"'{name}'::regconfig")


def document_vector(text: str) -> ColumnElement[object]:
    """SQL for the stored search vector of normalised `text`: simple, Arabic and English."""
    out: ColumnElement[object] = func.to_tsvector(_cfg("simple"), text)
    for cfg in ("arabic", "english"):
        out = out.op("||")(func.to_tsvector(_cfg(cfg), text))
    return out


def matches(column: ColumnElement[object], words: list[str]) -> ColumnElement[bool]:
    """All query words must match (as prefixes), each through any of the three dictionaries."""
    conds: list[ColumnElement[bool]] = []
    for w in words:
        safe = re.sub(r"[^\w]", "", w)
        if not safe:
            continue
        conds.append(or_(*[column.op("@@")(func.to_tsquery(_cfg(cfg), f"{safe}:*"))
                           for cfg in CONFIGS]))
    return and_(true(), *conds)
