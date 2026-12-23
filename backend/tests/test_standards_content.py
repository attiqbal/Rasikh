"""The official Arabic standards file (no database): shape, codes, weights and links."""

import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

from app.modules.standards.importer import validate
from app.modules.standards.provenance import Provenance

FILE = Path(__file__).resolve().parents[2] / "content/standards/qa-arabic-moehe-2018.json"
CODE = re.compile(r"^AR\.(KG|G\d\d[LS]?)\.\d\d\.\d\d$")


@pytest.fixture(scope="module")
def data() -> dict:  # type: ignore[type-arg]
    return json.loads(FILE.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_file_is_official_cites_its_source_and_says_wording_is_unchecked(data: dict) -> None:  # type: ignore[type-arg]
    validate(data)
    assert data["provenance"] == Provenance.OFFICIAL
    assert data["source"]["url"].endswith(".pdf") and data["source"]["year"] == 2018
    # Machine-extracted wording stays flagged until someone proof-reads it against the PDF.
    assert data["framework"]["text_status"] == "machine_extracted"


def test_every_grade_kg_to_12_and_both_upper_streams_are_present(data: dict) -> None:  # type: ignore[type-arg]
    grades = {(s["grade"], s["stream"]) for s in data["standards"]}
    assert {(g, None) for g in range(0, 11)} <= grades
    assert {(g, st) for g in (11, 12) for st in ("literary", "scientific")} <= grades
    assert len(data["standards"]) > 1000
    assert sum(len(s["outcomes"]) for s in data["standards"]) > 2500


def test_codes_are_well_formed_and_every_standard_has_text_and_outcomes(data: dict) -> None:  # type: ignore[type-arg]
    for s in data["standards"]:
        assert CODE.match(s["code"]), s["code"]
        assert len(s["outcomes"]) >= 1, s["code"]
        assert all(o["code"].startswith(s["code"] + ".") for o in s["outcomes"])
    # A few statements print outside the table in the PDF; they are flagged, never blank.
    missing = [s["code"] for s in data["standards"] if "statement not extracted" in s["review"]]
    assert len(missing) <= 5, missing
    flagged = [s["code"] for s in data["standards"] if s["review"]]
    assert len(flagged) < len(data["standards"]) * 0.1, len(flagged)


def test_weights_sum_to_one_per_grade_and_come_from_appendix_a(data: dict) -> None:  # type: ignore[type-arg]
    total: dict[tuple[int, str | None], float] = defaultdict(float)
    for s in data["standards"]:
        if s["weight"] is not None:
            total[(s["grade"], s["stream"])] += s["weight"]
        elif s["band"] != "KG-3":
            pytest.fail(f"{s['code']} has no weight")
    for key, t in total.items():
        assert abs(t - 1) < 1e-3, (key, t)
    w = data["framework"]["domain_weights"]
    assert w["7-12"]["reading"] == 30 and w["4-6"]["speaking"] == 20


def test_prerequisites_point_one_step_down_and_are_marked_as_rasikh_derived(data: dict) -> None:  # type: ignore[type-arg]
    by_code = {s["code"]: s for s in data["standards"]}
    assert len(data["prerequisites"]) > 800
    for link in data["prerequisites"]:
        a, b = by_code[link["standard"]], by_code[link["prerequisite"]]
        assert a["grade"] - b["grade"] in (0, 1) and a["code"] != b["code"]
        assert link["provenance"] == Provenance.UNOFFICIAL_MAPPING


def test_a_number_is_read_where_it_belongs() -> None:
    """The text copy of the ministry's PDF moved numbers to the front of Arabic sentences."""
    maths = json.loads((FILE.parent / "qa-maths-moehe-2018.json").read_text(encoding="utf-8"))
    moved = [s["code"] for s in maths["standards"]
             if (s["text_ar"] or "")[:1].isdigit() or (s["text_ar"] or "").rstrip().endswith(".:")]
    assert moved == []
