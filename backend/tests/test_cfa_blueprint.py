"""CFA Level I planning blueprint: structure, weights and provider rules stay consistent."""
import json
from pathlib import Path

BP = Path(__file__).resolve().parents[2] / "content" / "cfa-l1" / "blueprint"


def load(name: str) -> dict:
    return json.loads((BP / name).read_text())


def test_structure_totals() -> None:
    st = load("test_structure.json")
    assert [s["questions"] for s in st["sections"]] == [90, 90]
    assert [s["minutes"] for s in st["sections"]] == [135, 135]
    assert st["total_questions"] == 180 and st["total_minutes"] == 270
    assert all(s["answer_options"] == 3 for s in st["sections"])
    assert st["unverified"]


def test_every_topic_has_skills_and_weights() -> None:
    topics = {t["code"]: t for t in load("official_profile.json")["topics"]}
    assert len(topics) == 10
    skills = load("skills.json")["skills"]
    ids = [s["skill_id"] for s in skills]
    assert len(ids) == len(set(ids))
    assert {s["skill_id"].split("-")[1] for s in skills} == set(topics)
    lo = sum(int(t["weight_2027_pct"].split("-")[0]) for t in topics.values())
    hi = sum(int(t["weight_2027_pct"].split("-")[1]) for t in topics.values())
    assert lo <= 100 <= hi
    for s in skills:
        assert s["authoring"]["common_distractor_patterns"]


def test_cfa_stays_planned_and_unlisted_and_curriculum_is_prohibited() -> None:
    reg = json.loads((BP.parents[1] / "exams.json").read_text())
    cfa = next(e for e in reg["exams"] if e["id"] == "cfa-l1")
    assert cfa["status"] == "planned" and cfa["listed"] is False
    src = {s["id"]: s["status"] for s in load("source_register.json")["sources"]}
    assert src["cfai-curriculum"] == "prohibited"
    assert "Learning Outcome" not in (BP / "skills.json").read_text().split('"note"')[0]
