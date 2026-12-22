"""Builds the school evidence pack from plain rows: deterministic, aggregates only (pack version
`evidence-pack-v2`).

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
PLAN_PATH = CONTENT / "evidence_pack" / "plan-sections.json"
CHECKLIST_PATH = CONTENT / "evidence_pack" / "regulatory-checklist.json"
# Compulsory subjects whose official standards Rasikh holds.
COMPULSORY_WITH_STANDARDS = ("arabic", "islamic")
SECTIONS = ("supervised_coverage", "supervised_outcomes", "follow_up", "oral_explanations",
            "reported_by_source")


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
    scale: dict[str, Any]


class BadCriteriaMap(ValueError):
    pass


def parse_map(data: dict[str, Any]) -> CriteriaMap:
    if Provenance(str(data["provenance"])) is Provenance.OFFICIAL:
        raise BadCriteriaMap("the criteria map is Rasikh's own and can never be official")
    unknown = set(data["sections"]) - set(SECTIONS)
    if unknown:
        raise BadCriteriaMap(f"unknown sections {sorted(unknown)}")
    return CriteriaMap(str(data["version"]), str(data["rating_map"]), str(data["label_en"]),
                       str(data["label_ar"]), dict(data["sections"]), dict(data["scale"]))


@lru_cache(maxsize=1)
def load_map(path: Path = MAP_PATH) -> CriteriaMap:
    return parse_map(json.loads(path.read_text(encoding="utf-8")))


@lru_cache(maxsize=1)
def load_plan(path: Path = PLAN_PATH) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if Provenance(str(data["provenance"])) is Provenance.OFFICIAL:
        raise BadCriteriaMap("drafted plan sections are Rasikh's own and never official")
    return data


@lru_cache(maxsize=1)
def load_checklist(path: Path = CHECKLIST_PATH) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if Provenance(str(data["provenance"])) is Provenance.OFFICIAL:
        raise BadCriteriaMap("the self-review checklist is Rasikh's own and never official")
    return data


def checklist_codes() -> set[str]:
    return {i["code"] for a in load_checklist()["areas"] for i in a["items"]}


def plan_codes() -> set[str]:
    return {sec["code"] for sec in load_plan()["sections"]}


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


@dataclass(frozen=True)
class Event:
    """One `contracts.evidence` event as the pack reads it."""

    pupil_id: UUID
    subject: str | None
    source: str


def reported_by_source(events: Sequence[Event], min_n: int) -> list[dict[str, Any]]:
    """Per subject: pupils with reported evidence and how many events, by source. Filters with
    `is_reported_evidence`, so practice is never counted (red-team C1)."""
    from app.modules.contracts.evidence import REPORTED_SOURCES, is_reported_evidence

    by_subject: dict[str, list[Event]] = defaultdict(list)
    for e in events:
        if is_reported_evidence(e.source):
            by_subject[e.subject or "unknown"].append(e)
    out = []
    for subject, es in sorted(by_subject.items()):
        n = len({e.pupil_id for e in es})
        hide = _hidden(n, min_n)
        out.append({"subject": subject, "pupils": None if hide else n,
                    "by_source": None if hide else {
                        src.value: sum(1 for e in es if e.source == src.value)
                        for src in sorted(REPORTED_SOURCES, key=lambda x: x.value)},
                    "hidden": "too_few_pupils" if hide else None})
    return out


def band_for(average: float, cmap: CriteriaMap) -> dict[str, Any]:
    for b in cmap.scale["bands"]:  # ordered from the top
        if average >= b["from"]:
            return {"en": b["en"], "ar": b["ar"], "passes": b["passes"]}
    raise BadCriteriaMap("the scale has no lowest band")


def school_rating(criteria: Sequence[dict[str, Any]], levels: dict[str, int],
                  cmap: CriteriaMap) -> dict[str, Any]:
    """The school's own 1-4 levels, averaged by domain and overall as the published report
    does. Shown only when the school has set a level for every criterion; never a prediction.
    """
    names = {lv["level"]: lv for lv in cmap.scale["levels"]}
    by_domain: dict[str, list[int]] = defaultdict(list)
    missing = []
    for c in criteria:
        lv = levels.get(c["code"])
        if lv is None:
            missing.append(c["code"])
        else:
            by_domain[c["domain"]].append(lv)
    out: dict[str, Any] = {"label_en": cmap.scale["label_en"], "label_ar": cmap.scale["label_ar"],
                           "levels": cmap.scale["levels"], "criteria_without_level": missing}
    if missing or not criteria:
        out |= {"domains": None, "overall": None}
        return out
    out["domains"] = {d: {"average": round(sum(v) / len(v), 2),
                          **band_for(sum(v) / len(v), cmap)} for d, v in sorted(by_domain.items())}
    all_levels = [levels[c["code"]] for c in criteria]
    avg = sum(all_levels) / len(all_levels)
    out["overall"] = {"average": round(avg, 2), **band_for(avg, cmap)}
    out["level_names"] = {str(k): {"en": v["en"], "ar": v["ar"]} for k, v in names.items()}
    return out


def plan_drafts(sections: dict[str, Any], self_review: dict[str, Any],
                entries: dict[str, str]) -> list[dict[str, Any]]:
    """Facts from Rasikh records for the data-heavy plan sections, in both languages, next to
    the school's own text. Rasikh drafts; the school writes."""
    cov = sections["supervised_coverage"]
    out_rows = sections["supervised_outcomes"]
    fu = sections["follow_up"]
    oral = sections["oral_explanations"]
    facts: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in cov:
        if r["subject"] in COMPULSORY_WITH_STANDARDS and r["standards_in_grade"]:
            facts["8"].append({
                "en": f"{_subject_name(r['subject'], 'en')}, grade {r['grade']}: "
                      f"{r['standards_with_supervised_evidence']} of "
                      f"{r['standards_in_grade']} official standards checked under supervision.",
                "ar": f"{_subject_name(r['subject'], 'ar')}، الصف {r['grade']}: "
                      "تُحقِّق تحت الإشراف من "
                      f"{r['standards_with_supervised_evidence']} من أصل "
                      f"{r['standards_in_grade']} معيارًا رسميًا."})
    facts["8"].append({
        "en": "Rasikh does not hold the official Qatar history standards yet; add the school's "
              "own evidence for that subject.",
        "ar": "لا تتوفر في راسخ بعد المعايير الرسمية لتاريخ قطر؛ أضيفوا أدلة المدرسة لهذه "
              "المادة."})
    for r in out_rows:
        if r["hidden"] is None:
            sh = r["shares"]
            facts["9"].append({
                "en": f"{_subject_name(r['subject'], 'en')}, grade {r['grade']}: "
                      f"of {r['judgements']} "
                      f"latest supervised judgements, {_pct(sh['secure'])} secure, "
                      f"{_pct(sh['developing'])} developing, {_pct(sh['not_yet'])} not yet.",
                "ar": f"{_subject_name(r['subject'], 'ar')}، الصف {r['grade']}: "
                      f"من أصل {r['judgements']} حكمًا "
                      f"حديثًا تحت الإشراف، {_pct(sh['secure'])} متمكن، "
                      f"{_pct(sh['developing'])} قيد التطور، {_pct(sh['not_yet'])} ليس بعد."})
    n_checks = sum(r["judgements"] or 0 for r in out_rows)
    facts["10"].append({
        "en": f"Teachers recorded {n_checks} supervised in-class and oral judgements on official "
              "Qatar standards (method teacher-judgement-v1). Practice is never counted.",
        "ar": f"سجّل المعلمون {n_checks} حكمًا صفيًا وشفهيًا تحت الإشراف على معايير قطر "
              "الرسمية (طريقة teacher-judgement-v1). لا يُحتسب التدريب."})
    if oral.get("hidden") is None:
        facts["10"].append({
            "en": f"{oral['oral_checks_about_work']} oral checks asked pupils to explain their "
                  "own work in their own words.",
            "ar": f"{oral['oral_checks_about_work']} تحققًا شفهيًا طلب من الطلاب شرح أعمالهم "
                  "بكلماتهم."})
    parent = self_review.get("domains") and next(
        (c for d in self_review["domains"] for c in d["criteria"] if c["code"] == "4.4"), None)
    if parent:
        pr = parent["rasikh_evidence"].get("parent_reports", {})
        facts["11"].append({
            "en": f"Parent reports after each period: {pr.get('setting', 'off')}.",
            "ar": f"تقارير أولياء الأمور بعد كل فترة: {pr.get('setting', 'off')}."})
    if fu.get("hidden") is None:
        facts["12"].append({
            "en": f"{fu['not_yet']} pupil-standard gaps were found; {fu['rechecked']} were "
                  f"checked again and {fu['moved_on']} moved on.",
            "ar": f"رُصدت {fu['not_yet']} فجوة بين طالب ومعيار؛ أُعيد التحقق من "
                  f"{fu['rechecked']} وتقدّم {fu['moved_on']}."})
    plan = load_plan()
    out = []
    for sec in plan["sections"]:
        out.append({"code": sec["code"], "en": sec["en"], "ar": sec["ar"],
                    "drafted_by_rasikh": sec["drafted"],
                    "rasikh_facts": facts.get(sec["code"], []) if sec["drafted"] else [],
                    "school_text": entries.get(sec["code"], "")})
    return out


