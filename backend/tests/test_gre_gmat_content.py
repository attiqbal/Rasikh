"""Content checks for the planned GRE and GMAT courses (seed batch and full banks)."""
import json
from pathlib import Path

import pytest

CONTENT = Path(__file__).resolve().parents[2] / "content"
EXAMS = ["gre", "gmat"]
OFFICIAL_ONLY_FIELDS = {"official_difficulty_bands"}


def load(exam: str, rel: str) -> dict:
    return json.loads((CONTENT / exam / rel).read_text())


def all_items(exam: str) -> list[dict]:
    """Every item file for the exam: seed batch plus the generated and written banks."""
    files = sorted((CONTENT / exam / "items").glob("*.json"))
    return [it for f in files for it in json.loads(f.read_text())["items"]]


def registry() -> dict:
    return {e["id"]: e for e in json.loads((CONTENT / "exams.json").read_text())["exams"]}


@pytest.mark.parametrize("exam", EXAMS)
def test_registered_live_and_listed(exam: str) -> None:
    entry = registry()[exam]
    assert entry["status"] == "live" and entry["listed"] is True  # live since 2026-11-12
    assert (CONTENT / entry["content_dir"]).is_dir()


@pytest.mark.parametrize("exam", EXAMS)
def test_skills_are_unique_prefixed_and_prerequisites_exist(exam: str) -> None:
    skills = load(exam, "blueprint/skills.json")["skills"]
    ids = [s["skill_id"] for s in skills]
    assert len(ids) == len(set(ids))
    sat_ids = {s["skill_id"] for s in load("sat", "blueprint/skills.json")["skills"]}
    assert not set(ids) & sat_ids  # skill ids are unique across exams
    for s in skills:
        assert set(s["prerequisites"]) <= set(ids)
        assert s["authoring"]["common_distractor_patterns"]
        assert not OFFICIAL_ONLY_FIELDS & set(s)


def test_gre_structure_matches_read_totals() -> None:
    st = load("gre", "blueprint/test_structure.json")
    aw, vr, qr = st["sections"]
    assert aw["minutes"] == 30
    for sec, qs, mins in ((vr, (12, 15), (18, 23)), (qr, (12, 15), (21, 26))):
        assert tuple(p["questions"] for p in sec["parts"]) == qs
        assert tuple(p["minutes"] for p in sec["parts"]) == mins
        assert sec["questions"] == sum(qs) and sec["minutes"] == sum(mins)
    assert st["total_minutes"] == sum(s["minutes"] for s in st["sections"])


def test_gmat_structure_matches_read_totals() -> None:
    st = load("gmat", "blueprint/test_structure.json")
    assert [s["questions"] for s in st["sections"]] == [21, 23, 20]
    assert all(s["minutes"] == 45 for s in st["sections"])
    assert st["total_questions"] == 64 and st["total_minutes"] == 135
    assert st["review_and_edit"]["max_edits"] == 3


@pytest.mark.parametrize("exam", EXAMS)
def test_no_unusable_source_is_marked_usable(exam: str) -> None:
    reg = load(exam, "blueprint/source_register.json")["sources"]
    assert not [r for r in reg if r["status"] == "usable"]
    assert any(r["status"] == "prohibited" for r in reg)


@pytest.mark.parametrize("exam", EXAMS)
def test_items_are_draft_original_and_well_formed(exam: str) -> None:
    skills = {s["skill_id"]: s for s in load(exam, "blueprint/skills.json")["skills"]}
    schema = load(exam, "blueprint/question.schema.json")
    types = set(schema["properties"]["answer_type"]["enum"])
    sections = set(schema["properties"]["section"]["enum"])
    items = all_items(exam)
    ids = [i["question_id"] for i in items]
    assert len(ids) == len(set(ids)) and items
    for it in items:
        assert set(schema["required"]) <= set(it), it["question_id"]
        assert it["status"] in ("draft", "approved", "retired")  # approved only via review records
        assert it["provenance"] == "original_ai_assisted"
        assert it["answer_type"] in types and it["section"] in sections
        assert it["skill_id"] in skills and it["domain"] == skills[it["skill_id"]]["domain"]
        assert it["section"] == skills[it["skill_id"]]["section"]
        assert 1 <= it["difficulty_initial"] <= 7
        letters = [o[0] for o in it.get("options", [])]
        assert letters == list("ABCDEF"[:len(letters)]), it["question_id"]
        if it["answer_type"] in ("multiple_choice", "quantitative_comparison", "data_sufficiency"):
            assert it["correct_answer"] in letters, it["question_id"]
        if it["answer_type"] == "multi_select":
            assert set(it["correct_answer"].split(",")) <= set(letters)
        if it["answer_type"] == "text_completion":
            for b, letter in zip(it["blanks"], it["correct_answer"].split("|"), strict=True):
                assert b["options"]["ABCDEF".index(letter)] == b["correct"]
        assert it["explanation"]


@pytest.mark.parametrize("exam", EXAMS)
def test_lessons_point_at_real_skills_and_are_released(exam: str) -> None:
    skills = {s["skill_id"] for s in load(exam, "blueprint/skills.json")["skills"]}
    files = sorted((CONTENT / exam / "lessons").glob("*.json"))
    assert files
    for f in files:
        d = json.loads(f.read_text())
        assert d["skill_id"] in skills
        if d["status"] == "approved":  # released 2026-12-03 (a later revision says so in `revision`)
            assert d["review_method"].startswith("owner-release-v1")
        else:  # new lessons stay hidden drafts until the owner releases them
            assert d["status"] == "draft" and d["version"] == 1
        assert any(b["type"] == "checkpoint" for b in d["blocks"])
