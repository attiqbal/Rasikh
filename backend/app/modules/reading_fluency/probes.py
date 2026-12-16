"""The probe bank: short vowelled probes in pairs of parallel forms (A and B), loaded from
`content/reading_fluency/*.json`. Each file carries its provenance; placeholder probes may drive
practice and demos but never reported evidence (`standards.provenance`).

A probe may carry an `external_level`: a text level from an external scale (for example a
Miqyas Al Dhad level) that a school licensed for that scale can record. Rasikh never computes
or copies such levels.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from app.modules.reading_fluency.benchmarks import Kind
from app.modules.standards.provenance import Provenance

CONTENT = Path(__file__).resolve().parents[4] / "content" / "reading_fluency"
GRADES = range(0, 4)  # KG (0) to grade 3


class ProbeError(ValueError):
    pass


@dataclass(frozen=True)
class Question:
    after_item: int  # can be asked once the pupil has read this many items
    text_ar: str
    text_en: str


@dataclass(frozen=True)
class Probe:
    key: str  # unique within the bank, stored on every reading with the set key
    set_key: str
    kind: Kind
    grades: tuple[int, ...]
    form: str  # A or B
    time_limit_s: int
    items: tuple[str, ...]
    questions: tuple[Question, ...]
    provenance: Provenance
    standard_codes: tuple[str, ...]
    external_level: str | None

    def public(self) -> dict[str, object]:
        """What the teacher's screen needs. The pupil sees only the items."""
        return {"key": self.key, "set_key": self.set_key, "kind": self.kind.value,
                "form": self.form, "time_limit_s": self.time_limit_s, "items": list(self.items),
                "questions": [{"after_item": q.after_item, "text_ar": q.text_ar,
                               "text_en": q.text_en} for q in self.questions],
                "provenance": self.provenance.value, "external_level": self.external_level}


def parse(data: dict[str, object]) -> list[Probe]:
    set_key = str(data["set_name"])
    provenance = Provenance(str(data["provenance"]))
    raw = data["probes"]
    if not isinstance(raw, list):
        raise ProbeError("probes must be a list")
    out = []
    for p in raw:
        kind = Kind(p["kind"])
        items = tuple(str(i) for i in p["items"])
        questions = tuple(Question(int(q["after_item"]), q["text_ar"], q["text_en"])
                          for q in p.get("questions", []))
        grades = tuple(int(g) for g in p["grades"])
        if not items or len(set(items)) != len(items) and kind is not Kind.PASSAGE:
            raise ProbeError(f"{p['key']}: items must be present and, outside passages, unique")
        if p["form"] not in ("A", "B") or not set(grades) <= set(GRADES):
            raise ProbeError(f"{p['key']}: form A or B, grades KG (0) to 3")
        if questions and kind is not Kind.PASSAGE:
            raise ProbeError(f"{p['key']}: only passages have comprehension questions")
        if any(not 0 < q.after_item <= len(items) for q in questions):
            raise ProbeError(f"{p['key']}: a question must follow an item in the passage")
        if not 30 <= int(p["time_limit_s"]) <= 120:
            raise ProbeError(f"{p['key']}: time limit between 30 and 120 seconds")
        out.append(Probe(str(p["key"]), set_key, kind, grades, p["form"], int(p["time_limit_s"]),
                         items, questions, provenance, tuple(p.get("standard_codes", [])),
                         p.get("external_level")))
    keys = [p.key for p in out]
    if len(set(keys)) != len(keys):
        raise ProbeError(f"{set_key}: duplicate probe keys")
    for kind in {p.kind for p in out}:
        for g in {g for p in out if p.kind is kind for g in p.grades}:
            forms = {p.form for p in out if p.kind is kind and g in p.grades}
            if forms != {"A", "B"}:
                raise ProbeError(f"{set_key}: {kind.value} grade {g} needs forms A and B")
    return out


@cache
def bank() -> dict[str, Probe]:
    probes: dict[str, Probe] = {}
    for f in sorted(CONTENT.glob("*.json")):
        for p in parse(json.loads(f.read_text(encoding="utf-8"))):
            if p.key in probes:
                raise ProbeError(f"probe key {p.key} appears twice in the bank")
            probes[p.key] = p
    return probes


def choose(kind: Kind, grade: int, last_form: str | None,
           probes: dict[str, Probe] | None = None) -> Probe:
    """The probe for this kind and grade, alternating forms per pupil (A, then B, then A).
    Official probes are preferred over placeholders when both exist."""
    pool = [p for p in (probes or bank()).values() if p.kind is kind and grade in p.grades]
    if not pool:
        raise ProbeError(f"no {kind.value} probe for grade {grade}")
    form = "B" if last_form == "A" else "A"
    pool.sort(key=lambda p: (p.form != form, p.provenance is not Provenance.OFFICIAL, p.key))
    return pool[0]
