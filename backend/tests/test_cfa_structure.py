"""CFA course structure: learning paths, lesson outlines, formula sheets, flashcards, mock forms."""

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.modules.learn import lessons as lesson_module

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/bank/cfa"))
import build_structure as bs  # noqa: E402

LEVELS = ("cfa-l1", "cfa-l2", "cfa-l3")


def read(level: str, rel: str) -> dict:
    return json.loads((ROOT / "content" / level / rel).read_text())


def skills(level: str) -> dict[str, dict]:
    return {s["skill_id"]: s for s in read(level, "blueprint/skills.json")["skills"]}


def share(w: str) -> tuple[float, float]:
    lo, hi = w.rstrip("%").split("-")
    return float(lo), float(hi)


def test_generated_files_are_current() -> None:
    out = subprocess.run(  # noqa: S603 - fixed arguments, our own script
        [sys.executable, str(ROOT / "scripts/bank/cfa/build_structure.py"), "--check"],
        capture_output=True, text=True, cwd=ROOT / "backend")
    assert out.returncode == 0, out.stderr[-500:]


@pytest.mark.parametrize("level", LEVELS)
def test_learning_path_places_every_skill_once(level: str) -> None:
    path = read(level, "learning_path.json")
    sk = skills(level)
    placed = [s for sub in path["subjects"] for u in sub["units"] for s in u["skills"]]
    assert sorted(placed) == sorted(sk), "each skill must appear in exactly one unit"
    for sub in path["subjects"]:
        for u in sub["units"]:
            assert u["skills"] and all(sk[s]["section"] == sub["id"] for s in u["skills"])
            assert u["title"] and u["summary"]
    ids = [u["id"] for sub in path["subjects"] for u in sub["units"]]
    assert len(ids) == len(set(ids))
    assert path["study_order"] == [s["id"] for s in path["subjects"]]
    assert set(path["study_order"]) == {s["section"] for s in sk.values()}


def test_level_three_marks_the_three_pathways() -> None:
    path = read("cfa-l3", "learning_path.json")
    assert path["pathways_choose_one"] is True
    assert {s["id"] for s in path["subjects"] if s.get("pathway")} == {"PMP", "PMK", "PWP"}
    assert read("cfa-l1", "learning_path.json")["pathways_choose_one"] is False


@pytest.mark.parametrize("level", LEVELS)
def test_lessons_pass_the_real_lesson_validator_and_are_never_approved(level: str) -> None:
    folder = ROOT / "content" / level / "lessons"
    loaded = lesson_module.load_all(folder)
    sk = skills(level)
    assert {item.skill_id for item in loaded} == set(sk)
    for item in loaded:
        assert item.status in ("draft", "skeleton")  # unreviewed until a person approves it
        assert item.unreviewed
        assert any(b["type"] == "checkpoint" for b in item.blocks)


def test_level_one_worked_examples_come_from_checked_families() -> None:
    with_example = 0
    for path in (ROOT / "content/cfa-l1/lessons").glob("*.json"):
        data = json.loads(path.read_text())
        for b in data["blocks"]:
            if b["type"] == "worked_example":
                with_example += 1
                assert b["answer"] and b["steps"][-1].startswith("Computed in code")
    assert with_example >= 25


@pytest.mark.parametrize("level", LEVELS)
def test_formula_examples_are_recomputed_and_cross_checked(level: str) -> None:
    sheet = read(level, "formula_sheet.json")["formulas"]
    sk = skills(level)
    assert len({f["formula_id"] for f in sheet}) == len(sheet)
    for f in sheet:
        assert f["skill_id"] in sk and sk[f["skill_id"]]["section"] == f["topic"]
        ex = f["example"]
        got = bs.evaluate(ex["compute"], ex["given"])
        assert math.isclose(got, ex["result"], rel_tol=1e-6, abs_tol=1e-9), f["name"]
        if "cross_check" in ex:
            other = bs.evaluate(ex["cross_check"], ex["given"], with_fm=True)
            assert math.isclose(got, other, rel_tol=1e-7, abs_tol=1e-9), f["name"]
        assert f["expression"] and f["use"]


def test_formula_sheets_cover_most_topics_and_have_independent_checks() -> None:
    for level, minimum in (("cfa-l1", 8), ("cfa-l2", 8), ("cfa-l3", 4)):
        sheet = read(level, "formula_sheet.json")["formulas"]
        assert len({f["topic"] for f in sheet}) >= minimum
    l1 = read("cfa-l1", "formula_sheet.json")["formulas"]
    assert sum(1 for f in l1 if "cross_check" in f["example"]) >= 9


