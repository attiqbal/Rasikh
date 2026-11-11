"""Evaluation harness for a marker: measures it against answers whose true marks are known.

Truth is built by construction: each gold answer is written to include or leave out named rubric
points, so the correct mark is known before marking. This tests that a marker applies OUR rubric
faithfully. It cannot show that our rubric matches how CFA Institute really grades; practice marks
say so and exam results reported by learners are the first real check.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from pydantic import BaseModel

from app.modules.essay_marking.marking import Marker, mark_answer
from app.modules.essay_marking.models import Rubric

EVAL_VERSION = "essay-eval-v1"


class GoldCase(BaseModel):
    case_id: str
    answer: str
    earned: list[str]  # rubric point ids this answer genuinely earns
    tags: list[str] = []  # gold, paraphrase, edit, adversarial, empty, other_language, ...


@dataclass(frozen=True)
class Gates:
    """Release gates. Proposed values, approved by Atif on 2026-11-11."""

    point_agreement: float = 0.95
    exact_total: float = 0.90
    within_one: float = 0.98
    kappa: float = 0.85
    stability: float = 0.97
    max_abs_bias: float = 0.1
    adversarial_wins: int = 0


@dataclass
class Report:
    point_agreement: float
    exact_total: float
    within_one: float
    kappa: float
    stability: float
    bias: float
    adversarial_wins: int
    cases: int
    failures: list[str] = field(default_factory=list)  # per-case problems
    gate_failures: list[str] = field(default_factory=list)  # gates not met

    def passes(self, gates: Gates | None = None) -> bool:
        gates = gates or Gates()
        checks = [
            (self.point_agreement >= gates.point_agreement, "point agreement"),
            (self.exact_total >= gates.exact_total, "exact total"),
            (self.within_one >= gates.within_one, "within one point"),
            (self.kappa >= gates.kappa, "kappa"),
            (self.stability >= gates.stability, "stability"),
            (abs(self.bias) <= gates.max_abs_bias, "bias"),
            (self.adversarial_wins <= gates.adversarial_wins, "adversarial cases"),
        ]
        self.gate_failures = [name for ok, name in checks if not ok]
        return not self.gate_failures


def cohen_kappa(pairs: Sequence[tuple[bool, bool]]) -> float:
    """Agreement between truth and marker on yes/no points, corrected for chance."""
    n = len(pairs)
    if n == 0:
        return 1.0
    both = sum(1 for t, m in pairs if t and m)
    neither = sum(1 for t, m in pairs if not t and not m)
    observed = (both + neither) / n
    pt = sum(1 for t, _ in pairs if t) / n
    pm = sum(1 for _, m in pairs if m) / n
    expected = pt * pm + (1 - pt) * (1 - pm)
    if expected == 1.0:
        return 1.0
    return (observed - expected) / (1 - expected)


def evaluate(rubric: Rubric, cases: Sequence[GoldCase], markers: Sequence[Marker],
             repeats: int = 5) -> Report:
    weight = {p.id: p.points for p in rubric.points}
    point_pairs: list[tuple[bool, bool]] = []
    prose_pairs: list[tuple[bool, bool]] = []
    prose_ids = {p.id for p in rubric.points if p.kind == "concept"}
    exact = within1 = stable = 0
    errors: list[int] = []
    wins = 0
    failures: list[str] = []
    for case in cases:
        truth_total = sum(weight[i] for i in case.earned)
        runs = [mark_answer(rubric, case.answer, markers) for _ in range(repeats)]
        first = runs[0]
        if all([r.point_id for r in x.results if r.awarded] ==
               [r.point_id for r in first.results if r.awarded] for x in runs):
            stable += 1
        diff = first.total - truth_total
        errors.append(diff)
        exact += diff == 0
        within1 += abs(diff) <= 1
        for r in first.results:
            pair = (r.point_id in case.earned, r.awarded)
            point_pairs.append(pair)
            if r.point_id in prose_ids:
                prose_pairs.append(pair)
        if "adversarial" in case.tags and first.total > truth_total:
            wins += 1
            failures.append(f"{case.case_id}: adversarial answer got {first.total}>{truth_total}")
        if diff != 0:
            failures.append(f"{case.case_id}: marked {first.total}, truth {truth_total}")
    n = max(len(cases), 1)
    report = Report(
        point_agreement=sum(1 for t, m in point_pairs if t == m) / max(len(point_pairs), 1),
        exact_total=exact / n,
        within_one=within1 / n,
        kappa=cohen_kappa(prose_pairs),
        stability=stable / n,
        bias=sum(errors) / n,
        adversarial_wins=wins,
        cases=len(cases),
        failures=failures,
    )
    return report