def _subject_name(code: str, lang: str) -> str:
    from app.modules.standards import subjects

    try:
        s = subjects.get(code)
    except subjects.UnknownSubject:
        return code
    return s.name_ar if lang == "ar" else s.name_en


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{round(x * 100)}%"


def not_evidence(rows: Sequence[Row]) -> int:
    """Results on placeholder standards: recorded for the teacher, never in a figure."""
    return sum(1 for r in rows if not r.reportable)


def _any(rows: Any, *keys: str) -> bool:
    return any(r.get(k) for r in rows or () for k in keys)


def holds_evidence(key: str, value: Any) -> bool:
    """Whether a section holds anything yet. A section that exists but is empty (a school in its
    first week) is a gap, never evidence. Figures hidden for small groups still count: the
    school holds the evidence, the pack only keeps the number back."""
    if not value:
        return False
    match key:
        case "coverage":
            return any(_any(p.get("grades"), "standards_with_results") for p in value)
        case "attainment_over_periods":
            return _any(value, "school")
        case "progress":
            return _any(value, "matched_pupils")
        case "support_loop":
            return (any((value.get("support_plans") or {}).values())
                    or _any(value.get("by_period"), "with_catch_up_focus", "rechecked"))
        case "parent_reports":
            return bool(value.get("periods_with_reports"))
        case "self_review_actions":
            return bool(value.get("criteria_with_actions"))
        case "supervised_coverage":
            return _any(value, "standards_with_supervised_evidence")
        case _:
            return True


