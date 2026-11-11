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


def test_every_item_is_a_valid_candidate() -> None:
    assert len(ITEMS) >= 250
    for it in ITEMS:
        jsonschema.validate(it, SCHEMA)
        assert it["status"] in {"draft", "approved"}  # see content/sat/review/approvals.json
        assert it["tier"] in {"exam_grade_candidate", "exam_grade"}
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
        figure_alt = it.get("figure", {}).get("alt_text", "")
        key = (it.get("stimulus", ""), it["stem"], tuple(it.get("options", [])), figure_alt)
        assert key not in keys, it["question_id"]
        keys.add(key)


def test_blank_present_where_a_completion_is_asked() -> None:
    for it in ITEMS:
        # A word-in-context item on a quoted public-domain passage asks what one of its words
        # means instead, so the quotation stays word for word.
        if it["stem"].startswith("As used in the text, what does the word"):
            assert it["provenance"] == "licensed_open", it["question_id"]
            continue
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


# The Fable review found the key was often the longest, most specific option. No key may exceed
# 1.25x the longest other option when the distractors are long enough for length to matter.
# Three older items are still outside it; rewrite them and shrink this set (it may never grow).
KEY_LENGTH_EXCEPTIONS = {
    "EX-RW-EOI2-0018", "EX-RW-IAI2-0021", "EX-RW-IAI3-0020",
}


def test_key_is_never_much_longer_than_every_distractor() -> None:
    offenders = set()
    for it in ITEMS:
        opts = [o[3:] for o in it["options"]]
        c = "ABCD".index(it["correct_answer"])
        longest_wrong = max(len(o) for i, o in enumerate(opts) if i != c)
        if longest_wrong >= 25 and len(opts[c]) > 1.25 * longest_wrong:
            offenders.add(it["question_id"])
    assert offenders <= KEY_LENGTH_EXCEPTIONS, sorted(offenders - KEY_LENGTH_EXCEPTIONS)


def test_transition_options_share_one_punctuation_form() -> None:
    for it in ITEMS:
        if it["skill_id"] == "RW-EOI-01":
            ends = {o.rstrip().endswith(",") for o in it["options"]}
            assert len(ends) == 1, it["question_id"]


def test_every_item_says_where_its_difficulty_came_from() -> None:
    for it in ITEMS:
        basis = it["validation_results"]["difficulty_basis"]
        assert basis in {"reviewed", "author"}, it["question_id"]
        if basis == "reviewed":
            assert 1 <= it["difficulty_initial"] <= 7


def test_review_errata_all_apply_and_bump_the_version() -> None:
    sys.path.insert(0, str(REPO / "scripts" / "bank"))
    import rw_errata  # type: ignore[import-not-found]

    by_id = {it["question_id"]: it for it in ITEMS}
    assert set(rw_errata.ERRATA) <= set(by_id)
    for qid in rw_errata.ERRATA:
        assert by_id[qid]["version"] >= 2, qid


def test_wrong_transition_rationales_are_specific() -> None:
    boilerplate = "Signals a different logical relationship than the one in the text."
    plain = [it["question_id"] for it in ITEMS if it["skill_id"] == "RW-EOI-01"
             and boilerplate in it["distractor_rationales"].values()]
    assert len(plain) <= 10, plain


def test_synthesis_items_use_full_sentence_options() -> None:
    synth = [it for it in ITEMS if it["skill_id"] == "RW-EOI-02"]
    assert len(synth) >= 28
    for it in synth:
        # full sentences: about 15 words or more; easy items (difficulty 2-3) are shorter by design
        floor = 10 if it["difficulty_initial"] <= 3 else 15
        assert all(len(o[3:].split()) >= floor for o in it["options"]), it["question_id"]
        assert it["stimulus"].count("\n- ") >= 3, it["question_id"]


def test_generation_is_reproducible() -> None:
    sys.path.insert(0, str(REPO / "scripts" / "bank"))
    import gen_rw  # type: ignore[import-not-found]

    fresh = [it for items in gen_rw.build().values() for it in items]
    key = lambda i: i["question_id"]  # noqa: E731
    assert sorted(fresh, key=key) == sorted(ITEMS, key=key)


def test_open_licence_items_name_a_usable_registered_source() -> None:
    register = json.loads((REPO / "content/sat/blueprint/source_register.json").read_text())
    usable = {s["id"] for s in register["sources"] if s.get("id") and s["status"] == "usable"}
    open_items = [it for it in ALL if it["provenance"] == "licensed_open"]
    assert open_items
    for it in open_items:
        assert it.get("license_source") in usable, it["question_id"]
        declaration = it["copyright_declaration"].lower().replace("-", " ")
        assert "public domain" in declaration, it["question_id"]
