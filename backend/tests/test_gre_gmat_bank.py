"""The GRE and GMAT question banks: reproducible, keyed by code, covering every skill.

The banks are built by scripts/bank/gre_gmat/build.py. Maths keys are computed when the item
is generated; these tests check the committed files match the generator, every key has a
valid shape for its answer type, and each skill holds enough items for practice and mocks.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from app.modules.assessment import forms
from app.modules.scoring.marking import entry_problem, mark_typed

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"
SCRIPTS = ROOT / "scripts" / "bank" / "gre_gmat"
LETTERS = "ABCDEF"


def items(exam: str) -> list[dict]:
    files = sorted((CONTENT / exam / "items").glob("*.json"))
    return [it for f in files for it in json.loads(f.read_text())["items"]]


def skills(exam: str) -> list[dict]:
    return json.loads((CONTENT / exam / "blueprint/skills.json").read_text())["skills"]


def band(d: int) -> str:
    return "easy" if d <= 3 else "medium" if d <= 5 else "hard"


def test_committed_banks_match_the_generator() -> None:
    run = subprocess.run([sys.executable, str(SCRIPTS / "build.py"), "--check"],  # noqa: S603
                         capture_output=True, text=True, cwd=ROOT, timeout=300)
    assert run.returncode == 0, run.stdout + run.stderr


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_every_scored_skill_has_enough_items_across_bands(exam: str) -> None:
    pool = items(exam)
    by_skill = Counter(i["skill_id"] for i in pool)
    for s in skills(exam):
        if s["section"] == "analytical_writing":
            continue  # essay prompts live in content/gre/writing
        assert by_skill[s["skill_id"]] >= 15, s["skill_id"]
        bands = {band(i["difficulty_initial"]) for i in pool if i["skill_id"] == s["skill_id"]}
        assert len(bands) >= 2, s["skill_id"]


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_difficulty_stays_author_estimated_until_reviewed(exam: str) -> None:
    for it in items(exam):
        assert it["status"] in ("draft", "approved", "retired")
        if it["status"] == "approved":  # only via a recorded review
            assert it["validation_results"]["approval"]["provisional"] is True, it["question_id"]
            assert it["reviewer"] == "Atif (delegated, AI-verified)", it["question_id"]
        basis = (it.get("validation_results") or {}).get("difficulty_basis", "author")
        assert basis == "author", it["question_id"]


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_every_key_is_a_well_formed_entry_that_marks_correct(exam: str) -> None:
    for it in items(exam):
        t, key, qid = it["answer_type"], it["correct_answer"], it["question_id"]
        if t == "numeric_entry":
            assert entry_problem(t, key) is None, qid
            continue
        if blanks := it.get("blanks"):
            n_opts, parts = max(len(b["options"]) for b in blanks), len(blanks)
            for b, letter in zip(blanks, key.split("|"), strict=True):
                assert b["options"][LETTERS.index(letter)] == b["correct"], qid
        elif statements := it.get("statements"):
            n_opts, parts = 2, len(statements)
        elif columns := it.get("columns"):
            n_opts, parts = len(it["options"]), len(columns)
        else:
            n_opts, parts = len(it["options"]), 1
        assert entry_problem(t, key, n_opts, parts) is None, qid
        assert mark_typed(t, key.lower(), key), qid


def test_gre_option_keys_are_spread_across_letters() -> None:
    keys = Counter(i["correct_answer"] for i in items("gre")
                   if i["answer_type"] == "multiple_choice" and len(i["options"]) == 5)
    total = sum(keys.values())
    assert all(keys[c] / total < 0.32 for c in "ABCDE"), keys


def test_data_sufficiency_keys_use_every_answer() -> None:
    keys = Counter(i["correct_answer"] for i in items("gmat")
                   if i["answer_type"] == "data_sufficiency")
    assert set(keys) == set("ABCDE") and max(keys.values()) / sum(keys.values()) < 0.4


def test_multi_source_arithmetic_rechecks() -> None:
    sys.path.insert(0, str(SCRIPTS))
    from di_written import MSR_CHECKS, MSR_SETS  # type: ignore[import-not-found]

    sets = {s[0]: s for s in MSR_SETS}
    for (set_id, q), (computed, expected) in MSR_CHECKS.items():
        assert computed == pytest.approx(expected), (set_id, q)
        _, key, _, explanation = sets[set_id][2][q][1:5]
        text = (key + " " + explanation).replace(",", "")
        shown = {f"{expected:g}", f"{expected:.2f}"}
        assert any(v in text for v in shown), (set_id, q)  # the checked number is the one taught


def test_gre_blueprint_band_mix_matches_the_engine() -> None:
    bp = json.loads((CONTENT / "gre/blueprint/form_blueprint.json").read_text())
    for sec in bp["sections"]:
        for part in sec.get("parts", []):
            mix = part["band_mix"]
            assert (mix["easy"], mix["medium"], mix["hard"]) == forms.MIX[part["variant"]]


def test_gre_bank_holds_several_forms_without_near_clones() -> None:
    bp = json.loads((CONTENT / "gre/blueprint/form_blueprint.json").read_text())
    need = bp["pool_needs"]["per_form_per_section"]
    forms_wanted = bp["pool_needs"]["target_forms_without_reuse"]
    for section in ("verbal_reasoning", "quantitative_reasoning"):
        pool = [i for i in items("gre") if i["section"] == section]
        per_band: dict[str, set[str]] = {"easy": set(), "medium": set(), "hard": set()}
        for i in pool:  # the engine allows one item per near-clone signature per form
            sig = re.sub(r"\d+", "#", (i.get("stimulus") or "") + i["stem"])[:160]
            per_band[band(i["difficulty_initial"])].add(sig)
        for b, n in need.items():
            assert len(per_band[b]) >= n, (section, b)
        assert sum(len(v) for v in per_band.values()) >= 42 * forms_wanted, section


def test_issue_prompts_are_original_and_released() -> None:
    d = json.loads((CONTENT / "gre/writing/issue_prompts.json").read_text())
    ids = [p["prompt_id"] for p in d["prompts"]]
    assert len(ids) == len(set(ids)) >= 20
    for p in d["prompts"]:
        # Released on Atif's approval of 2026-12-03 (content/gre/review/release-2026-12-03.json).
        assert p["status"] == "approved" and p["provenance"] == "original_ai_assisted"
        assert p["review_method"].startswith("owner-release-v1")
        assert p["skill_id"] == "GRE-AW-01" and p["claim"] and p["instruction"]


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_approved_items_match_the_review_record(exam: str) -> None:
    """Invariant 4: approved only at the exact version a review record names; held stay draft."""
    import json
    from pathlib import Path

    files = sorted(Path(f"../content/{exam}/review").glob("approvals*.json"))
    records = [json.loads(f.read_text()) for f in files]
    approved = {q: v for r in records for q, v in r["items"].items()}
    held = {q for r in records for q in r["held"]} - set(approved)
    for it in items(exam):
        q = it["question_id"]
        if it["status"] == "approved":
            assert approved.get(q) == it["version"], q
        elif it["status"] == "draft":
            assert q in held or approved.get(q) != it["version"], q
