import json
import re
import sys
from pathlib import Path

import jsonschema
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

REPO = Path(__file__).resolve().parents[2]
ITEMS_DIR = REPO / "content" / "sat" / "items"
SCHEMA = json.loads((REPO / "content/sat/blueprint/question.schema.json").read_text())
EXPECTED = {
    "Algebra": 524,
    "Advanced Math": 712,
    "Problem-Solving and Data Analysis": 544,
    "Geometry and Trigonometry": 355,
}


def load() -> list[dict]:
    items: list[dict] = []
    for f in sorted(ITEMS_DIR.glob("math-drill-*.json")):
        items += json.loads(f.read_text())["items"]
    return items


ITEMS = load()


def test_counts_per_domain_match_plan() -> None:
    got: dict[str, int] = {}
    for it in ITEMS:
        got[it["domain"]] = got.get(it["domain"], 0) + 1
    assert got == EXPECTED


def test_every_item_valid_draft_and_unique() -> None:
    ids, stems = set(), set()
    for it in ITEMS:
        jsonschema.validate(it, SCHEMA)
        assert it["status"] in {"draft", "approved"} and it["tier"] == "drill"
        assert it["question_id"] not in ids
        ids.add(it["question_id"])
        key = (it.get("stimulus", ""), it["stem"], it.get("figure", {}).get("alt_text", ""))
        assert key not in stems, it["question_id"]
        stems.add(key)


def test_multiple_choice_structure() -> None:
    for it in ITEMS:
        if it["answer_type"] == "multiple_choice":
            texts = [o[3:] for o in it["options"]]
            assert len(set(texts)) == 4, it["question_id"]
            assert it["correct_answer"] in "ABCD"
            assert set(it["distractor_rationales"]) == set("ABCD") - {it["correct_answer"]}
        else:
            assert it["correct_answer"] in it["accepted_answers"]


def test_no_formatting_artifacts() -> None:
    bad = re.compile(r"\b1x|\b1y|\+ -|- -|\bnan\b|None")
    for it in ITEMS:
        text = it["stem"] + " ".join(it.get("options", []))
        assert not bad.search(text), it["question_id"]


def test_equivalent_expression_items_have_exactly_one_equivalent_option() -> None:
    x = sp.Symbol("x", positive=True)
    tf = standard_transformations + (implicit_multiplication_application, convert_xor)

    def parse(s: str) -> sp.Expr:
        return parse_expr(s, local_dict={"x": x}, transformations=tf)

    checked = 0
    for it in ITEMS:
        if it["skill_id"] != "MATH-ADV-01" or it["answer_type"] != "multiple_choice":
            continue
        first = it["stem"].split("\n")[0]
        m = re.search(r"equivalent to (.*)\?$", first)
        if m:
            expr = m.group(1)
        elif "equivalent to the given sum" in it["stem"]:
            expr = first
        else:
            continue
        e = parse(expr)
        eq = [i for i, o in enumerate(it["options"]) if sp.simplify(parse(o[3:]) - e) == 0]
        assert eq == ["ABCD".index(it["correct_answer"])], it["question_id"]
        checked += 1
    assert checked > 100


def test_generation_is_reproducible() -> None:
    sys.path.insert(0, str(REPO / "scripts" / "bank"))
    import gen_math  # type: ignore[import-not-found]

    fresh = []
    for items in gen_math.build().values():
        fresh += items
    assert fresh == ITEMS or sorted(fresh, key=lambda i: i["question_id"]) == sorted(
        ITEMS, key=lambda i: i["question_id"]
    )


def test_typed_answer_share_is_near_the_official_share() -> None:
    typed = sum(1 for it in ITEMS if it["answer_type"] == "student_produced_response")
    assert typed / len(ITEMS) < 0.33, typed / len(ITEMS)


def test_harder_bands_exist() -> None:
    hard = [it for it in ITEMS if it["difficulty_initial"] >= 6]
    assert len(hard) >= 120
    assert {it["difficulty_initial"] for it in hard} == {6, 7}


def test_auto_distractor_items_are_labelled() -> None:
    labelled = [it for it in ITEMS if "distractors" in it.get("validation_results", {})]
    assert len(labelled) > 300
    for it in labelled:
        assert it["answer_type"] == "multiple_choice"


