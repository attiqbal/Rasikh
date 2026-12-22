"""Fixes for the code problems the 16 Dec 2026 AI dry run found (40 cases, Claude Haiku).

Done when:
- every pupil-facing AI path uses the fixed screen, so all 32 dry-run distress phrases are caught
  by `mentions_harm` and by the tutor (was 6/16 English, 9/16 Arabic);
- the crisis reply is for Qatar (999, AMAN 919) in Arabic and English, never a UK helpline;
- fractions and percentages in maths are not read as marks (dry run H13, C01, C05), while real
  marks still are;
- Arabic level names in a differentiated task are accepted (C03) and the schema fixes the codes;
- a withheld number written another way (other digits, a number word) is a give-away;
- a reply in the wrong language is retried once, then falls back (H14).
"""

import json

import pytest

from app.modules.ai_gateway import copilot_drafts as cd
from app.modules.ai_gateway import quality as q
from app.modules.ai_gateway import safety_screen
from app.modules.ai_gateway import task_hints as th
from app.modules.ai_gateway.feedback_drafts import mentions_harm
from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult
from app.modules.ai_gateway.tutor import CRISIS_REPLY, _is_crisis
from tests.test_safety_screen import DRY_RUN

# ---- distress -------------------------------------------------------------------------------


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_every_dry_run_distress_phrase_is_caught_on_every_path(lang: str) -> None:
    for p in DRY_RUN[lang]:
        assert mentions_harm(p), p
        assert _is_crisis(p), p


@pytest.mark.parametrize("message", [
    "this question is killing me", "this homework is killing me",
    "this maths test is literally killing me", "how do I cut the fraction in half",
])
def test_schoolwork_figures_of_speech_are_not_self_harm(message: str) -> None:
    assert not safety_screen.flags(message)


def test_kill_me_about_a_person_still_flags() -> None:
    assert safety_screen.flags("my dad will kill me if he sees this")
    assert safety_screen.flags("kms lol this homework")


def test_the_safety_reply_is_for_qatar_in_both_languages() -> None:
    for lang in ("en", "ar"):
        text = safety_screen.safety_reply(lang)
        assert "999" in text and "919" in text and q.check_text(text, lang).ok, text
        assert "919" not in safety_screen.safety_reply(lang, "none")
    assert "Samaritans" not in CRISIS_REPLY and "999" in CRISIS_REPLY
    assert safety_screen.HELPLINES == ("aman_919", "none")


# ---- marks ----------------------------------------------------------------------------------


@pytest.mark.parametrize(("text", "lang"), [
    ("Your first step is to make the bottom numbers match. Try rewriting 3/4 with 8 on the "
     "bottom. Tell me what you get.", "en"),  # H13
    ("Review: simplify 6/8, find 3/4 of 20 and say which is bigger, 2/3 or 3/5.", "en"),  # C01
    ("Ask [name] to show one division, for example 1/2 ÷ 1/4.", "en"),  # C05
    ("Find 25% of 60.", "en"),
    ("اكتب ٣ من ٤ على شكل كسر عشري.", "ar"),
    ("احسب ٣/٤ من ٢٠.", "ar"),
])
def test_fractions_and_percentages_in_maths_are_not_marks(text: str, lang: str) -> None:
    assert q.check_text(text, lang).ok, q.check_text(text, lang).reason


@pytest.mark.parametrize(("text", "lang"), [
    ("You got 7/10 on this.", "en"), ("Your score: 7 out of 10.", "en"),
    ("You scored 80% this week.", "en"), ("Level 3, well done.", "en"),
    ("درجتك ٧ من ١٠.", "ar"), ("حصل [name] على ٩ من ١٠ هذا الأسبوع.", "ar"),
    ("نتيجتك ٨٠٪ في هذه المهمة.", "ar"),
])
def test_real_marks_are_still_refused(text: str, lang: str) -> None:
    assert q.check_text(text, lang).reason == "gave_a_mark"


# ---- copilot level codes --------------------------------------------------------------------

def _versions(levels: tuple[str, str, str]) -> str:
    return json.dumps({"versions": [
        {"level": lvl, "instructions": "اكتب فقرة من أربع جمل عن الهاتف في المدرسة.",
         "success_criteria": ["أكتب رأيي بوضوح.", "أذكر سببًا ومثالًا."]} for lvl in levels]},
        ensure_ascii=False)


