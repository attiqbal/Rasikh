"""Shared helpers for the GRE and GMAT item banks (stage 5 content scale-up, 2026-11-09).

Two kinds of item are built here:

* generated (`tier: drill`): a parametric template draws numbers from a seeded random generator
  and computes the key with exact arithmetic (`fractions.Fraction`), brute-force enumeration or
  sampling. The template id is stored in `clone_group` and in `validation_results.check`.
* written (`tier: exam_grade_candidate`): hand-written verbal and reasoning items. Their keys are
  the author's and need an independent blind solve before review.

Everything is `draft`. Nothing here may be marked reviewed: `difficulty_basis` stays `author`, so
the engine never serves these in a scored mock until a person approves them (invariant 1, 4).
Re-running `build.py` reproduces the committed JSON byte for byte (checked in tests).
"""
from __future__ import annotations

import json
import math
import random
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
NOW = "2026-11-09"
LETTERS = "ABCDEF"
BODY = {"gre": "ETS GRE", "gmat": "GMAC GMAT"}
QC_OPTIONS = [
    "A) Quantity A is greater.",
    "B) Quantity B is greater.",
    "C) The two quantities are equal.",
    "D) The relationship cannot be determined from the information given.",
]
DS_OPTIONS = [
    "A) Statement (1) ALONE is sufficient, but statement (2) alone is not sufficient.",
    "B) Statement (2) ALONE is sufficient, but statement (1) alone is not sufficient.",
    "C) BOTH statements TOGETHER are sufficient, but NEITHER statement ALONE is sufficient.",
    "D) EACH statement ALONE is sufficient.",
    "E) Statements (1) and (2) TOGETHER are NOT sufficient.",
]


def skills(exam: str) -> dict[str, dict[str, Any]]:
    path = ROOT / "content" / exam / "blueprint" / "skills.json"
    return {s["skill_id"]: s for s in json.loads(path.read_text())["skills"]}


def F(x: Any, d: Any = None) -> Fraction:
    if d is not None:
        return Fraction(x, d)
    return x if isinstance(x, Fraction) else Fraction(x)


def num(v: Any) -> str:
    """Display form of an exact number: 7, -3/4, 2.5 (only for terminating decimals asked for)."""
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    return f"{v.numerator}/{v.denominator}"


def dec(v: Any, places: int = 2) -> str:
    """Decimal display of an exact value that terminates within `places` digits."""
    v = F(v)
    scaled = v * 10**places
    if scaled.denominator != 1:
        raise ValueError(f"{v} does not terminate in {places} places")
    s = f"{scaled.numerator / 10**places:.{places}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def terminates(v: Any, places: int = 2) -> bool:
    return (F(v) * 10**places).denominator == 1


def money(v: Any) -> str:
    v = F(v)
    if v.denominator == 1:
        return f"${v.numerator:,}"
    cents = (v * 100 + F(1, 2)) // 1  # half a cent rounds up, exactly (float formatting rounded 496.125 down)
    return f"${float(F(cents, 100)):,.2f}"


def is_prime(n: int) -> bool:
    return n > 1 and all(n % p for p in range(2, int(n**0.5) + 1))


PRIMES = [p for p in range(2, 200) if is_prime(p)]


def accepted_forms(v: Any) -> list[str]:
    """Equivalent typed forms of an exact numeric answer (the marker compares exact values)."""
    v = F(v)
    out = [num(v)]
    if v.denominator != 1 and terminates(v, 4):
        out.append(dec(v, 4))
    if v.denominator == 1:
        out.append(f"{v.numerator}.0")
    return out


_UNIT_PLURALS = "hours|minutes|days|weeks|months|years|miles|meters|kilometers|dollars|units|students|times|liters|gallons|pages|books|tickets"


def tidy(text: str) -> str:
    """Clean template output: 1x -> x, 2^1 -> 2, "1 hours" -> "1 hour" (audit 2026-11-11)."""
    if not text:
        return text
    text = re.sub(r"(?<![\w.^/)])1([xyn])\b", r"\1", text)
    text = re.sub(r"(?<=\d)\^1\b(?!\.\d)", "", text)
    return re.sub(rf"(?<![\d.])\b1 ({_UNIT_PLURALS})\b", lambda m: "1 " + m.group(1)[:-1], text)


