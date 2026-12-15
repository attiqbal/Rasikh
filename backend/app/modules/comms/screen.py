"""Concern screen for parent-teacher messages (concern-words-v1).

A deterministic check, not an AI: a message containing one of these phrases goes to the welfare
lead's concern queue (contracts.safeguarding, B6) with a reference to the message, never its
text. It is a safety net under the main route (a person choosing "tell the welfare lead"), so it
leans towards flagging: a false flag costs the welfare lead a minute; a missed one can cost a
child. The lists are reviewed by the school's welfare lead with B6; Arabic needs native review.
"""

import re
import unicodedata

VERSION = "concern-words-v1"

# Phrase lists by the contracts.safeguarding reason they suggest.
EN = {
    "self_harm": ("hurt himself", "hurt herself", "hurting himself", "hurting herself",
                  "self harm", "self-harm", "kill himself", "kill herself", "suicide",
                  "suicidal"),
    "abuse": ("abuse", "abused", "hits him", "hits her", "beaten", "touched him", "touched her"),
    "distress": ("unsafe at home", "scared to go home", "afraid to go home", "threatened"),
    "bullying": ("bullied", "bullying"),
}
AR = {
    "self_harm": ("يؤذي نفسه", "تؤذي نفسها", "إيذاء النفس", "انتحار", "ينتحر", "تنتحر"),
    "abuse": ("إساءة", "اعتداء", "تحرش", "يضربه", "يضربها", "يضربني"),
    "distress": ("خائف من العودة", "خائفة من العودة", "تهديد"),
    "bullying": ("تنمر",),
}

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")  # harakat, dagger alif, tatweel
# "ضرب" alone is not listed: it is also "multiplication" (جدول الضرب).
_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})


def normalise(text: str) -> str:
    t = unicodedata.normalize("NFKC", text).casefold()
    t = _DIACRITICS.sub("", t)
    return " ".join(t.translate(_ALEF).split())


_EN = {r: tuple(normalise(p) for p in ps) for r, ps in EN.items()}
_AR = {r: tuple(normalise(p) for p in ps) for r, ps in AR.items()}


def concern(text: str) -> str | None:
    """The reason code of the first matching list (self-harm first), or None."""
    t = normalise(text)
    for reason in ("self_harm", "abuse", "distress", "bullying"):
        if any(re.search(rf"\b{re.escape(p)}\b", t) for p in _EN[reason]):
            return reason
        if any(p in t for p in _AR[reason]):
            return reason
    return None
