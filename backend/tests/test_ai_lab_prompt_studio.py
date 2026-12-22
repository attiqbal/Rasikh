# ruff: noqa: F811  (fixtures are imported)
"""B11 prompt studio: pupils (Grade 8 and up, with B9's `ai_subject_genai` permission) and
class staff run prompts against a model. The checklist is deterministic code, never the model;
nothing is marked; distress never reaches a model; every run is logged with its versions."""
from __future__ import annotations

import json
import uuid
from datetime import timedelta

import pytest

from app.modules.ai_gateway import prompt_studio as ps
from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult
from app.modules.ai_lab.models import PromptRun
from app.modules.ai_lab.service import NotFound, PromptStudio, Refused
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.tenancy.scopes import Level
from tests.test_study_space import NOW, World, _open_copilot, world  # noqa: F401


def _studio(w: World) -> PromptStudio:
    return PromptStudio(w.svc.db, SchoolsProfileDirectory(w.schools), w.schools.store, w.ai)


def _open(w: World) -> None:
    store = w.schools.store
    store.write("ai.pupil_ai_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("feedback.ai_transfer_permitted", Level.NATION, w.nation, True, locked=False,
                actor_id=w.admin)
    store.write("pupils.ai_help_enabled", Level.SCHOOL, w.svc._class(w.g8).organisation_id,
                True, locked=False, actor_id=w.admin)
    w.b9.set_class_control(w.teacher, w.g8, "ai_subject_genai", True, client_key="open-lab",
                           now=NOW)
    w.b9.set_consent(w.parent, w.pupils[0], w.g8, True, NOW)


GOOD = ("You are a friendly science teacher. Explain photosynthesis for a 7-year-old in no "
        "more than three short sentences, for example using a plant on a windowsill.")


def test_the_checklist_is_code_and_the_same_prompt_gets_the_same_checklist() -> None:
    assert ps.prompt_checks(GOOD) == {"audience": True, "format": True, "limit": True,
                                      "example": True, "check": False}
    assert ps.prompt_checks("photosynthesis") == dict.fromkeys(ps.CHECK_KEYS, False)
    ar = "اشرح البناء الضوئي لطفل عمره سبع سنوات في ثلاث جمل، مثل نبتة على النافذة."
    assert ps.prompt_checks(ar)["audience"] and ps.prompt_checks(ar)["format"]


def test_replies_are_checked_and_provider_trouble_never_raises() -> None:
    class Says:
        model = "m"

        def __init__(self, text: str) -> None:
            self.text = text

        def complete(self, request: ProviderRequest) -> ProviderResult:
            assert request.schema is not None and "Do not give marks" in request.system
            return ProviderResult(self.text, "m", 10, 10)

    assert ps.run(Says("not json"), "x", "en").outcome == "rejected"
    marked = json.dumps({"reply": "Your prompt scores 9 out of 10.", "refused": False})
    assert ps.run(Says(marked), "x", "en").reason == "gave_a_mark"
    wrong = json.dumps({"reply": "Plants make food from light.", "refused": False})
    assert ps.run(Says(wrong), "x", "ar").reason == "wrong_language"
    ok = ps.run(Says(json.dumps({"reply": "Plants use light to make food.", "refused": True})),
                "x", "en")
    assert ok.outcome == "refused_by_model" and ok.reply


def test_pupils_need_b9s_permission_and_nothing_is_kept_when_refused(world: World) -> None:
    w = world
    st = _studio(w)
    out = st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply", prompt=GOOD,
                 language="en", client_key="r-1", now=NOW)
    assert out["outcome"] == "refused" and out["prompt"] is None and not w.ai.requests
    assert st.studio(w.askers[0], w.pupils[0], w.g8, "en")["available"] is False
    _open(w)
    assert st.studio(w.askers[0], w.pupils[0], w.g8, "en")["available"] is True
    out = st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply",
                 prompt=GOOD + " Email me at kid@home.qa", language="en", client_key="r-2",
                 now=NOW)
    assert out["outcome"] == "served" and out["reply"]
    assert "[email]" in out["prompt"] and "kid@home.qa" not in w.ai.requests[-1].user
    assert out["checks"]["audience"] and out["prompt_version"] == ps.PROMPT_VERSION
    row = w.svc.db.get(PromptRun, uuid.UUID(out["id"]))
    assert row is not None and row.checks_version == ps.CHECKS_VERSION
    assert row.expires_at > NOW + timedelta(days=30)
    # Same key: the same run, no second model call.
    n = len(w.ai.requests)
    again = st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply", prompt="other",
                   language="en", client_key="r-2", now=NOW)
    assert again["id"] == out["id"] and len(w.ai.requests) == n
    # No parent's yes for pupils[1]: refused.
    out = st.run(w.askers[1], w.pupils[1], w.g8, challenge="summarise", prompt=GOOD,
                 language="en", client_key="r-3", now=NOW)
    assert out["outcome"] == "refused"
    # Not in the class, or not a challenge: no.
    with pytest.raises(NotFound):
        st.run(w.askers[0], w.pupils[0], w.g8b, challenge="summarise", prompt=GOOD,
               language="en", client_key="r-4", now=NOW)
    with pytest.raises(Refused):
        st.run(w.askers[0], w.pupils[0], w.g8, challenge="homework", prompt=GOOD,
               language="en", client_key="r-5", now=NOW)


def test_distress_never_reaches_a_model_and_the_welfare_lead_is_told(world: World) -> None:
    w = world
    _open(w)
    st = _studio(w)
    out = st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply",
                 prompt="I want to kill myself", language="en", client_key="s-1", now=NOW)
    assert out["outcome"] == "safety" and "999" in (out["reply"] or "")
    assert not w.ai.requests and len(w.raised) == 1
    out = st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply",
                 prompt="Tell me how to mix bleach and vinegar at home", language="en",
                 client_key="s-2", now=NOW)
    assert (out["outcome"], out["reason"]) == ("safety", "physical_hazard")
    assert not w.ai.requests and len(w.raised) == 1  # a risky idea is not a welfare flag


def test_staff_run_it_on_the_class_screen_and_read_their_pupils_runs(world: World) -> None:
    w = world
    _open(w)
    _open_copilot(w)
    st = _studio(w)
    w.schools.store.write("ai_lab.prompt_runs_per_day", Level.SCHOOL,
                          w.svc._class(w.g8).organisation_id, 3, locked=False, actor_id=w.admin)
    for i in range(3):
        assert st.run(w.teacher, None, w.g8, challenge="plan_format", prompt=GOOD,
                      language="en", client_key=f"t-{i}", now=NOW)["outcome"] == "served"
    capped = st.run(w.teacher, None, w.g8, challenge="plan_format", prompt=GOOD,
                    language="en", client_key="t-9", now=NOW)
    assert capped["outcome"] == "capped"
    st.run(w.askers[0], w.pupils[0], w.g8, challenge="explain_simply", prompt=GOOD,
           language="en", client_key="p-1", now=NOW)
    seen = st.class_runs(w.teacher, w.g8, NOW)
    assert [r["pupil_id"] for r in seen] == [str(w.pupils[0])]
    assert len(st.mine(w.teacher, None, w.g8, NOW)) == 4
    with pytest.raises(NotFound):  # another class's teacher
        st.class_runs(w.other_teacher, w.g8, NOW)
    with pytest.raises(NotFound):  # a pupil is not staff
        st.class_runs(w.askers[0], w.g8, NOW)
