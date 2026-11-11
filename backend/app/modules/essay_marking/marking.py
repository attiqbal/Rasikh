"""Combine numeric checks and marker judgements into a mark. Deterministic given the judgements.

Rules, from how CFA Institute describes its constructed-response grading and from candidate-facing
guidance (see docs/product/CFA.md, section "How CFA grades"):
- content only: spelling and style earn nothing
- a correct number alone earns full credit for its item
- a justification does not count if its determination was wrong (`requires`)
- list questions count only the first N items asked for (`group_limits`)
- a contradicted statement earns nothing
- working shown can earn partial credit (method points) when the number is wrong
"""

import re
from collections.abc import Sequence
from typing import Protocol

from app.modules.essay_marking.models import (
    Judgement,
    MarkResult,
    PointResult,
    Rubric,
    RubricPoint,
)
from app.modules.essay_marking.numbers import number_matches


class Marker(Protocol):
    version: str

    def judge(
        self, rubric: Rubric, points: Sequence[RubricPoint], answer: str
    ) -> list[Judgement]: ...


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def evidence_is_quoted(evidence: str, answer: str) -> bool:
    """The evidence must be a verbatim quote of at least 3 characters from the answer."""
    e = _norm(evidence).strip("\"'")
    return len(e) >= 3 and e in _norm(answer)


def mark_answer(rubric: Rubric, answer: str, markers: Sequence[Marker]) -> MarkResult:
    if not markers:
        raise ValueError("at least one marker is required")
    prose = [p for p in rubric.points if p.kind == "concept"]
    per_marker: list[dict[str, Judgement]] = []
    for marker in markers:
        verdicts = marker.judge(rubric, prose, answer) if prose else []
        per_marker.append({j.point_id: j for j in verdicts})

    awarded: dict[str, PointResult] = {}

    # 1. numbers, by code
    for p in rubric.points:
        if p.kind != "numeric":
            continue
        ok = number_matches(answer, float(p.value or 0.0), p.tolerance, p.percent)
        awarded[p.id] = PointResult(point_id=p.id, awarded=ok, points=p.points if ok else 0,
                                    reason="number matches" if ok else "number not found")
    for p in rubric.points:
        if p.kind == "numeric" and p.bare_number_full_credit and awarded[p.id].awarded:
            for q in rubric.points:
                if q.item == p.item and not awarded.get(q.id, PointResult(
                        point_id=q.id, awarded=False, points=0, reason="")).awarded:
                    awarded[q.id] = PointResult(point_id=q.id, awarded=True, points=q.points,
                                                reason="correct number earns the whole item")

    # 2. prose points: every marker must agree and quote the learner's own words
    candidates: list[tuple[RubricPoint, Judgement, bool]] = []
    for p in prose:
        if p.id in awarded and awarded[p.id].awarded:
            continue
        js = [m.get(p.id) for m in per_marker]
        valid = [j is not None and j.awarded and not j.contradicted
                 and evidence_is_quoted(j.evidence, answer) for j in js]
        first = next((j for j in js if j is not None and j.awarded), None)
        if all(valid):
            candidates.append((p, js[0] or Judgement(point_id=p.id, awarded=True), False))
        elif any(valid):
            awarded[p.id] = PointResult(point_id=p.id, awarded=False, points=0,
                                        reason="markers disagreed; lower mark taken",
                                        uncertain=True,
                                        evidence=(first.evidence if first else ""))
        else:
            awarded[p.id] = PointResult(point_id=p.id, awarded=False, points=0,
                                        reason="no quoted evidence")

    # list limits: only the first N judged items in a group count
    by_group: dict[str, list[tuple[RubricPoint, Judgement, bool]]] = {}
    for c in candidates:
        if c[0].group:
            by_group.setdefault(c[0].group, []).append(c)
    dropped: set[str] = set()
    for group, items in by_group.items():
        limit = rubric.group_limits.get(group)
        if limit is not None:
            items.sort(key=lambda c: c[1].position)
            dropped.update(c[0].id for c in items[limit:])
    for p, j, _ in candidates:
        if p.id in dropped:
            awarded[p.id] = PointResult(point_id=p.id, awarded=False, points=0,
                                        reason="beyond the number of items asked for")
        else:
            awarded[p.id] = PointResult(point_id=p.id, awarded=True, points=p.points,
                                        reason="evidence quoted", evidence=j.evidence)

    # 3. dependencies, resolved until stable
    changed = True
    while changed:
        changed = False
        for p in rubric.points:
            r = awarded[p.id]
            if r.awarded and p.requires and not awarded[p.requires].awarded:
                awarded[p.id] = PointResult(point_id=p.id, awarded=False, points=0,
                                            reason=f"needs {p.requires}, which was not earned")
                changed = True

    results = [awarded[p.id] for p in rubric.points]
    return MarkResult(
        rubric_id=rubric.rubric_id,
        marker_versions=[m.version for m in markers],
        total=sum(r.points for r in results),
        max_points=rubric.max_points,
        results=results,
        uncertain=any(r.uncertain for r in results),
    )
