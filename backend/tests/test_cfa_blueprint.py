"""CFA blueprints: structure facts, unique skill ids, and weights that make sense."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2] / "content"


def load(level: str, name: str) -> dict:
    return json.loads((ROOT / level / "blueprint" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("level", ["cfa-l1", "cfa-l2", "cfa-l3"])
def test_skill_ids_are_unique_and_prefixed(level: str) -> None:
    ids = [s["skill_id"] for s in load(level, "skills.json")["skills"]]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("CFA" + level[-1] + "-") for i in ids)


def test_module_counts_match_the_2027_outlines() -> None:
    assert len(load("cfa-l1", "skills.json")["skills"]) == 102
    assert len(load("cfa-l2", "skills.json")["skills"]) == 51
    l3 = load("cfa-l3", "skills.json")["skills"]
    assert len([s for s in l3 if "pathway" not in s]) == 28
    assert {s["pathway"] for s in l3 if "pathway" in s} == {
        "portfolio-management", "private-markets", "private-wealth"}


def test_level1_sessions_add_up_to_the_exam() -> None:
    t = load("cfa-l1", "test_structure.json")
    assert sum(s["questions"] for s in t["sessions"]) == t["total_questions"] == 180
    assert sum(s["minutes"] for s in t["sessions"]) == t["total_minutes"] == 270
    topics = [x for s in t["sessions"] for x in s["topics"]]
    assert sorted(topics) == sorted(w["topic"] for w in t["topic_weights"])
    assert t["options_per_question"] == 3


def test_level2_and_3_structure() -> None:
    t2 = load("cfa-l2", "test_structure.json")
    assert t2["item_sets"] * t2["questions_per_item_set"] == t2["total_questions"] == 88
    assert t2["scored_item_sets"] + t2["unscored_trial_item_sets"] == t2["item_sets"]
    t3 = load("cfa-l3", "test_structure.json")
    assert t3["item_sets"] == t3["essay_sets"] == 11 and t3["total_minutes"] == 264
    assert len(t3["pathways"]) == 3


@pytest.mark.parametrize("level", ["cfa-l1", "cfa-l2"])
def test_weight_midpoints_are_close_to_100(level: str) -> None:
    total = sum(w["midpoint"] for w in load(level, "test_structure.json")["topic_weights"])
    assert 95 <= total <= 105


def test_level3_core_plus_pathway_midpoints_make_about_100() -> None:
    core = sum(w["midpoint"] for w in load("cfa-l3", "test_structure.json")["topic_weights"])
    assert 62 <= core <= 68  # core is 65-70%; the pathway adds 30-35%


def test_registry_lists_all_three_levels_as_planned_and_unlisted() -> None:
    exams = {e["id"]: e for e in json.loads((ROOT / "exams.json").read_text())["exams"]}
    for key in ("cfa-l1", "cfa-l2", "cfa-l3"):
        assert exams[key]["status"] == "planned" and exams[key]["listed"] is False
        assert "CFA Institute" in exams[key]["disclaimer"]
