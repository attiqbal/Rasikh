"""Sections other streams add to the school evidence pack, without B7 importing them.

A stream registers a provider once, at import time of its own module (for example B3's
gradebook, B5's weekly parent messages, B2's lessons). Each provider returns aggregates only;
the pack shows sections it expects but nobody has registered yet as "not connected", so a
leader sees what is missing instead of a silent gap.
"""

from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session


class SectionProvider(Protocol):
    key: str  # "<stream>.<name>", e.g. "b5.parent_messages"
    criteria: tuple[str, ...]  # rating criterion codes this evidence speaks to

    def build(self, db: Session, organisation_id: UUID, school_year: int,
              min_pupils: int) -> dict[str, Any]:
        """Aggregates only: no names, no ids of pupils or staff; hide any figure from fewer
        than `min_pupils` pupils. `has_evidence` says whether there is anything yet: an
        empty section stays a gap."""
        ...


@dataclass(frozen=True)
class Expected:
    key: str
    criteria: tuple[str, ...]
    en: str
    ar: str


# Sections the 2031 design expects from other streams (BUILD_2031.md). Shown as "not connected"
# until their stream registers a provider.
EXPECTED: tuple[Expected, ...] = (
    Expected("b2.lessons", ("2.1",), "Lessons planned and taught against Qatar standards",
             "دروس خُطِّطت ودُرِّست وفق معايير قطر"),
    Expected("b3.gradebook", ("3.2", "3.3"), "Assignments, feedback acted on and catch-up groups",
             "الواجبات والتغذية الراجعة المنفّذة ومجموعات التعويض"),
    Expected("b5.parent_messages", ("4.4",), "Weekly teacher-approved messages reaching families",
             "رسائل أسبوعية يعتمدها المعلم وتصل إلى الأسر"),
)

_PROVIDERS: dict[str, SectionProvider] = {}


def register(provider: SectionProvider) -> SectionProvider:
    """Loading the app twice registers the same section again, which is harmless; two different
    sections under one key would hide one of them, so that fails."""
    held = _PROVIDERS.get(provider.key)
    if held is not None and type(held) is not type(provider):
        raise ValueError(f"evidence pack section {provider.key} registered twice")
    _PROVIDERS[provider.key] = provider
    return provider


def providers() -> dict[str, SectionProvider]:
    return dict(sorted(_PROVIDERS.items()))


def unregister(key: str) -> None:
    """For tests."""
    _PROVIDERS.pop(key, None)


def build_all(db: Session, organisation_id: UUID, school_year: int,
              min_pupils: int) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for key, p in providers().items():
        out[key] = {"criteria": list(p.criteria), "status": "connected",
                    **p.build(db, organisation_id, school_year, min_pupils)}
    for e in EXPECTED:
        out.setdefault(e.key, {"criteria": list(e.criteria), "status": "not_connected",
                               "en": e.en, "ar": e.ar})
    return dict(sorted(out.items()))
