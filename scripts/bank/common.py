"""Shared helpers for deterministic, machine-verified item generators.

Every generated item records how its key was verified. Generators are seeded, so
re-running them reproduces the committed JSON exactly (checked in tests).
"""
from __future__ import annotations

import csv
import json
import random
import re
from fractions import Fraction
from pathlib import Path

from math_hints import HINTS

ROOT = Path(__file__).resolve().parents[2]
SKILLS = {
    s["skill_id"]: s
    for s in json.loads((ROOT / "content/sat/blueprint/skills.json").read_text())["skills"]
}
DECL = "Original Examutor item generated from a parametric template. Not copied from any College Board item."
NOW = "2026-10-30"
LETTERS = "ABCD"

NAMES = [
    "Maria", "Devon", "Priya", "Samir", "Lena", "Omar", "Chloe", "Tariq", "Hana", "Mateo",
    "Noor", "Elijah", "Aiko", "Bruno", "Zara", "Felix", "Imani", "Jonas", "Leila", "Mina",
    "Nikhil", "Olivia", "Pablo", "Quinn", "Rosa", "Sven", "Tess", "Uma", "Victor", "Wren",
]


def fmt(v: object) -> str:
    if isinstance(v, Fraction):
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return str(v)


def art(n: object) -> str:
    """'a' or 'an' for a number read aloud: an 8, an 11, an 18, an 80, but a 6, a 12, a 30."""
    t = str(n).lstrip("-")
    return "an" if t[:1] == "8" or t[:2] in ("11", "18") and (len(t) == 2 or not t[2].isdigit() or t[2] == "0") else "a"


def cf(c: int) -> str:
    """Coefficient string: 1 -> '', -1 -> '-'."""
    return "" if c == 1 else "-" if c == -1 else str(c)


def money(v: object) -> str:
    x = float(v)  # type: ignore[arg-type]
    return f"${x:,.0f}" if abs(x - round(x)) < 1e-9 else f"${x:,.2f}"