def test_a_known_formula_value_is_right() -> None:
    l1 = {f["name"]: f for f in read("cfa-l1", "formula_sheet.json")["formulas"]}
    fv = l1["Future value of a lump sum"]["example"]["result"]
    assert fv == pytest.approx(1628.894627, rel=1e-7)
    assert l1["Loan payment"]["example"]["result"] == pytest.approx(1199.1010, rel=1e-6)
    bsm = {f["name"]: f for f in read("cfa-l2", "formula_sheet.json")["formulas"]}
    assert bsm["Black-Scholes-Merton call"]["example"]["result"] == pytest.approx(10.4506, abs=1e-4)


@pytest.mark.parametrize("level", LEVELS)
def test_flashcards_are_well_formed(level: str) -> None:
    decks = read(level, "flashcard_source/decks.json")
    sk = skills(level)
    ids, fronts = [], []
    for deck in decks["decks"]:
        assert deck["cards"], deck["deck_id"]
        for c in deck["cards"]:
            ids.append(c["card_id"])
            fronts.append((c["skill_id"], c["front"]))
            assert c["skill_id"] in sk and sk[c["skill_id"]]["section"] == deck["topic"]
            assert c["kind"] in ("concept", "formula")
            assert len(c["front"]) > 8 and len(c["back"]) > 8
    assert len(ids) == len(set(ids)) and len(fronts) == len(set(fronts))
    assert decks["status"] == "draft"


def test_every_level_one_topic_has_a_deck_of_concept_cards() -> None:
    decks = {d["topic"]: d for d in read("cfa-l1", "flashcard_source/decks.json")["decks"]}
    assert len(decks) == 10
    for d in decks.values():
        assert any(c["kind"] == "concept" for c in d["cards"])


def test_level_one_mock_matches_the_official_shape() -> None:
    mock = read("cfa-l1", "blueprint/mock_forms.json")
    ranges = {t: share(w) for t, w in mock["topic_ranges"].items()}
    total: dict[str, int] = {}
    for s in mock["forms"][0]["sessions"]:
        assert sum(s["topic_counts"].values()) == s["questions"] == 90 and s["minutes"] == 135
        for t, n in s["topic_counts"].items():
            total[t] = total.get(t, 0) + n
    assert sum(total.values()) == 180
    for t, n in total.items():
        lo, hi = ranges[t]
        assert lo <= 100 * n / 180 <= hi, (t, n)


def test_level_two_mock_has_22_sets_of_four_within_one_set_of_each_range() -> None:
    mock = read("cfa-l2", "blueprint/mock_forms.json")
    form = mock["forms"][0]
    assert sum(form["item_sets"].values()) == 22
    assert [s["item_sets"] for s in form["sessions"]] == [11, 11]
    assert all(s["questions"] == 44 and s["minutes"] == 132 for s in form["sessions"])
    for t, n in form["item_sets"].items():
        lo, hi = share(mock["topic_ranges"][t])
        # a set is 4.5 points of the exam, so one set is the smallest step the weights can follow
        assert lo - 100 / 22 <= 100 * n / 22 <= hi + 100 / 22, (t, n)


def test_level_three_mock_has_the_official_mix_for_every_pathway() -> None:
    mock = read("cfa-l3", "blueprint/mock_forms.json")
    assert [f["pathway"] for f in mock["forms"]] == ["PMP", "PMK", "PWP"]
    for form in mock["forms"]:
        s1, s2 = form["sessions"]
        assert s1["item_sets"] + s2["item_sets"] == 11 and s1["essay_sets"] + s2["essay_sets"] == 11
        assert {s1["item_sets"], s1["essay_sets"]} == {5, 6}
        assert s1["points"] == s2["points"] == 132  # 11 sets x 12 points per session
        topics = (s1["item_set_topics"] + s2["item_set_topics"]
                  + s1["essay_set_topics"] + s2["essay_set_topics"])
        assert topics.count(form["pathway"]) == 7  # 30-35% of 22 sets
        assert {t for t in topics} <= {"AA", "PC", "PM", "DRM", "ETH", form["pathway"]}


def test_no_generated_text_names_prep_providers() -> None:
    banned = re.compile(r"\b(schweser|kaplan|wiley|analystprep|mark meldrum|bionic turtle)\b", re.I)
    for level in LEVELS:
        for rel in ("formula_sheet.json", "flashcard_source/decks.json", "learning_path.json"):
            assert not banned.search((ROOT / "content" / level / rel).read_text())
        for p in (ROOT / "content" / level / "lessons").glob("*.json"):
            assert not banned.search(p.read_text())


def test_registry_places_every_cfa_level_in_the_catalogue_grid_and_keeps_it_unlisted() -> None:
    from app.modules.curriculum import exams

    for code in LEVELS:
        e = exams.get(code)
        assert e.stage == "profession" and e.subject == "finance"
        assert e.stage in exams.STAGES
        assert e.status == "planned" and not e.listed  # stays hidden until the content is proper
    assert all(e.stage in exams.STAGES for e in exams.all_exams())