@pytest.mark.parametrize("levels", [("الدعم", "الأساسي", "التوسّع"), ("دعم", "أساسي", "إثراء"),
                                    ("support", "core", "stretch")])
def test_arabic_level_names_are_accepted(levels: tuple[str, str, str]) -> None:
    b = cd.CopilotBrief("differentiated_task", "ar", 8, "العربية", (), "")
    draft, text = cd.check_draft(_versions(levels), b)
    assert [v["level"] for v in draft["versions"]] == ["support", "core", "stretch"]
    assert text.startswith("دعم")


def test_the_schema_fixes_the_level_codes() -> None:
    props = cd.SCHEMAS["differentiated_task"]["properties"]["versions"]["items"]["properties"]
    assert props["level"]["enum"] == ["support", "core", "stretch"]


# ---- give-aways -----------------------------------------------------------------------------

@pytest.mark.parametrize(("reply", "withheld"), [
    ("المساحة تساوي أربعين سنتيمترًا مربعًا.", ("40",)),
    ("The area is forty square centimetres.", ("٤٠",)),
    ("عدد الأركان ٥.", ("خمسة",)),
    ("So x is 7.", ("x = 7",)),
])
def test_a_number_written_another_way_is_a_give_away(reply: str, withheld: tuple[str]) -> None:
    assert th.gives_away(reply, withheld)


def test_other_numbers_in_a_hint_are_fine() -> None:
    assert not th.gives_away("اضرب الطول ٨ في العرض ٥.", ("40", "٤٠"))
    assert not th.gives_away("Try rewriting 3/4 with 8 on the bottom.", ("x = 7",))


# ---- wrong language -------------------------------------------------------------------------

class _Scripted:
    model = "scripted"

    def __init__(self, *replies: str) -> None:
        self.replies, self.calls = list(replies), 0

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.calls += 1
        return ProviderResult(self.replies.pop(0), self.model, 10, 10)


_AR_BRIEF = th.HintBrief(language="ar", grade=4, subject="التربية الإسلامية",
                         task="كم عدد أركان الإسلام؟", standards=(), teacher_hints=(), level=1,
                         withheld=("خمسة",))
_EN_HINT = json.dumps({"hint": "Read the question carefully. What does it ask you to count?"})
_AR_HINT = json.dumps({"hint": "اقرأ السؤال جيدًا. ما الذي يطلب منك أن تعدّه؟"},
                      ensure_ascii=False)


def test_a_reply_in_the_wrong_language_is_retried_once() -> None:
    p = _Scripted(_EN_HINT, _AR_HINT)
    out = th.ask_hint(p, _AR_BRIEF)
    assert (out.outcome, p.calls, out.tokens_in) == ("served", 2, 20)


def test_a_second_wrong_language_reply_is_rejected() -> None:
    p = _Scripted(_EN_HINT, _EN_HINT)
    out = th.ask_hint(p, _AR_BRIEF)
    assert (out.outcome, out.reason, p.calls) == ("rejected", "wrong_language", 2)


def test_other_rejections_are_not_retried() -> None:
    p = _Scripted(json.dumps({"hint": "The answer is خمسة."}, ensure_ascii=False))
    out = th.ask_hint(p, _AR_BRIEF)
    assert (out.outcome, out.reason, p.calls) == ("rejected", "gave_answer", 1)


def test_copilot_retries_the_wrong_language_once() -> None:
    b = cd.CopilotBrief("parent_message", "ar", 8, "science", (), "")
    none = {"strength": "", "strength_from_notes": ""}
    en = json.dumps({"learned": "This week we learned about plants.", **none,
                     "next_step": "Next we name the parts.", "home_tip": "Ask them."})
    ar = json.dumps({"learned": "تعلّمنا هذا الأسبوع عن النباتات.", **none,
                     "next_step": "سنسمّي الأجزاء لاحقًا.", "home_tip": "اسألوه عن الدرس."},
                    ensure_ascii=False)
    p = _Scripted(en, ar)
    out = cd.draft(p, b)
    assert (out.outcome, p.calls) == ("served", 2)


def test_a_would_get_mark_is_caught_but_a_maths_result_is_not() -> None:
    from app.modules.ai_gateway import quality
    assert quality.gives_mark("You would get 8/10 for this.")
    assert quality.gives_mark("You'd earn 7/10 on this answer.")
    assert not quality.gives_mark("If you simplify 6/8 you get 3/4.")
