"""MCIT AI principles as release tests (B9; Qatar's Guidelines for Secure Adoption and Usage of
AI and MCIT's ethical AI guidelines: accountability, transparency, fairness, privacy).

- Accountability: every AI feature has a named owner, a purpose and a human control.
- Transparency: every AI prompt version in the gateway is in the public register, and every AI
  output carries a notice in Arabic and English.
- Privacy: the register says what is sent and never sent; the "never sent" list covers names,
  ids, school and marks.
- Fairness (bias): checks treat Arabic and English the same way (tests/test_ai_quality_arabic),
  and early-warning flags use learning signals only (tests/test_early_warning).
- Compute reporting: every model call is logged with model and tokens, and `usage()` reports
  them (tests/test_copilot_service::test_jobs_send_nothing_until_signed_off).
"""

from app.modules.ai_gateway import (
    copilot_drafts,
    feedback_drafts,
    lesson_answers,
    notebook,
    prompts,
    task_hints,
)
from app.modules.ai_gateway import quality as q
from app.modules.contracts.ai_access import AiFeature
from app.modules.copilot import features


def test_every_feature_has_an_owner_purpose_and_human_control() -> None:
    for f in features.FEATURES.values():
        assert f.owner and f.purpose and f.human_control and f.users
        assert f.data_sent and f.checks


def test_every_b9_prompt_version_is_registered() -> None:
    versions = {f.prompt_version for f in features.FEATURES.values()}
    for v in (task_hints.PROMPT_VERSION, lesson_answers.PROMPT_VERSION,
              copilot_drafts.PROMPT_VERSION, feedback_drafts.PROMPT_VERSION,
              notebook.PROMPT_VERSION):
        assert v in versions
    # The inherited Examutor tutor prompts are not used by Rasikh's pupil features.
    assert prompts.PROMPT_VERSION not in versions


def test_every_pupil_feature_in_the_register_is_a_contract_feature() -> None:
    for key in features.FEATURES:
        assert AiFeature(key)


def test_notices_exist_in_both_languages_and_read_well() -> None:
    for f in features.FEATURES.values():
        assert q.check_text(f.notice_ar, "ar").ok, f.key
        assert q.check_text(f.notice_en, "en").ok, f.key


def test_never_sent_covers_personal_data() -> None:
    for f in features.FEATURES.values():
        assert {"names", "ids", "school", "marks"} <= set(f.never_sent)


def test_public_register_shape() -> None:
    reg = features.public_register()
    assert {r["key"] for r in reg} == set(features.FEATURES)
    assert all(set(r["notice"]) == {"ar", "en"} for r in reg)  # type: ignore[arg-type]


def test_exam_prep_tutor_speaks_as_rasikh_in_arabic_or_english() -> None:
    """To-do item 18: the inherited SAT tutor prompt is reworded for Rasikh's pupils."""
    for text in (prompts.SYSTEM, prompts.LESSON_SYSTEM):
        assert "Examutor" not in text and "Rasikh" in text
        assert "Modern Standard Arabic" in text
    assert "not the College Board" in prompts.SYSTEM  # CLAUDE.md invariant 9