class Maker:
    """Builds items for one skill and tracks a running counter and stems seen."""

    def __init__(self, skill_id: str, tag: str, seed: int):
        self.skill_id = skill_id
        self.skill = SKILLS[skill_id]
        self.tag = tag
        self.rng = random.Random(seed)
        self.items: list[dict] = []
        self.seen: set[str] = set()
        # Share of integer-answer typed items emitted as multiple choice instead (set per skill by the runner).
        self.mc_rate = 0.0
        self.crng = random.Random(seed * 7919 + 13)

    def _base(self, diff: int, atype: str, stem: str, correct: str, expl: str, stimulus: str | None, figure: dict | None = None):
        d = dict(
            question_id=f"EX-{self.tag}-{len(self.items) + 1:04d}", version=1, status="draft",
            section=self.skill["section"], domain=self.skill["domain"], skill_id=self.skill_id,
            difficulty_initial=diff, answer_type=atype, stem=stem, correct_answer=correct,
            explanation=expl, provenance="original_ai_assisted", copyright_declaration=DECL,
            author="Claude (AI-assisted, machine-verified)", estimated_time_seconds=60 + 15 * (diff // 2),
            created_at=NOW, updated_at=NOW, tier="drill",
        )
        if stimulus:
            d["stimulus"] = stimulus
        if figure:
            d["figure"] = figure
        if self.skill["section"] == "math":
            d["calculator_allowed"] = True
        return d

    def mc(self, diff, stem, correct, wrongs, expl, vf=fmt, stimulus=None, verified="sympy", figure=None):
        """wrongs: list of (value, rationale). Returns True if added. A figure is part of the item's identity."""
        key = (stimulus or "") + "|" + stem + ("|" + figure["alt_text"] if figure else "")
        c = vf(correct)
        seen_vals = {c}
        picked = []
        for v, why in wrongs:
            s = vf(v)
            if s not in seen_vals:
                seen_vals.add(s)
                picked.append((s, why))
            if len(picked) == 3:
                break
        if key in self.seen or len(picked) < 3:
            return False
        self.seen.add(key)
        pos = self.rng.randrange(4)
        opts = [p[0] for p in picked]
        opts.insert(pos, c)
        d = self._base(diff, "multiple_choice", stem, LETTERS[pos], expl, stimulus, figure)
        d["options"] = [f"{LETTERS[i]}) {o}" for i, o in enumerate(opts)]
        rats = {}
        wi = 0
        for i in range(4):
            if i != pos:
                rats[LETTERS[i]] = picked[wi][1]
                wi += 1
        d["distractor_rationales"] = rats
        d["validation_results"] = {"key_verified_by": verified}
        self.items.append(d)
        return True

    def _auto_wrongs(self, a: int) -> list[tuple[int, str]]:
        """Plausible numeric distractors for an integer key (generic slips, not item-specific).

        No option sits within 2 of the key: a cluster of near values gives the answer away. The three
        near-key slots are named error models instead (misplaced decimal, copied digits swapped, wrong
        scale factor). The list keeps its length and order so the shuffle below draws the same random
        numbers as before, which keeps every other item in the bank unchanged.
        """
        ten = (a * 10, "Ten times the correct value: misplaced the decimal point.") if a else (70, "Ten times the correct value: misplaced the decimal point.")
        rev = int(str(abs(a))[::-1]) * (1 if a >= 0 else -1)
        if abs(a) >= 10 and abs(rev - a) > 2:
            swap = (rev, "Swapped the digits when copying the answer.")
        else:
            swap = (a * 5 if a else 50, "Five times the correct value: scaled by the wrong factor.")
        triple = (a * 3 if a else 30, "Three times the correct value: scaled by the wrong factor.")
        quad4 = (a * 4 if a else 40, "Four times the correct value: scaled by the wrong factor.")
        c: list[tuple[int, str]] = [
            ten, swap, triple, quad4,
            (2 * a, "Double the correct value: skipped a division by 2."),
        ]
        if a != 0:
            c.append((-a, "Right size, wrong sign."))
        if a % 2 == 0 and a != 0:
            c.append((a // 2, "Half the correct value: divided one time too many."))
        if a not in (0, 1, -1):
            c.append((a * a, "Squared the answer instead of stopping."))
        self.crng.shuffle(c)
        return c

    def spr(self, diff, stem, answer, expl, extra=(), stimulus=None, verified="sympy", figure=None):
        key = (stimulus or "") + "|" + stem + ("|" + figure["alt_text"] if figure else "")
        if key in self.seen:
            return False
        if self.mc_rate and isinstance(answer, int) and not isinstance(answer, bool) and self.crng.random() < self.mc_rate:
            # Draw the answer position from crng so converting an item never shifts the main stream:
            # item numbering stays identical to the typed-only bank that reviewers already saw.
            main_rng, self.rng = self.rng, self.crng
            try:
                ok = self.mc(diff, stem, answer, self._auto_wrongs(answer), expl, stimulus=stimulus, verified=verified, figure=figure)
            finally:
                self.rng = main_rng
            if ok:
                self.items[-1]["validation_results"]["distractors"] = "auto-generated numeric slips; not item-specific"
            return ok
        self.seen.add(key)
        a = fmt(answer)
        d = self._base(diff, "student_produced_response", stem, a, expl, stimulus, figure)
        acc = [a, *extra]
        if isinstance(answer, int):
            acc.append(f"{answer}.0")
        # Only forms a student can type: digits with one "." or "/", up to 5 characters (6 with a minus sign).
        typable = [x for x in acc if re.fullmatch(r"-?[0-9]*[./]?[0-9]*", x) and len(x) <= (6 if x.startswith("-") else 5)]
        d["accepted_answers"] = list(dict.fromkeys([a, *typable]))
        d["validation_results"] = {"key_verified_by": verified}
        self.items.append(d)
        return True

    def run(self, templates: list, target: int):
        """Cycle through templates until target items exist (bounded attempts)."""
        n = len(templates)
        attempts = 0
        while len(self.items) < target and attempts < target * 60:
            template = templates[attempts % n]
            before = len(self.items)
            template(self)
            for item in self.items[before:]:
                # Items from one template are near-clones: form assembly must not draw two of them.
                item["clone_group"] = f"{self.skill_id}:{template.__name__}"
                item["hints"] = list(HINTS[template.__name__])
                item["solution_steps"] = with_answer(split_steps(item["explanation"]), key_text(item))
            attempts += 1
        if len(self.items) < target:
            raise RuntimeError(f"{self.skill_id}: only {len(self.items)}/{target} unique items")
        del self.items[target:]
        return self.items


_NOT_PROSE = {"sqrt", "sin", "cos", "tan", "log", "ln", "pi", "abs", "cot", "sec", "csc"}


def _sentence_case(part: str) -> str:
    """Capitalise a step only when it opens with an ordinary word; a variable or function name keeps its case."""
    first = re.match(r"[A-Za-z]+", part)
    if first and len(first.group()) >= 2 and first.group().lower() not in _NOT_PROSE and first.group()[0].islower():
        return part[0].upper() + part[1:]
    return part


def split_steps(explanation: str) -> list[str]:
    """One line per sentence of the worked solution (the explanation already goes step by step)."""
    steps = [s.strip() for s in re.split(r"(?<=[.?])\s+(?=[A-Z(])", explanation) if s.strip()]
    if len(steps) == 1:
        # A one-sentence explanation still has a method and a result: split at the colon or ", so".
        parts = [p.strip() for p in re.split(r":\s+|,\s+so\s+", steps[0].rstrip(".")) if p.strip()]
        if len(parts) > 1:
            steps = [_sentence_case(p) + ("." if not p.endswith(".") else "") for p in parts]
    return steps


def key_text(item: dict) -> str:
    """The correct answer as the student would read it (the option text for multiple choice)."""
    if item["answer_type"] != "multiple_choice":
        return str(item["correct_answer"])
    option = next(o for o in item["options"] if o.startswith(item["correct_answer"] + ")"))
    return option[3:]


def with_answer(steps: list[str], answer: str) -> list[str]:
    """Make sure the last step reaches the answer, adding a closing line when the explanation stops short."""
    boundary = rf"(?<![\w/.-]){re.escape(answer)}(?![\w/])"
    if re.search(boundary, steps[-1]):
        return steps
    return [*steps, f"So the answer is {answer}."]


def write_batch(path: Path, batch: str, items: list[dict], note: str) -> None:
    path.write_text(json.dumps(dict(batch=batch, status="draft_ai_assisted", note=note, items=items),
                               indent=1, ensure_ascii=False))


VERSIONS_FILE = Path(__file__).resolve().parent / "item_versions.json"


def apply_versions(items: list[dict]) -> list[dict]:
    """Raise each item to the version recorded in item_versions.json (written by bump_versions.py).

    Published questions are immutable, so any edit to an item's content must ship as a new version.
    """
    pinned = json.loads(VERSIONS_FILE.read_text()) if VERSIONS_FILE.exists() else {}
    for it in items:
        it["version"] = max(it["version"], pinned.get(it["question_id"], 0))
    return items


APPROVALS_FILE = ROOT / "content/sat/review/approvals.json"


def load_approvals() -> dict:
    return json.loads(APPROVALS_FILE.read_text()) if APPROVALS_FILE.exists() else {"items": {}}


def load_approval_records() -> list[dict]:
    """Every approval record in content/sat/review (approvals.json, then approvals-<date>.json)."""
    files = sorted(APPROVALS_FILE.parent.glob("approvals*.json"), key=lambda f: (f.name != APPROVALS_FILE.name, f.name))
    return [json.loads(f.read_text()) for f in files]


def apply_approvals(items: list[dict]) -> list[dict]:
    """Stamp `approved` on every item whose current version appears in an approval record in content/sat/review.

    A record names the exact version a reviewer approved. An edit moves the item to a new version (bump_versions.py),
    so the record no longer matches and the item goes back to draft until it is reviewed again (invariant 4).
    """
    records = load_approval_records()
    for it in items:
        rec = next((r for r in records if r["items"].get(it["question_id"]) == it["version"]), None)
        if rec is None:
            continue
        it["status"] = "approved"
        it["reviewer"] = rec["reviewer"]
        it["validation_results"]["approval"] = {
            "approval_id": rec["approval_id"], "date": rec["date"], "method": rec["method_id"], "provisional": True}
        if it.get("tier") == "exam_grade_candidate" and not it.get("clone_group"):
            it["tier"] = "exam_grade"  # individually written and independently solved; provisional until pilot statistics
    return items


def par(v: int) -> str:
    """A number as an operand: negatives in parentheses, so subtraction never prints '- -3'."""
    return f"({v})" if v < 0 else str(v)


def quad(b: int, c: int) -> str:
    """x^2 + bx + c without zero terms, unit coefficients or double signs."""
    out = "x^2"
    if b:
        out += f" {'+' if b > 0 else '-'} {'' if abs(b) == 1 else abs(b)}x"
    if c:
        out += f" {'+' if c > 0 else '-'} {abs(c)}"
    return out


MATH_TRAP_SHEET = ROOT / "content/sat/review/math_trap_mapping.csv"


def rationale_pattern(text: str) -> str:
    """A wrong-answer rationale with its numbers replaced by #, as in the trap mapping sheet."""
    return re.sub(r"-?\d+(?:[./]\d+)*", "#", text.strip())


def apply_math_traps(items: list[dict]) -> list[dict]:
    """Tag each wrong option of a Math multiple-choice item with its reviewed trap code (m-*).

    The code comes from the reviewed column of content/sat/review/math_trap_mapping.csv
    (PERSONALIZED_LEARNING 4.1 A). An item is tagged only when every wrong option's rationale has a
    reviewed code, so no item is ever half tagged; a rationale missing from the sheet raises, so a new
    template cannot ship untagged by accident.
    """
    with MATH_TRAP_SHEET.open(newline="") as fh:
        reviewed = {r["pattern"]: r["reviewed_code"] for r in csv.DictReader(fh) if r["reviewed_code"]}
    for it in items:
        rats = it.get("distractor_rationales") or {}
        if it["answer_type"] != "multiple_choice" or not rats:
            continue
        missing = [why for why in rats.values() if rationale_pattern(why) not in reviewed]
        if missing:
            raise KeyError(f"{it['question_id']}: no reviewed trap code for {missing}; "
                           "run scripts/traps/math_trap_mapping.py propose and review the new rows")
        it["distractor_traps"] = {letter: reviewed[rationale_pattern(why)]
                                  for letter, why in sorted(rats.items())}
    return items
