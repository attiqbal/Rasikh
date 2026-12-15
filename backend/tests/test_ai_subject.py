"""B11: AI as a KG-12 subject. The Rasikh-drafted standards file, its import, and the course
files (labs, activities, scope and sequence) with their safety rules: no pupil generative AI
below Grade 8 or without the ai_subject_genai permission, glass-box labs on the device, no
biometrics, every activity usable without a pencil, and every standard taught."""

import importlib.util
import json
import re
from collections import Counter
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.modules.contracts.ai_access import AiFeature
from app.modules.standards import subjects
from app.modules.standards.importer import StandardsImportError, import_data, import_file, validate
from app.modules.standards.provenance import Provenance, label_for
from app.modules.standards.service import SqlStandardsService

ROOT = Path(__file__).resolve().parents[2]
STANDARDS = ROOT / "content/standards/qa-ai-rasikh-2031.json"
COURSE = ROOT / "content/curriculum/ai"
CODE = re.compile(r"^AI\.(KG|G(0[1-9]|1[0-2]))\.(CON|USE|CRE|BLD|ETH)\.\d$")
B2_TAGS = {"ai_engaging", "ai_creating", "ai_managing", "ai_shaping", "data_science"}
UNESCO_BLOCKS = {"HA", "HAC", "CIT", "EE", "SRU", "EBD", "AF", "AS", "CAT", "PS", "AD", "IFL"}


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _module(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def data() -> dict[str, Any]:
    return _json(STANDARDS)  # type: ignore[no-any-return]


@pytest.fixture(scope="module")
def course() -> dict[str, Any]:
    return {n: _json(COURSE / f"{n}.json") for n in ("labs", "activities", "scope_sequence")}


# ---- the subject and its standards ----------------------------------------------------------

def test_ai_is_a_rasikh_authored_subject_outside_the_loop() -> None:
    ai = subjects.get("ai")
    assert ai.status is subjects.Status.RASIKH_AUTHORED and ai.code_prefix == "AI."
    assert ai.accepts_standards and not ai.in_loop
    assert "ai" not in subjects.LOOP_SUBJECTS
    # Placeholder subjects still refuse standards.
    assert not subjects.get("qatar_history").accepts_standards  # Islamic is loaded since B2


def test_the_standards_are_labelled_drafts_that_cite_their_frameworks(data: dict[str, Any]) -> None:
    validate(data)
    assert data["provenance"] == Provenance.PLACEHOLDER  # never reported evidence
    assert label_for(Provenance.PLACEHOLDER)
    fw = data["framework"]
    assert fw["subject"] == "ai" and fw["code"] == subjects.get("ai").framework
    assert fw["text_status"] == "placeholder"  # allowed: verified, machine_extracted, placeholder
    src = data["source"]
    names = " ".join(f["name"] for f in src["frameworks"])
    for needed in ("UNESCO", "OECD", "PISA 2029", "AI4K12"):
        assert needed in names
    assert all(c["url"].startswith("https://") for c in src["qatar_context"])
    # All-rights-reserved AILit text is cited, never copied.
    ailit = next(f for f in src["frameworks"] if "Empowering" in f["name"])
    assert "cited, not copied" in ailit["licence"]


def test_every_grade_and_band_has_standards_in_both_languages(data: dict[str, Any]) -> None:
    by_grade = Counter(s["grade"] for s in data["standards"])
    assert set(by_grade) == set(range(13)) and min(by_grade.values()) >= 4
    assert len(data["standards"]) >= 85
    for s in data["standards"]:
        assert CODE.match(s["code"]), s["code"]
        assert s["text_en"] and s["text_ar"] and s["outcomes"]
        for o in s["outcomes"]:
            assert o["code"].startswith(s["code"] + ".") and o["text_en"] and o["text_ar"]
    for band in ("KG-3", "4-6", "7-9", "10-12"):
        strands = {s["strand"] for s in data["standards"] if s["band"] == band}
        assert strands == {1, 2, 3, 4, 5} or (band == "KG-3" and strands >= {1, 2, 4, 5})


def test_tags_and_alignment_cover_every_framework_element(data: dict[str, Any]) -> None:
    tags = {c["code"] for c in data["competencies"]}
    assert B2_TAGS <= tags
    used = {t for s in data["standards"] for t in s["competencies"]}
    assert used <= tags and B2_TAGS <= used
    unesco = {u for s in data["standards"] for u in s["alignment"]["unesco_2024"]}
    assert unesco == UNESCO_BLOCKS
    ai4k12 = {a for s in data["standards"] for a in s["alignment"]["ai4k12"]}
    assert ai4k12 == {"P", "R", "L", "NI", "SI"}
    assert {p for s in data["standards"] for p in s["alignment"]["pisa_2029_mail"]} == {
        "ETH", "ACC", "ANA", "PAR", "CRE"}
    # Ready for the ministry's AI standards when published.
    assert all(s["alignment"]["moehe"] == [] for s in data["standards"])
    # UNESCO's create level (CAT, IFL, EBD, CIT) starts at Grade 9 at the earliest.
    for s in data["standards"]:
        if set(s["alignment"]["unesco_2024"]) & {"CAT", "IFL", "EBD"}:
            assert s["grade"] >= 9, s["code"]


def test_import_and_reimport(session: Session) -> None:
    first = import_file(session, STANDARDS)
    assert first.changed and first.standards == len(_json(STANDARDS)["standards"])
    assert import_file(session, STANDARDS).changed is False
    fw = SqlStandardsService(session).framework("qa-ai-rasikh-2031")
    assert fw is not None and fw.subject == "ai" and fw.provenance is Provenance.PLACEHOLDER


def test_awaiting_subjects_still_refuse_drafted_standards(data: dict[str, Any]) -> None:
    fake = json.loads(json.dumps(data))
    fake["framework"]["subject"] = "qatar_history"  # awaiting official data
    with pytest.raises(StandardsImportError):
        validate(fake)
    with pytest.raises(StandardsImportError):
        import_data(None, fake, "x")  # type: ignore[arg-type]  # refused before any query


# ---- the course: labs, activities, scope and sequence ---------------------------------------

def test_generated_files_match_their_generators(data: dict[str, Any],
                                               course: dict[str, Any]) -> None:
    std = _module(ROOT / "content/standards/tools/build_ai_subject.py")
    assert std.build() == data
    cur = _module(COURSE / "tools/build_curriculum.py")
    built = cur.build()
    for name in ("labs", "activities", "scope_sequence"):
        assert built[f"{name}.json"] == course[name], name


def test_no_pupil_generative_ai_below_grade_8_or_without_permission(course: dict[str, Any]) -> None:
    acts = course["activities"]
    assert acts["genai_feature"] == AiFeature.AI_SUBJECT_GENAI.value
    labs = {lab["code"]: lab for lab in course["labs"]["labs"]}
    for a in acts["activities"]:
        assert a["pupil_genai"] in ("none", "teacher_operated", "pupil_permitted"), a["code"]
        lab = labs.get(a["lab"]) if a["lab"] else None
        if a["pupil_genai"] == "pupil_permitted":
            assert a["grade_min"] >= 8, a["code"]
            assert a["ai_access_feature"] == AiFeature.AI_SUBJECT_GENAI.value
            assert a["if_not_allowed"] in ("none", "teacher_operated")
        else:
            assert "ai_access_feature" not in a
        if lab and lab["genai"] != "none":
            # A lab that can reach an AI service is teacher-operated or permission-gated.
            assert a["pupil_genai"] in ("teacher_operated", "pupil_permitted"), a["code"]
            assert lab["ai_access_feature"] == AiFeature.AI_SUBJECT_GENAI.value
        if lab and lab["genai"] == "none":
            assert a["pupil_genai"] == "none", a["code"]
        if a["grade_max"] < 8:
            assert a["pupil_genai"] != "pupil_permitted", a["code"]


def test_glass_box_labs_stay_on_the_device_and_nothing_is_biometric(course: dict[str, Any]) -> None:
    for lab in course["labs"]["labs"]:
        assert lab["biometrics"] is False
        if lab["genai"] == "none":
            assert lab["on_device"] is True and lab["stores_pupil_data"] is False, lab["code"]
        if lab["status"] == "built":
            assert (ROOT / lab["web"]).is_file(), lab["web"]
    for a in course["activities"]["activities"]:
        assert a["uses_biometrics"] is False
        assert a["evidence"] == "teacher"  # never practice-as-reported evidence


def test_any_device_works(course: dict[str, Any]) -> None:
    for a in course["activities"]["activities"]:
        if "ink" in a["input"]:
            assert set(a["input"]) - {"ink"}, f"{a['code']} needs a non-pencil input"
    for lab in course["labs"]["labs"]:
        assert set(lab["input"]) - {"ink"}, lab["code"]


def test_every_standard_is_taught_and_every_activity_is_placed(data: dict[str, Any],
                                                             course: dict[str, Any]) -> None:
    codes = {s["code"] for s in data["standards"]}
    grade_of = {s["code"]: s["grade"] for s in data["standards"]}
    acts = {a["code"]: a for a in course["activities"]["activities"]}
    taught = set()
    for a in acts.values():
        assert set(a["standards"]) <= codes, a["code"]
        lo, hi = a["grade_min"], a["grade_max"]
        assert all(lo <= grade_of[s] <= hi for s in a["standards"]), a["code"]
        taught |= set(a["standards"])
    assert taught == codes, sorted(codes - taught)
    placed: set[str] = set()
    unit_standards: set[str] = set()
    grades = course["scope_sequence"]["grades"]
    assert [g["grade"] for g in grades] == list(range(13))
    for g in grades:
        assert g["suggested_hours"] > 0 and g["units"]
        for u in g["units"]:
            assert u["title"]["en"] and u["title"]["ar"] and u["big_question"]["ar"]
            for c in u["activities"]:
                assert acts[c]["grade_min"] <= g["grade"] <= acts[c]["grade_max"], (u["code"], c)
            placed |= set(u["activities"])
            unit_standards |= set(u["standards"])
    assert placed == set(acts)
    assert unit_standards == codes, sorted(codes - unit_standards)
    # Hours rise with age.
    hours = [g["suggested_hours"] for g in grades]
    assert hours == sorted(hours)