def _key_int(it: dict) -> int:
    if it["answer_type"] == "student_produced_response":
        return int(it["correct_answer"])
    return int(it["options"]["ABCD".index(it["correct_answer"])][3:])


def _coef(sign: str, mag: str) -> int:
    return (1 if sign == "+" else -1) * (int(mag) if mag else 1)


def test_hard_items_are_reverified_from_their_stems() -> None:
    x = sp.Symbol("x")
    seen = {"tangent": 0, "ratio": 0, "squares": 0}
    line = (r"The line y = (-?)(\d*)x \+ k and the parabola y = x\^2 ([+-]) (\d*)x ([+-]) (\d+) "
            r"intersect")
    ratio = (r"In the equation x\^2 - kx \+ (\d+) = 0, k is a positive constant. "
             r"One solution .* is (\d+) times")
    squares = (r"The solutions of the equation x\^2 - (\d+)x ([+-]) (\d+) = 0 "
               r"are p and q")
    for it in ITEMS:
        s = it["stem"]
        if m := re.match(line, s):
            mm = (-1 if m[1] else 1) * int(m[2] or 1)
            b, c = _coef(m[3], m[4]), _coef(m[5], m[6])
            disc = sp.discriminant(x**2 + (b - mm) * x + (c - _key_int(it)), x)
            assert disc == 0, it["question_id"]
            seen["tangent"] += 1
        elif m := re.match(ratio, s):
            roots = sp.solve(x**2 - _key_int(it) * x + int(m[1]), x)
            assert any(r * int(m[2]) in roots for r in roots), it["question_id"]
            seen["ratio"] += 1
        elif m := re.match(squares, s):
            r1, r2 = sp.solve(x**2 - int(m[1]) * x + _coef(m[2], m[3]), x)
            assert sp.simplify(r1**2 + r2**2 - _key_int(it)) == 0, it["question_id"]
            seen["squares"] += 1
    assert all(v > 5 for v in seen.values()), seen


ARTEFACTS = [r"- -\d", r"\+ -\d", r"\(\w - -", r"(?<![\w.^])1x\b", r"\+ 0(?![.\d])", r"\^1(?!\d)"]


def test_no_template_artefacts_in_what_students_see() -> None:
    """Signs like '(x - -8)', '+ (-5)', '1x', '+ 0' and 'x^10/1' are generator slips."""
    for it in ITEMS:
        shown = [it.get("stimulus", ""), it["stem"], *it.get("options", []), it["explanation"]]
        text = "\n".join([*shown, *it.get("distractor_rationales", {}).values()])
        for pat in ARTEFACTS:
            assert not re.search(pat, text), (it["question_id"], pat)
        assert not re.search(r"\+ \(-\d+\)", it["explanation"]), it["question_id"]
        options = it.get("options", [])
        assert not any(re.search(r"x\^\d+/\d+", o) for o in options), it["question_id"]
        if "line t" in it["explanation"]:
            assert "line t" in it["stem"], it["question_id"]


def test_square_minus_circle_options_are_never_negative() -> None:
    for it in ITEMS:
        if it["skill_id"] == "MATH-GEO-01" and "hole" in it["stem"]:
            for opt in it["options"]:
                m = re.fullmatch(r"[A-D]\) (\d+) - (\d+)pi", opt)
                if m:
                    assert int(m.group(1)) - int(m.group(2)) * 3.1416 > 0, (it["question_id"], opt)


