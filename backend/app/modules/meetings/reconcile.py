"""reconcile-v1: a proposed attendance list from Rasikh join clicks and a provider's participant
report. Deterministic and versioned (invariants 1 and 3); a teacher confirms every list.

Matching a provider participant to a pupil uses the roster's display name (first name and an
initial, WS3): the first word must equal the pupil's first name and the next word must start
with their initial. A name that fits more than one pupil, or none, stays unmatched for the
teacher to resolve; Rasikh never guesses. Host accounts are left out.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from app.modules.meetings.provider import AttendanceRecord

VERSION = "reconcile-v1"
MIN_MINUTES = 10  # present if at least this long, or half the lesson, whichever is less
_TASHKEEL = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)


def normalise(name: str) -> list[str]:
    """Lower case, no diacritics or Arabic short vowels/tatweel, no punctuation, words."""
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = _TASHKEEL.sub("", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه")
    s = s.replace("ى", "ي")
    return _PUNCT.sub(" ", s.casefold()).split()


def _fits(words: Sequence[str], roster_words: Sequence[str]) -> bool:
    if not words or not roster_words or words[0] != roster_words[0]:
        return False
    if len(roster_words) == 1:
        return len(words) == 1
    initial = roster_words[1][0]
    return len(words) > 1 and words[1].startswith(initial)


@dataclass
class Proposed:
    pupil_id: UUID | None
    label: str | None
    minutes: int
    sources: list[str] = field(default_factory=list)
    present: bool = False


def present_threshold(lesson_minutes: int) -> int:
    return max(1, min(MIN_MINUTES, lesson_minutes // 2))


def reconcile(roster: Mapping[UUID, str], clicked: Iterable[UUID],
              records: Sequence[AttendanceRecord], *, lesson_minutes: int,
              host_accounts: Iterable[str] = ()) -> list[Proposed]:
    hosts = {h.casefold() for h in host_accounts}
    words = {pid: normalise(name) for pid, name in roster.items()}
    lines: dict[UUID, Proposed] = {pid: Proposed(pid, None, 0) for pid in roster}
    unmatched: dict[str, Proposed] = {}
    for rec in records:
        name = str(getattr(rec, "display_name", "") or "")
        email = getattr(rec, "email", None)
        if email and str(email).casefold() in hosts:
            continue
        minutes = round(max(rec.seconds, 0) / 60)
        w = normalise(name)
        fits = [pid for pid, rw in words.items() if _fits(w, rw)]
        if len(fits) == 1:
            line = lines[fits[0]]
            line.minutes += minutes
            if "provider" not in line.sources:
                line.sources.append("provider")
        else:
            label = (name.strip() or "?")[:80]
            u = unmatched.setdefault(label, Proposed(None, label, 0, ["provider"]))
            u.minutes += minutes
    clicked_set = set(clicked)
    threshold = present_threshold(lesson_minutes)
    for pid, line in lines.items():
        if pid in clicked_set:
            line.sources.insert(0, "click")
        has_provider = "provider" in line.sources
        line.present = line.minutes >= threshold if has_provider else pid in clicked_set
    for u in unmatched.values():
        u.present = u.minutes >= threshold
    return sorted(lines.values(), key=lambda p: roster[p.pupil_id] if p.pupil_id else "") + \
        sorted(unmatched.values(), key=lambda p: p.label or "")