@dataclass
class Q:
    """What a template returns. `answer` is exact; `wrong` holds plausible wrong values."""
    diff: int
    stem: str
    explanation: str
    answer: Any = None
    wrong: list[Any] = field(default_factory=list)
    kind: str = "num"          # num | text | qc | ms | ds | seq
    show: Callable[[Any], str] = num
    steps: list[str] = field(default_factory=list)
    stimulus: str | None = None
    options: list[str] | None = None      # text kinds: options without letters, correct first
    correct: list[int] | None = None      # ms: indexes into options that are correct
    key: str | None = None                # qc / ds / seq: the letter key
    extra: dict[str, Any] = field(default_factory=dict)
    sort_options: bool = True
    time: int | None = None
    check: str = "exact arithmetic"
    lo: Any = None                        # smallest value an option may take
    hi: Any = None                        # largest value an option may take


def lettered(opts: Sequence[str]) -> list[str]:
    return [f"{LETTERS[i]}) {o}" for i, o in enumerate(opts)]


def pad_distractors(answer: Fraction, wrong: Iterable[Any], n: int, rng: random.Random) -> list[Fraction]:
    out: list[Fraction] = []
    for w in wrong:
        w = F(w)
        if w != answer and w not in out:
            out.append(w)
    step = max(1, abs(answer.numerator // answer.denominator) // 10) if answer else 1
    k = 1
    while len(out) < n:
        for cand in (answer + k * step, answer - k * step):
            if cand != answer and cand not in out and len(out) < n and (cand >= 0 or answer < 0):
                out.append(cand)
        k += 1
    rng.shuffle(out)
    return out[:n]


def balanced_values(ans: Fraction, wrong: Iterable[Any], n: int, rng: random.Random,
                    show: Callable[[Any], str], lo: Any = None, hi: Any = None) -> list[Fraction]:
    """n option values in ascending order with the key at a random position (so keys are spread
    over A-E) and every option displaying differently."""
    wrong = [F(w) for w in wrong if (lo is None or F(w) >= lo) and (hi is None or F(w) <= hi)]
    allow_neg = ans < 0 or any(F(w) < 0 for w in wrong) or (lo is not None and lo < 0)
    raw_show = show

    def show(v: Any) -> str:  # a value that cannot be displayed is never offered
        try:
            return raw_show(v)
        except (ValueError, ZeroDivisionError):
            return f"<{v}>"
    shown = {show(ans), *(f"<{F(w)}>" for w in wrong)}
    pool: list[Fraction] = []
    for w in wrong:
        w = F(w)
        if w != ans and show(w) not in shown and (allow_neg or w >= 0):
            pool.append(w)
            shown.add(show(w))
    rng.shuffle(pool)
    lows = [w for w in pool if w < ans]
    highs = [w for w in pool if w > ans]
    if ans.denominator == 1:
        step = Fraction(max(1, abs(ans.numerator) // 10))
    else:
        step = Fraction(1, ans.denominator) if ans.denominator <= 12 else abs(ans) / 10
    def grow(side: list[Fraction], sign: int, need: int) -> None:
        k = 1
        while len(side) < need and k < 60:
            cand = ans + sign * k * step
            k += 1
            if (allow_neg or cand > 0 or (lo is not None and cand >= lo)) and (lo is None or cand >= lo) and (hi is None or cand <= hi):
                if show(cand) not in shown and cand not in side and not show(cand).startswith("<"):
                    side.append(cand)
                    shown.add(show(cand))
    target = rng.randrange(n)
    grow(lows, -1, target)
    if len(lows) < target:
        target = len(lows)
    grow(highs, 1, n - 1 - target)
    if len(highs) < n - 1 - target:
        grow(lows, -1, n - 1 - len(highs))
        target = n - 1 - min(len(highs), n - 1)
    chosen = sorted(lows, reverse=True)[:target] + sorted(highs)[:n - 1 - target]
    assert len(chosen) == n - 1, (ans, wrong)
    return sorted([ans, *chosen])


class Bank:
    """Collects items for one exam and one output file."""

    def __init__(self, exam: str, seed: int, gen_tag: str = "G", written_tag: str = "W"):
        self.exam = exam
        self.written_tag = written_tag
        self.gen_tag = gen_tag  # id letter for generated items, unique per bank file
        self.skills = skills(exam)
        self.rng = random.Random(seed)
        self.items: list[dict[str, Any]] = []
        self.counters: dict[tuple[str, str], int] = {}
        self.seen: dict[str, set[str]] = {}

    def _id(self, skill_id: str, kind: str) -> str:
        n = self.counters.get((skill_id, kind), 0) + 1
        self.counters[(skill_id, kind)] = n
        return f"{skill_id}-{kind}{n:03d}"

    def base(self, skill_id: str, diff: int, answer_type: str, stem: str, key: str,
             explanation: str, *, written: bool, group: str | None = None) -> dict[str, Any]:
        sk = self.skills[skill_id]
        assert 1 <= diff <= 7, (skill_id, diff)
        if written:
            decl = f"Original text written for Examutor. Not copied or closely paraphrased from any {BODY[self.exam]} material or prep book."
            author, tier = "Claude (AI-assisted draft)", "exam_grade_candidate"
            checked = "author key; needs an independent blind solve and subject review"
        else:
            decl = f"Original Examutor item generated from a parametric template. Not copied from any {BODY[self.exam]} material or prep book."
            author, tier = "Claude (AI-assisted, machine-verified)", "drill"
            checked = "computed in scripts/bank/gre_gmat"
        item: dict[str, Any] = dict(
            question_id=self._id(skill_id, self.written_tag if written else self.gen_tag), version=1, status="draft",
            section=sk["section"], domain=sk["domain"], skill_id=skill_id,
            difficulty_initial=diff, answer_type=answer_type, stem=stem, correct_answer=key,
            explanation=explanation, provenance="original_ai_assisted",
            copyright_declaration=decl, author=author, tier=tier,
            created_at=NOW, updated_at=NOW,
            validation_results={"key_verified_by": checked, "difficulty_basis": "author"},
        )
        if group:
            item["clone_group"] = group
        self.items.append(item)
        return item

    # ---- generated items -------------------------------------------------------------------
    def emit(self, skill_id: str, q: Q, fmt: str, group: str, n_options: int = 5) -> dict[str, Any]:
        """Render a template result as `fmt`: ne (numeric entry), mc, qc, ms, ds, seq."""
        rng = self.rng
        extra: dict[str, Any] = dict(q.extra)
        if fmt == "ne":
            atype, key = "numeric_entry", num(q.answer)
            extra["accepted_answers"] = accepted_forms(q.answer)
        elif fmt == "mc" and q.kind == "num":
            ans = F(q.answer)
            if q.sort_options:
                values = balanced_values(ans, q.wrong, n_options, rng, q.show, q.lo, q.hi)
            else:
                values = [ans, *pad_distractors(ans, q.wrong, n_options - 1, rng)]
                rng.shuffle(values)
            atype = "multiple_choice"
            extra["options"] = lettered([q.show(v) for v in values])
            key = LETTERS[values.index(ans)]
        elif fmt == "mc" and q.kind == "text":
            assert q.options and len(set(q.options)) == len(q.options), q.stem
            opts = list(q.options)
            correct = opts[0]
            if q.sort_options:
                rng.shuffle(opts)
            atype = "multiple_choice"
            extra["options"] = lettered(opts)
            key = LETTERS[opts.index(correct)]
        elif fmt == "qc":
            assert q.key in "ABCD"
            atype, key = "quantitative_comparison", q.key
            extra["options"] = list(QC_OPTIONS)
        elif fmt == "ds":
            assert q.key in "ABCDE"
            atype, key = "data_sufficiency", q.key
            extra["options"] = list(DS_OPTIONS)
        elif fmt == "ms":
            assert q.options and q.correct and len(q.correct) < len(q.options)
            atype = "multi_select"
            extra["options"] = lettered(q.options)
            key = ",".join(LETTERS[i] for i in sorted(q.correct))
            extra.setdefault("select_count", "any")
        elif fmt in ("seq", "table_analysis", "two_part_analysis", "graphics_interpretation"):
            atype, key = q.extra.pop("answer_type"), q.key  # type: ignore[assignment]
            extra.pop("answer_type", None)
            if q.options:
                extra["options"] = lettered(q.options)
        else:
            raise ValueError(fmt)
        item = self.base(skill_id, q.diff, atype, tidy(q.stem), key, tidy(q.explanation),
                         written=False, group=group)
        if q.stimulus:
            item["stimulus"] = tidy(q.stimulus)
        if "options" in extra:
            extra["options"] = [tidy(o) for o in extra["options"]]
        item.update(extra)
        if q.steps:
            item["solution_steps"] = [tidy(x) for x in q.steps]
        item["validation_results"]["check"] = f"{group} ({q.check})"
        item["estimated_time_seconds"] = q.time or 60 + 15 * q.diff
        if self.skills[skill_id]["section"] in ("quantitative_reasoning", "data_insights"):
            item["calculator_allowed"] = self.exam == "gre" or skill_id.startswith("GM-DI")
        return item

    def run(self, skill_id: str, group: str, make: Callable[[random.Random], Q], fmt: str,
            variants: int = 3, n_options: int = 5, at_most: bool = False) -> int:
        """Emit `variants` distinct versions of one template (distinct stems). With `at_most`,
        a template with fewer distinct versions emits what it has instead of failing."""
        seen = self.seen.setdefault(group, set())
        made, tries = 0, 0
        while made < variants:
            tries += 1
            if at_most and tries >= 400:
                return made
            assert tries < 400, f"template {group} cannot make {variants} distinct variants"
            q = make(self.rng)
            sig = (q.stimulus or "") + q.stem + repr(q.options) + repr(q.answer) + repr(q.extra)
            if sig in seen:
                continue
            seen.add(sig)
            self.emit(skill_id, q, fmt, group, n_options)
            made += 1
        return made

    # ---- written items ---------------------------------------------------------------------
    def written(self, skill_id: str, diff: int, answer_type: str, stem: str, key: str,
                explanation: str, **extra: Any) -> dict[str, Any]:
        item = self.base(skill_id, diff, answer_type, stem, key, explanation, written=True)
        item.update(extra)
        item.setdefault("estimated_time_seconds", 45 + 15 * diff)
        return item


def qc_key(pairs: Iterable[tuple[Any, Any]]) -> str:
    """QC key from (Quantity A, Quantity B) values over every case allowed by the conditions."""
    rel = set()
    for a, b in pairs:
        a, b = F(a), F(b)
        rel.add("A" if a > b else "B" if a < b else "C")
    if not rel:
        raise ValueError("no cases")
    return rel.pop() if len(rel) == 1 else "D"


def ds_key(domain: Iterable[Any], question: Callable[[Any], Any],
           s1: Callable[[Any], bool], s2: Callable[[Any], bool]) -> str:
    """Data sufficiency key by enumeration: a statement set is sufficient when every case it
    allows gives the same answer to the question."""
    cases = list(domain)

    def sufficient(pred: Callable[[Any], bool]) -> bool:
        answers = {question(c) for c in cases if pred(c)}
        if not answers:
            raise ValueError("statement allows no case")
        return len(answers) == 1

    one, two = sufficient(s1), sufficient(s2)
    both = sufficient(lambda c: s1(c) and s2(c))
    if one and two:
        return "D"
    if one:
        return "A"
    if two:
        return "B"
    return "C" if both else "E"


def gcd(a: int, b: int) -> int:
    return math.gcd(a, b)


def lcm(*xs: int) -> int:
    out = 1
    for x in xs:
        out = out * x // math.gcd(out, x)
    return out


def write_batch(path: Path, batch: str, note: str, items: list[dict[str, Any]]) -> str:
    text = json.dumps({"batch": batch, "status": "draft_ai_assisted", "note": note,
                       "items": items}, indent=1, ensure_ascii=False) + "\n"
    path.write_text(text)
    return text
