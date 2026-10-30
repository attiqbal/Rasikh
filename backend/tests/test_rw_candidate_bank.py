import json
import sys
from pathlib import Path

import jsonschema

REPO = Path(__file__).resolve().parents[2]
ITEMS_DIR = REPO / "content" / "sat" / "items"
SCHEMA = json.loads((REPO / "content/sat/blueprint/question.schema.json").read_text())


def load(pattern: str) -> list[dict]:
    items: list[dict] = []
    for f in sorted(ITEMS_DIR.glob(pattern)):
        items += json.loads(f.read_text())["items"]
    return items


ITEMS = load("rw-candidate-*.json")
ALL = load("*.json")


def test_every_item_is_a_valid_unapproved_candidate() -> None:
    assert len(ITEMS) >= 250
    for it in ITEMS:
        jsonschema.validate(it, SCHEMA)
        assert it["status"] == "draft"
        assert it["tier"] == "exam_grade_candidate"
        assert it["section"] == "reading_writing"
        assert "independent blind solve" in it["validation_results"]["key_verified_by"]


def test_multiple_choice_structure() -> None:
    for it in ITEMS:
        assert it["answer_type"] == "multiple_choice"
        texts = [o[3:] for o in it["options"]]
        assert len(set(texts)) == 4, it["question_id"]
        assert it["correct_answer"] in "ABCD"
        assert set(it["distractor_rationales"]) == set("ABCD") - {it["correct_answer"]}
        assert all(it["distractor_rationales"].values())


def test_ids_and_questions_are_unique_across_the_whole_bank() -> None:
    ids, keys = set(), set()
    for it in ALL:
        assert it["question_id"] not in ids, it["question_id"]
        ids.add(it["question_id"])
        key = (it.get("stimulus", ""), it["stem"], tuple(it.get("options", [])))
        assert key not in keys, it["question_id"]
        keys.add(key)


def test_blank_present_where_a_completion_is_asked() -> None:
    for it in ITEMS:
        if it["skill_id"] in {"RW-EOI-01", "RW-SEC-01", "RW-SEC-02", "RW-CAS-01"}:
            assert "_______" in it["stimulus"], it["question_id"]


def test_complete_the_statement_stems_have_a_statement_to_complete() -> None:
    asked = [it for it in ITEMS if "complete the statement" in it["stem"]]
    assert asked
    for it in asked:
        assert "_______" in it["stimulus"], it["question_id"]
        starts = [o[3:].split()[0] for o in it["options"]]
        capitalised = {"The", "A", "An", "In", "On", "After", "Although"}
        assert not capitalised & set(starts), it["question_id"]


def test_answer_positions_are_balanced() -> None:
    counts = {k: 0 for k in "ABCD"}
    for it in ITEMS:
        counts[it["correct_answer"]] += 1
    assert min(counts.values()) > len(ITEMS) * 0.15, counts


def test_correct_option_is_not_systematically_the_longest() -> None:
    # Known weakness: authors tend to make the key the longest option. Chance is about 25 percent.
    longest = 0
    for it in ITEMS:
        opts = [o[3:] for o in it["options"]]
        c = "ABCD".index(it["correct_answer"])
        if len(opts[c]) > max(len(o) for i, o in enumerate(opts) if i != c):
            longest += 1
    assert longest / len(ITEMS) < 0.40


# Known debt from the stress test against the official practice tests: the key is much
# longer than every other option. The ratchet may only go down; rewrite items and lower it.
EXTREME_KEY_LENGTH_ALLOWED = 51


def test_extreme_key_length_debt_does_not_grow() -> None:
    extreme = 0
    for it in ITEMS:
        opts = [o[3:] for o in it["options"]]
        c = "ABCD".index(it["correct_answer"])
        if len(opts[c]) > 1.5 * max(len(o) for i, o in enumerate(opts) if i != c):
            extreme += 1
    assert extreme <= EXTREME_KEY_LENGTH_ALLOWED, extreme


def test_synthesis_items_use_full_sentence_options() -> None:
    synth = [it for it in ITEMS if it["skill_id"] == "RW-EOI-02"]
    assert len(synth) >= 28
    for it in synth:
        assert all(len(o[3:].split()) >= 15 for o in it["options"]), it["question_id"]
        assert it["stimulus"].count("\n- ") >= 3, it["question_id"]


def test_generation_is_reproducible() -> None:
    sys.path.insert(0, str(REPO / "scripts" / "bank"))
    import gen_rw  # type: ignore[import-not-found]

    fresh = [it for items in gen_rw.build().values() for it in items]
    key = lambda i: i["question_id"]  # noqa: E731
    assert sorted(fresh, key=key) == sorted(ITEMS, key=key)
