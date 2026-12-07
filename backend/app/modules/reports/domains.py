"""Rating domains and criteria from a data file (red-team H5): content/reports/rating-domains.json.

The mapping from Rasikh evidence to criteria is Rasikh's own and always labelled "unofficial,
mapped by Rasikh". Rasikh lays out evidence against a criterion; it never writes or predicts a
judgement (principle 3: measure to help, not to judge).
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.modules.curriculum.exams import CONTENT
from app.modules.standards.provenance import Provenance

PATH = CONTENT / "reports" / "rating-domains.json"
EVIDENCE_KEYS = frozenset({"coverage", "attainment_over_periods", "progress", "support_loop",
                           "parent_reports", "self_review_actions"})


@dataclass(frozen=True)
class Criterion:
    code: str
    en: str
    ar: str
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class Domain:
    code: str
    name_en: str
    name_ar: str
    criteria: tuple[Criterion, ...]


@dataclass(frozen=True)
class Subject:
    code: str
    name_en: str
    name_ar: str
    in_rasikh: bool


@dataclass(frozen=True)
class RatingMap:
    version: str
    provenance: Provenance
    label_en: str
    label_ar: str
    source_url: str
    translation_status: str
    domains: tuple[Domain, ...]
    subjects: tuple[Subject, ...]
    licence_areas_confirmed: bool
    licence_note: str

    def criterion(self, code: str) -> Criterion | None:
        return next((c for d in self.domains for c in d.criteria if c.code == code), None)


class BadRatingMap(ValueError):
    pass


def parse(data: dict[str, object]) -> RatingMap:
    prov = Provenance(str(data["provenance"]))
    if prov is Provenance.OFFICIAL:
        raise BadRatingMap("the rating map is Rasikh's own mapping and can never be official")
    domains = []
    seen: set[str] = set()
    for d in data["domains"]:  # type: ignore[attr-defined]
        crit = []
        for c in d["criteria"]:
            unknown = set(c["evidence"]) - EVIDENCE_KEYS
            if unknown:
                raise BadRatingMap(f"criterion {c['code']}: unknown evidence {sorted(unknown)}")
            if c["code"] in seen:
                raise BadRatingMap(f"criterion {c['code']} appears twice")
            seen.add(c["code"])
            crit.append(Criterion(c["code"], c["en"], c["ar"], tuple(c["evidence"])))
        domains.append(Domain(d["code"], d["name_en"], d["name_ar"], tuple(crit)))
    subjects = tuple(Subject(s["code"], s["name_en"], s["name_ar"], bool(s["in_rasikh"]))
                     for s in data["compulsory_subjects"])  # type: ignore[attr-defined]
    lic = data["teacher_licence_areas"]
    return RatingMap(str(data["version"]), prov, str(data["label_en"]), str(data["label_ar"]),
                     str(data["source"]["url"]),  # type: ignore[index]
                     str(data["translation_status"]), tuple(domains), subjects,
                     lic["status"] == "confirmed", str(lic["note"]))  # type: ignore[index]


@lru_cache(maxsize=1)
def load(path: Path = PATH) -> RatingMap:
    return parse(json.loads(path.read_text(encoding="utf-8")))