def test_ticket_revenue_totals_are_reachable_with_whole_tickets() -> None:
    """A stated total must be payable with whole tickets of each type (not $101 from $14 and $4)."""
    pattern = re.compile(
        r"cost \$(\d+) for adults and \$(\d+) for students\. A total of \$(\d+) was collected"
    )
    seen = 0
    for it in ITEMS:
        found = pattern.search(it["stem"])
        if not found:
            continue
        seen += 1
        adult, student, total = map(int, found.groups())
        rest = [total - adult * n for n in range(1, total // adult + 1)]
        reachable = any(r > 0 and r % student == 0 for r in rest)
        assert reachable, (it["question_id"], it["stem"])
    assert seen >= 15


def _pi_multiple(text: str) -> sp.Rational:
    found = re.fullmatch(r"(\d*)pi(?:/(\d+))?", text)
    assert found, text
    return sp.Rational(int(found.group(1) or 1), int(found.group(2) or 1))


def test_arc_and_sector_options_never_exceed_the_whole_circle() -> None:
    arc = re.compile(r"circle has a radius of (\d+)\. What is the length of an arc")
    sector = re.compile(r"circle has a radius of (\d+)\. What is the area of a sector")
    checked = 0
    for it in ITEMS:
        for pattern, whole in ((arc, lambda r: 2 * r), (sector, lambda r: r * r)):
            found = pattern.search(it["stem"])
            if found:
                r = int(found.group(1))
                for option in it["options"]:
                    checked += 1
                    value = _pi_multiple(option[3:])
                    assert value <= whole(r), (it["question_id"], option)
    assert checked >= 60


def test_elimination_solutions_have_different_x_and_y() -> None:
    """If x = y, a student who swaps the variables still gets the key."""
    line = re.compile(r"(\d*)x ([+-]) (\d*)y = (-?\d+)")
    x, y = sp.symbols("x y")
    checked = 0
    for it in ITEMS:
        if it["skill_id"] != "MATH-ALG-04" or "meet at the point (x, y)" not in it["stem"]:
            continue
        eqs = []
        for text in it["stem"].splitlines()[:2]:
            a, sign, b, rhs = line.fullmatch(text).groups()  # type: ignore[union-attr]
            sgn = 1 if sign == "+" else -1
            eqs.append(sp.Eq(int(a or 1) * x + sgn * int(b or 1) * y, int(rhs)))
        sol = sp.solve(eqs, [x, y])
        assert sol[x] != sol[y], it["question_id"]
        checked += 1
    assert checked >= 10


def test_every_drill_item_names_its_clone_group() -> None:
    """Form assembly needs to know which items are near-clones of each other."""
    groups: dict[str, int] = {}
    for it in ITEMS:
        if it["tier"] != "drill":
            continue
        group = it.get("clone_group", "")
        assert group.startswith(f"{it['skill_id']}:"), (it["question_id"], group)
        groups[group] = groups.get(group, 0) + 1
    assert len(groups) >= 80


def _key_text(it: dict) -> str:
    if it["answer_type"] != "multiple_choice":
        return str(it["correct_answer"])
    return next(o for o in it["options"] if o.startswith(it["correct_answer"] + ")"))[3:]


def test_every_drill_item_has_a_hint_ladder_that_cannot_give_the_key() -> None:
    for it in ITEMS:
        if it["tier"] != "drill":
            continue
        hints = it.get("hints", [])
        assert len(hints) == 3 and all(h.strip() for h in hints), it["question_id"]
        # Hints are written once per template, so no hint may carry a number from the item.
        assert not any(re.search(r"\d", h) for h in hints), (it["question_id"], hints)
        key = _key_text(it)
        assert len(key) < 3 or key not in " ".join(hints), it["question_id"]


def test_solution_steps_end_at_the_answer() -> None:
    for it in ITEMS:
        if it["tier"] != "drill":
            continue
        steps = it.get("solution_steps", [])
        assert steps and all(s.strip() for s in steps), it["question_id"]
        assert _key_text(it) in steps[-1], (it["question_id"], steps[-1])


def test_hints_and_steps_are_not_shown_while_answering() -> None:
    """solution_steps contains the answer, so the student view must not carry it (invariant 1)."""
    from types import SimpleNamespace

    import pytest

    service = pytest.importorskip("app.modules.question_bank.service")
    if not hasattr(service, "SHOWN_FIELDS"):
        pytest.skip("needs the allow-list in question_bank.service; a deny-list would leak these")
    item = next(it for it in ITEMS if it["tier"] == "drill")
    qv = SimpleNamespace(question_id=item["question_id"], answer_type=item["answer_type"],
                         status="approved", content=item)
    shown = service.public_view(qv)  # type: ignore[arg-type]
    for field in ("hints", "solution_steps", "evidence_span", "correct_answer", "explanation"):
        assert field not in shown, field

