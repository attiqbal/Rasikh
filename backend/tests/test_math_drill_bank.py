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
    "Algebra": 380,
    "Advanced Math": 580,
    "Problem-Solving and Data Analysis": 350,
    "Geometry and Trigonometry": 250,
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
        assert it["status"] == "draft" and it["tier"] == "drill"
        assert it["question_id"] not in ids
        ids.add(it["question_id"])
        key = (it.get("stimulus", ""), it["stem"])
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
