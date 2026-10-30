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
    "Algebra": 350,
    "Advanced Math": 400,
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
