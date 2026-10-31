"""Trap library: every trap code the bank uses has a page, pages are well formed, drafts stay
hidden unless private testing is on, and only signed-in users can read them."""

import importlib.util
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.learn import traps
from app.modules.question_bank.importer import DEFAULT_DIR, load_dir
from tests.test_accounts import sign_in, signup

ROOT = Path(__file__).resolve().parents[2]
MATH_CODES = {"m-sign", "m-stop", "m-extra", "m-factor", "m-rule", "m-formula", "m-setup",
              "m-asked", "m-percent", "m-unit", "m-read", "m-round", "m-slip"}


def _bank_trap_codes() -> dict[str, str]:
    """The trap codes and definitions used when the R&W bank is built."""
    path = ROOT / "scripts/bank/rw_build.py"
    import sys
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location("rw_build_codes", path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return dict(mod.TRAPS)
    finally:
        sys.path.pop(0)


def test_every_reading_and_writing_trap_code_has_a_page() -> None:
    by_code = {t.code: t for t in traps.load_all()}
    for code in _bank_trap_codes():
        assert code in by_code, code
        assert by_code[code].section == "reading_writing"
    used = {c for item in load_dir(DEFAULT_DIR) for c in (item.get("distractor_traps") or {}
                                                           ).values()}
    assert used <= set(by_code), used - set(by_code)


def test_math_pitfalls_and_routines_are_present() -> None:
    by_code = {t.code: t for t in traps.load_all()}
    assert MATH_CODES <= set(by_code)
    assert {t.section for t in by_code.values() if t.kind == "routine"} == {
        "reading_writing", "math"}


def test_pages_are_draft_original_and_complete() -> None:
    for path in sorted(traps.TRAP_DIR.glob("*.json")):
        raw = json.loads(path.read_text())
        assert path.stem == raw["code"]
        assert raw["status"] in {"draft", "approved"}  # new pages stay draft until reviewed
        if raw["status"] == "approved":
            assert raw["reviewer"] and raw["review_date"] and raw["review_method"]
        assert raw["provenance"] == "original_ai_assisted"
        assert "College Board" in raw["copyright_declaration"]  # the not-copied declaration
        trap = traps.validate(raw)
        for ex in trap.examples:
            assert ex["trap_choice"] != ex["better_choice"]


def test_bad_pages_are_rejected() -> None:
    raw = json.loads((traps.TRAP_DIR / "ovr.json").read_text())
    with pytest.raises(traps.TrapError):
        traps.validate({**raw, "checklist": ["only one step"]})
    with pytest.raises(traps.TrapError):
        traps.validate({**raw, "examples": []})
    with pytest.raises(traps.TrapError):
        traps.validate({k: v for k, v in raw.items() if k != "definition"})


@pytest.fixture
def private_testing() -> Iterator[None]:
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: Settings(serve_unreviewed_items=True)
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.mark.usefixtures("draft_traps")
def test_draft_pages_are_hidden_by_default(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    sign_in(client)
    assert client.get("/api/v1/traps").json() == {"traps": []}
    assert client.get("/api/v1/traps/ovr").status_code == 404


def test_approved_pages_are_served_by_default(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    sign_in(client)
    listed = client.get("/api/v1/traps").json()["traps"]
    assert len(listed) == len(traps.load_all()) and not any(t["unreviewed"] for t in listed)
    assert client.get("/api/v1/traps/ovr").status_code == 200


@pytest.mark.usefixtures("private_testing", "draft_traps")
def test_private_testing_serves_labelled_drafts(client: TestClient, mail: FakeEmailSender) -> None:
    assert client.get("/api/v1/traps").status_code == 401  # signed-in users only
    signup(client, mail)
    sign_in(client)
    listed = client.get("/api/v1/traps").json()["traps"]
    assert len(listed) == len(traps.load_all())
    assert all(t["unreviewed"] for t in listed)
    page = client.get("/api/v1/traps/ovr").json()
    assert page["name"] and page["checklist"] and page["examples"] and page["unreviewed"]
    assert client.get("/api/v1/traps/nope").status_code == 404
