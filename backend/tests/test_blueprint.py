import json
from pathlib import Path

BP = Path(__file__).resolve().parents[2] / "content" / "sat" / "blueprint"


def load(name: str) -> dict:
    return json.loads((BP / name).read_text())


def test_skill_ids_unique_and_domains_match_structure() -> None:
    skills = load("skills.json")["skills"]
    ids = [s["skill_id"] for s in skills]
    assert len(ids) == len(set(ids))
    structure = load("test_structure.json")
    domains = {d for sec in structure["sections"] for d in sec["domains"]}
    assert {s["domain"] for s in skills} == domains


def test_prerequisites_exist_and_bands_valid() -> None:
    skills = load("skills.json")["skills"]
    ids = {s["skill_id"] for s in skills}
    for s in skills:
        assert set(s["prerequisites"]) <= ids
        assert s["official_difficulty_bands"], s["skill_id"]
        assert all(1 <= b["band"] <= 7 for b in s["official_difficulty_bands"])
        assert s["authoring"]["common_distractor_patterns"]


def test_structure_matches_verified_totals() -> None:
    st = load("test_structure.json")
    rw, math = st["sections"]
    assert (rw["questions"], math["questions"]) == (54, 44)
    assert st["total_questions"] == 98 and st["total_minutes"] == 134
    assert rw["minutes_per_module"] * 2 == rw["minutes"]
    assert math["minutes_per_module"] * 2 == math["minutes"]
    for sec in (rw, math):
        assert sec["questions_per_module"] * 2 == sec["questions"]
        assert sec["scored_per_module"] + sec["pretest_per_module"] == sec["questions_per_module"]


def test_no_unlicensed_source_is_usable() -> None:
    reg = load("source_register.json")["sources"]
    allowed = {"reference_only", "blocked_pending_provenance", "prohibited", "unconfirmed",
               "candidate_not_used", "usable"}
    assert {r["status"] for r in reg} <= allowed
    # A usable source needs an id, a URL and a written licence check; nothing else may be used.
    usable = {r["id"] for r in reg if r["status"] == "usable"}
    for r in reg:
        if r["status"] == "usable":
            assert r["url"] and "Checked 20" in r["detail"], r["source"]
    # Every item from an outside source must name a usable register entry and record its locator.
    items_dir = BP.parent / "items"
    for path in items_dir.glob("*.json"):
        for it in json.loads(path.read_text())["items"]:
            if it["provenance"] == "licensed_open":
                assert it["license_source"] in usable, it["question_id"]
                assert it["source_text"]["excerpt"] == "verbatim", it["question_id"]
