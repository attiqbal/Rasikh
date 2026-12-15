"""Builds the school evidence pack from plain rows: deterministic, aggregates only (pack version
`evidence-pack-v1`).

Rules (each has a test):
- Only reportable results count: supervised checks on official standards (red-team C1 and the
  placeholder guard). Results on placeholder standards are counted as "not evidence" and nothing
  else.
- No pupil names or ids, no class names, no teacher names. Every figure says how many pupils
  stand behind it, and a figure from fewer than the minimum number of pupils is hidden.
- No rank, no score for the school, no predicted rating. Rasikh lays evidence against criteria;
  the school writes its own judgement (WS5 self-review).
"""

import hashlib
import json
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import UUID

from app.modules.curriculum.exams import CONTENT
from app.modules.evidence_pack.outcomes import (
    METHOD_VERSION,
    PACK_VERSION,
    Explained,
    Judged,
    Kind,
    Outcome,
    follow_up,
    latest_by_standard,
)
from app.modules.standards.provenance import Provenance

MAP_PATH = CONTENT / "evidence_pack" / "criteria-map.json"
SECTIONS = ("supervised_coverage", "supervised_outcomes", "follow_up", "oral_explanations")


@dataclass(frozen=True)
class Row:
    """One live result with what the pack needs about it. No names."""

    pupil_id: UUID
    grade: int
    subject: str
    standard_id: UUID
    outcome: Outcome
    kind: Kind
    at: datetime
    reportable: bool
    explained: Explained | None


@dataclass(frozen=True)
class CriteriaMap:
    version: str
    rating_map: str
    label_en: str
    label_ar: str
    sections: dict[str, dict[str, Any]]


class BadCriteriaMap(ValueError):
    pass


def parse_map(data: dict[str, Any]) -> CriteriaMap:
    if Provenance(str(data["provenance"])) is Provenance.OFFICIAL:
        raise BadCriteriaMap("the criteria map is Rasikh's own and can never be official")
    unknown = set(data["sections"]) - set(SECTIONS)
    if unknown:
        raise BadCriteriaMap(f"unknown sections {sorted(unknown)}")
    return CriteriaMap(str(data["version"]), str(data["rating_map"]), str(data["label_en"]),
                       str(data["label_ar"]), dict(data["sections"]))


@lru_cache(maxsize=1)
def load_map(path: Path = MAP_PATH) -> CriteriaMap:
    return parse_map(json.loads(path.read_text(encoding="utf-8")))


def _share(n: int, d: int) -> float | None:
    return round(n / d, 3) if d else None


def _hidden(n: int, min_n: int) -> bool:
    return n < min_n


def coverage(rows: Sequence[Row], roster: dict[tuple[str, int], int],
             standards_in_grade: dict[tuple[str, int], int], min_n: int) -> list[dict[str, Any]]:
    """Per subject and grade: standards with any supervised evidence against the official count,
    and how many pupils on roll took part in at least one supervised check."""
    std: dict[tuple[str, int], set[UUID]] = defaultdict(set)
    pupils: dict[tuple[str, int], set[UUID]] = defaultdict(set)
    for r in rows:
        if r.reportable and r.outcome is not Outcome.ABSENT:
            std[(r.subject, r.grade)].add(r.standard_id)
            pupils[(r.subject, r.grade)].add(r.pupil_id)
    out = []
    for key in sorted(set(std) | {k for k in standards_in_grade if k in roster}):
        subject, grade = key
        on_roll = roster.get(key, 0)
        took = len(pupils.get(key, ()))
        total = standards_in_grade.get(key, 0)
        hide = _hidden(on_roll, min_n)
        out.append({
            "subject": subject, "grade": grade,
            "standards_in_grade": total,
            "standards_with_supervised_evidence": len(std.get(key, ())),
            "standards_share": _share(len(std.get(key, ())), total),
            "pupils_on_roll": None if hide else on_roll,
            "pupils_checked": None if hide else took,
            "pupils_share": None if hide else _share(took, on_roll),
            "hidden": "too_few_pupils" if hide else None,
        })
    return out


def outcomes(rows: Sequence[Row], min_n: int) -> list[dict[str, Any]]:
    """Per subject and grade: the share of (pupil, standard) pairs whose latest supervised
    judgement is secure, developing or not yet. Counts pairs, and pupils behind them."""
    judged = [Judged(r.pupil_id, r.standard_id, r.outcome, r.at, r.kind)
              for r in rows if r.reportable]
    grade_of = {(r.pupil_id, r.standard_id): (r.subject, r.grade) for r in rows}
    groups: dict[tuple[str, int], list[Judged]] = defaultdict(list)
    for pair, j in latest_by_standard(judged).items():
        groups[grade_of[pair]].append(j)
    out = []
    for (subject, grade), js in sorted(groups.items()):
        n_pupils = len({j.pupil_id for j in js})
        hide = _hidden(n_pupils, min_n)
        counts = {o.value: sum(1 for j in js if j.outcome is o)
                  for o in (Outcome.SECURE, Outcome.DEVELOPING, Outcome.NOT_YET)}
        out.append({
            "subject": subject, "grade": grade,
            "pupils": None if hide else n_pupils,
            "judgements": None if hide else len(js),
            "shares": None if hide else {k: _share(v, len(js)) for k, v in counts.items()},
            "by_kind": None if hide else {k.value: sum(1 for j in js if j.kind is k)
                                          for k in Kind},
            "hidden": "too_few_pupils" if hide else None,
        })
    return out


