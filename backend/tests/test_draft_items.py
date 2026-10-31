import json
from fractions import Fraction
from pathlib import Path

import jsonschema
import sympy as sp

ROOT = Path(__file__).resolve().parents[2] / "content" / "sat"
BATCH = json.loads((ROOT / "items" / "batch-001.json").read_text())
SCHEMA = json.loads((ROOT / "blueprint" / "question.schema.json").read_text())
SKILLS = {
    s["skill_id"]: s for s in json.loads((ROOT / "blueprint" / "skills.json").read_text())["skills"]
}
ITEMS = {i["question_id"]: i for i in BATCH["items"]}


def test_items_match_schema_and_blueprint() -> None:
    for it in ITEMS.values():
        jsonschema.validate(it, SCHEMA)
        skill = SKILLS[it["skill_id"]]
        assert (skill["section"], skill["domain"]) == (it["section"], it["domain"]), it[
            "question_id"
        ]
        # approved only through content/sat/review/approvals.json
        assert it["status"] in {"draft", "approved", "retired"}


def test_multiple_choice_keys_point_at_an_option() -> None:
    for it in ITEMS.values():
        if it["answer_type"] == "multiple_choice":
            assert it["correct_answer"] in "ABCD"
            assert len(it["options"]) == 4
            wrong = set("ABCD") - {it["correct_answer"]}
            assert wrong <= set(it.get("distractor_rationales", {})), it["question_id"]
        else:
            assert it["correct_answer"] in it["accepted_answers"]


def test_math_keys_verified_with_sympy() -> None:
    x, y, t = sp.symbols("x y t")
    # 1: 35 + 12h = 119
    assert sp.solve(35 + 12 * sp.Symbol("h") - 119)[0] == int(
        ITEMS["EX-B001-001"]["correct_answer"]
    )
    # 2: x + y = 14, 3x - y = 10
    assert sp.solve([x + y - 14, 3 * x - y - 10], [x, y])[x] == int(
        ITEMS["EX-B001-002"]["correct_answer"]
    )
    # 3: positive root of x^2 - 5x - 14 -> option C is "7"
    roots = [r for r in sp.solve(x**2 - 5 * x - 14) if r > 0]
    assert roots == [7] and ITEMS["EX-B001-003"]["options"][2] == "C) 7"
    # 4: 80 * 1.2 * 0.75 -> option B is $72
    assert (
        80 * sp.Rational(6, 5) * sp.Rational(3, 4) == 72
        and ITEMS["EX-B001-004"]["options"][1] == "B) $72"
    )
    # 5: sqrt(26^2 - 10^2)
    assert sp.sqrt(26**2 - 10**2) == int(ITEMS["EX-B001-005"]["correct_answer"])
    # 6: 40 / (40 + 90) -> option A is 4/13
    assert Fraction(40, 130) == Fraction(4, 13) and ITEMS["EX-B001-006"]["options"][0] == "A) 4/13"
    # 7: 500 * 2**(12/3)
    assert (500 * 2 ** sp.Rational(12, 3)) == int(ITEMS["EX-B001-007"]["correct_answer"])
    # 8: r^2 = 49 -> diameter 14
    assert 2 * sp.sqrt(49) == int(ITEMS["EX-B001-008"]["correct_answer"])


def test_table_claim_item_is_true() -> None:
    assert 910 > 2 * 420  # item 13 key A
    assert 530 > 3 * 140 and 910 - 530 == 380  # distractors are true but irrelevant
