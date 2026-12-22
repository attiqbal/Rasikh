"""Item 34: the copilot drafts a recap of a closure lesson (B8). Code checks the shape, the
length (it must fit the session's recap field), that no pupil is named, and the language; the
teacher's notes are masked as for every copilot draft."""

import json

import pytest

from app.modules.ai_gateway import copilot_drafts as cd
from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult
from app.modules.continuity.models import RECAP_MAX

BRIEF = cd.CopilotBrief(kind="lesson_recap", language="en", grade=5, subject="science",
                        standards=("SCI.5.1: Describe how plants make food",),
                        notes="Lesson: photosynthesis. Leaves, light, water. Call 55512345.")


def _reply(recap: str, task: str) -> str:
    return json.dumps({"recap": recap, "try_this": task})


def test_a_recap_is_checked_and_fits_the_session_field() -> None:
    assert cd.MAX_RECAP_CHARS < RECAP_MAX
    body, text = cd.check_draft(_reply("We learned how plants make food from light and water.",
                                       "Draw a leaf and label what goes in."), BRIEF)
    assert body["try_this"].startswith("Draw") and text.count("\n\n") == 1
    with pytest.raises(ValueError, match="incomplete"):
        cd.check_draft(_reply("We learned a lot.", ""), BRIEF)
    with pytest.raises(ValueError, match="too_long"):
        cd.check_draft(_reply("word " * 200, "Try it."), BRIEF)
    with pytest.raises(ValueError, match="names_a_pupil"):
        cd.check_draft(_reply("[name] explained it well today.", "Try it."), BRIEF)
    with pytest.raises(ValueError):
        cd.check_draft(_reply("تعلّمنا كيف تصنع النباتات غذاءها.", "ارسم ورقة."), BRIEF)


def test_the_recap_request_masks_notes_and_has_a_schema() -> None:
    masked, _ = cd.mask_notes(BRIEF.notes)
    req = cd.build_request(cd.CopilotBrief(**{**BRIEF.__dict__, "notes": masked}))
    assert "55512345" not in req.user and "KIND: lesson_recap" in req.user
    assert req.schema == cd.SCHEMAS["lesson_recap"]
    assert "never name or describe any pupil" in req.system


class _One:
    model = "fake"

    def __init__(self, text: str) -> None:
        self.text = text

    def complete(self, req: ProviderRequest) -> ProviderResult:
        return ProviderResult(self.text, "fake", 10, 10)


def test_a_served_recap_comes_back_as_editable_text() -> None:
    out = cd.draft(_One(_reply("We learned about leaves.", "Find a leaf at home.")), BRIEF)
    assert out.outcome == "served"
    assert out.text == "We learned about leaves.\n\nFind a leaf at home."