def follow_ups(rows: Sequence[Row], min_n: int) -> dict[str, Any]:
    judged = [Judged(r.pupil_id, r.standard_id, r.outcome, r.at, r.kind)
              for r in rows if r.reportable]
    f = follow_up(judged)
    pupils = len({j.pupil_id for j in judged if j.outcome is Outcome.NOT_YET})
    if _hidden(pupils, min_n):
        return {"hidden": "too_few_pupils"}
    return {"pupils": pupils, "not_yet": f.not_yet, "rechecked": f.rechecked,
            "moved_on": f.moved_on, "rechecked_share": _share(f.rechecked, f.not_yet),
            "moved_on_share": _share(f.moved_on, f.rechecked), "hidden": None}


def oral_explanations(rows: Sequence[Row], min_n: int) -> dict[str, Any]:
    """Oral checks about the pupil's own work: how often pupils could explain it. Shows the
    school checks understanding in person, not who could not explain."""
    asked = [r for r in rows if r.kind is Kind.ORAL and r.explained is not None]
    pupils = len({r.pupil_id for r in asked})
    if _hidden(pupils, min_n):
        return {"hidden": "too_few_pupils", "oral_checks_about_work": None}
    counts = {e.value: sum(1 for r in asked if r.explained is e) for e in Explained}
    return {"pupils": pupils, "oral_checks_about_work": len(asked),
            "shares": {k: _share(v, len(asked)) for k, v in counts.items()}, "hidden": None}


def not_evidence(rows: Sequence[Row]) -> int:
    """Results on placeholder standards: recorded for the teacher, never in a figure."""
    return sum(1 for r in rows if not r.reportable)


def build(rows: Sequence[Row], *, roster: dict[tuple[str, int], int],
          standards_in_grade: dict[tuple[str, int], int], min_n: int,
          self_review: dict[str, Any], connected: dict[str, dict[str, Any]],
          header: dict[str, Any], cmap: CriteriaMap) -> dict[str, Any]:
    """The pack as one JSON document. `self_review` is WS5's pack (criteria and the school's
    own words); `connected` holds sections from other streams, by key."""
    sections: dict[str, Any] = {
        "supervised_coverage": coverage(rows, roster, standards_in_grade, min_n),
        "supervised_outcomes": outcomes(rows, min_n),
        "follow_up": follow_ups(rows, min_n),
        "oral_explanations": oral_explanations(rows, min_n),
    }
    by_criterion: dict[str, list[str]] = defaultdict(list)
    for key, meta in cmap.sections.items():
        for code in meta["criteria"]:
            by_criterion[code].append(key)
    for key, sec in connected.items():
        for code in sec.get("criteria", ()):
            by_criterion[code].append(key)
    criteria = []
    for d in self_review.get("domains", ()):
        for c in d["criteria"]:
            criteria.append({
                "domain": d["code"], "code": c["code"], "en": c["en"], "ar": c["ar"],
                "reports_evidence": sorted(c.get("rasikh_evidence", {})),
                "b7_and_connected_evidence": sorted(by_criterion.get(c["code"], [])),
                "school_judgement": c.get("judgement", ""),
                "school_actions": c.get("actions", ""),
            })
    return {
        **header,
        "pack_version": PACK_VERSION, "method_version": METHOD_VERSION,
        "criteria_map": {"version": cmap.version, "rating_map": cmap.rating_map,
                         "label_en": cmap.label_en, "label_ar": cmap.label_ar,
                         "sections": cmap.sections},
        "minimum_pupils": min_n,
        "results_not_evidence": not_evidence(rows),
        "sections": sections,
        "connected_sections": connected,
        "self_review": self_review,
        "criteria": criteria,
        "notes": {
            "en": "Aggregates only. Teacher judgements from supervised in-class and oral "
                  "checks on official Qatar standards; practice and placeholder standards are "
                  "never counted. Not a rating and not a prediction of one.",
            "ar": "أرقام إجمالية فقط. أحكام المعلمين من التحقق الصفي والشفهي تحت الإشراف على "
                  "معايير قطر الرسمية؛ لا يُحتسب التدريب ولا المعايير المؤقتة. ليس تقييمًا ولا "
                  "توقعًا لتقييم.",
        },
    }


def canonical(content: dict[str, Any]) -> bytes:
    return json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      default=str).encode("utf-8")


def digest(content: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(content)).hexdigest()


def csv_rows(content: dict[str, Any]) -> Iterable[list[str]]:
    """Flat rows for a spreadsheet: section, subject, grade, figure, value. Hidden figures say so."""
    yield ["section", "subject", "grade", "figure", "value"]
    for sec in ("supervised_coverage", "supervised_outcomes"):
        for row in content["sections"][sec]:
            for k, v in row.items():
                if k in ("subject", "grade"):
                    continue
                if isinstance(v, dict):
                    for k2, v2 in v.items():
                        yield [sec, row["subject"], str(row["grade"]), f"{k}.{k2}", _cell(v2)]
                else:
                    yield [sec, row["subject"], str(row["grade"]), k, _cell(v)]
    for sec in ("follow_up", "oral_explanations"):
        for k, v in content["sections"][sec].items():
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    yield [sec, "", "", f"{k}.{k2}", _cell(v2)]
            else:
                yield [sec, "", "", k, _cell(v)]


def _cell(v: Any) -> str:
    s = "" if v is None else str(v)
    # Spreadsheet formula injection: never start a cell with = + - @.
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s