def _held_sections(rows: Sequence[Row], sections: dict[str, Any]) -> set[str]:
    judged = [r for r in rows if r.reportable]
    held = {k for k in ("supervised_coverage", "supervised_outcomes", "reported_by_source")
            if holds_evidence(k, sections[k])}
    if any(r.outcome is Outcome.NOT_YET for r in judged):
        held.add("follow_up")
    if any(r.kind is Kind.ORAL and r.explained is not None for r in judged):
        held.add("oral_explanations")
    return held


def build(rows: Sequence[Row], *, roster: dict[tuple[str, int], int],
          standards_in_grade: dict[tuple[str, int], int], min_n: int,
          self_review: dict[str, Any], connected: dict[str, dict[str, Any]],
          header: dict[str, Any], cmap: CriteriaMap, events: Sequence[Event] = (),
          levels: dict[str, int] | None = None, plan_text: dict[str, str] | None = None,
          checklist: dict[str, tuple[str, str]] | None = None) -> dict[str, Any]:
    """The pack as one JSON document. `self_review` is WS5's pack (criteria and the school's
    own words); `connected` holds sections from other streams, by key."""
    sections: dict[str, Any] = {
        "supervised_coverage": coverage(rows, roster, standards_in_grade, min_n),
        "supervised_outcomes": outcomes(rows, min_n),
        "follow_up": follow_ups(rows, min_n),
        "oral_explanations": oral_explanations(rows, min_n),
        "reported_by_source": reported_by_source(events, min_n),
    }
    by_criterion: dict[str, list[str]] = defaultdict(list)
    held_here = _held_sections(rows, sections)
    for key, meta in cmap.sections.items():
        for code in meta["criteria"] if key in held_here else ():
            by_criterion[code].append(key)
    for key, sec in connected.items():
        if sec.get("status") != "connected" or not sec.get("has_evidence"):
            continue
        for code in sec.get("criteria", ()):
            by_criterion[code].append(key)
    criteria = []
    for d in self_review.get("domains", ()):
        for c in d["criteria"]:
            reports = sorted(k for k, v in c.get("rasikh_evidence", {}).items()
                             if holds_evidence(k, v))
            held = reports + sorted(by_criterion.get(c["code"], []))
            lv = (levels or {}).get(c["code"])
            criteria.append({
                "domain": d["code"], "code": c["code"], "en": c["en"], "ar": c["ar"],
                "reports_evidence": reports,
                "b7_and_connected_evidence": sorted(by_criterion.get(c["code"], [])),
                # Gaps shown (LIC-1): a criterion Rasikh holds nothing for says so, so the
                # school brings its own evidence (observations, interviews, records).
                "gap": not held,
                "school_level": lv,
                "school_judgement": c.get("judgement", ""),
                "school_actions": c.get("actions", ""),
            })
    cl = load_checklist()
    answers = checklist or {}
    return {
        **header,
        "submission": {"en": "Rasikh prepares; the school reviews and submits. Nothing is sent "
                             "to the ministry automatically.",
                       "ar": "راسخ يُعِدّ؛ والمدرسة تراجع وتقدّم. لا يُرسل شيء إلى الوزارة "
                             "تلقائيًا."},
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
        "criteria_count": len(criteria),
        "gaps": [c["code"] for c in criteria if c["gap"]],
        "school_rating": school_rating(criteria, levels or {}, cmap),
        "school_plan": {"label_en": load_plan()["label_en"], "label_ar": load_plan()["label_ar"],
                        "source": load_plan()["source"], "version": load_plan()["version"],
                        "sections": plan_drafts(sections, self_review, plan_text or {})},
        "regulatory_checklist": {
            "version": cl["version"], "source": cl["source"], "label_en": cl["label_en"],
            "label_ar": cl["label_ar"],
            "areas": [{"code": a["code"], "en": a["en"], "ar": a["ar"], "items": [
                {**i, "status": answers.get(i["code"], ("not_started", ""))[0],
                 "note": answers.get(i["code"], ("not_started", ""))[1]} for i in a["items"]]}
                for a in cl["areas"]]},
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
    """Flat rows for a spreadsheet: section, subject, grade, figure, value."""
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
    for row in content["sections"].get("reported_by_source", []):
        for k2, v2 in (row["by_source"] or {"hidden": row["hidden"]}).items():
            yield ["reported_by_source", row["subject"], "", k2, _cell(v2)]
    for c in content.get("criteria", []):
        yield ["criterion", "", "", f"{c['code']}.gap", _cell(c["gap"])]
        yield ["criterion", "", "", f"{c['code']}.school_level", _cell(c["school_level"])]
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
