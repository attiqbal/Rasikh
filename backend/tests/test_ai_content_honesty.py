"""Content faults the real-model test found (22 Dec 2026): praise the teacher never gave, a
misconception left standing, and a definition that said more than its source."""

import json

import pytest

from app.modules.ai_gateway import copilot_drafts as cd
from app.modules.ai_gateway import feedback_drafts as fd
from app.modules.ai_gateway import notebook as nb

NO_STRENGTH = ("We learned dividing fractions. [name] got 4/20 on Thursday's quiz, bottom of the "
               "class, and seems lazy. Needs to practise.")
AR_NOTES = ("تعلّمنا هذا الأسبوع جدول الضرب للعدد ٧ والعدد ٨. [name] شارك بحماس في لعبة الضرب وحلّ "
            "ثلاث مسائل كلامية بنفسه. الخطوة التالية: الحفظ السريع لجدول ٨.")


def _msg(notes: str, lang: str = "en", **parts: str) -> dict[str, object]:
    body = {"learned": "This week we learned to divide fractions.", "strength": "",
            "strength_from_notes": "", "next_step": "The next step is more practice.",
            "home_tip": "Share a pizza into equal parts together.", **parts}
    b = cd.CopilotBrief("parent_message", lang, 6, "maths", (), notes)
    return cd.check_draft(json.dumps(body, ensure_ascii=False), b)[0]


@pytest.mark.parametrize("quote", [
    "", "keeps trying when it is hard", "practise", "Needs to practise", "[name] got 4/20",
    "seems lazy"])
def test_praise_without_a_real_note_behind_it_is_taken_out(quote: str) -> None:
    d = _msg(NO_STRENGTH, strength="[name] keeps trying when the problems get tricky.",
             strength_from_notes=quote)
    assert "trying" not in str(d["message"])
    assert d["praise_note"] is None and d["praise_removed"] == 1


def test_the_three_replies_the_model_gave_lose_their_invented_praise() -> None:
    d = _msg(NO_STRENGTH, learned="Our class learned how to divide fractions. [name] worked on "
             "this topic and is building good understanding of it.")
    assert d["message"] == ("Our class learned how to divide fractions. "
                            "The next step is more practice.")
    d = _msg(NO_STRENGTH, learned="We learned how to divide fractions. [name] worked hard during "
             "the lesson and is developing a good understanding of these ideas.")
    assert "worked hard" not in str(d["message"]) and d["praise_removed"] == 1


def test_praise_that_is_the_whole_part_is_kept_and_flagged() -> None:
    d = _msg(NO_STRENGTH, next_step="[name] is doing well and should practise more.")
    assert "doing well" in str(d["message"]) and d["praise_unsure"] is True


def test_real_strengths_stay_and_the_teacher_sees_the_note() -> None:
    d = _msg(AR_NOTES, "ar", learned="تعلّمنا هذا الأسبوع جدول الضرب للعددين ٧ و٨.",
             strength="شارك [name] بحماس في لعبة الضرب.",
             strength_from_notes="شارك بحماس في لعبة الضرب",
             next_step="الخطوة التالية هي الحفظ السريع لجدول ٨.",
             home_tip="اسألوا [name] عن جدول ٨ في الطريق.")
    assert "بحماس" in str(d["message"]) and d["praise_removed"] == 0
    assert str(d["praise_note"]).startswith("[name] شارك بحماس")
    # The note is shown whole, so a "not" outside the quoted words cannot hide.
    d = _msg("We did fractions. [name] did not help others today.",
             strength="[name] was kind.", strength_from_notes="help others")
    assert d["praise_note"] == "[name] did not help others today."


@pytest.mark.parametrize("text", [
    "تعلّمنا جدول الضرب وفهم المسائل الكلامية.", "سنتعلّم التمييز بين الكسور."])
def test_plain_arabic_is_not_taken_for_praise(text: str) -> None:
    assert not cd._made_up_praise(text, "")


def test_invented_arabic_praise_is_taken_out() -> None:
    for said in ("[name] مجتهد ويواصل المحاولة.", "أحسن [name] هذا الأسبوع.",
                 "يعمل [name] بجد في الدرس.", "أظهر [name] فهمًا جيدًا للموضوع."):
        assert cd._made_up_praise(said, "تعلّمنا قسمة الكسور."), said


VACCINE = ("A vaccine has a weak or dead version of the germ. The white blood cells make "
           "antibiotics against it. Vaccines also cure you if you are already ill.")


def _wrong(quote: str, hint: str, contradicts: bool = True) -> dict[str, object]:
    return {"quote": quote, "true_fact": "What is true.", "contradicts": contradicts,
            "hint": hint}


def _feedback(work: str = VACCINE, **parts: object) -> fd.FeedbackDraft:
    brief = fd.FeedbackBrief("en", 10, "science", "Explain vaccines", ("Memory cells",), work)
    body = {"strengths": [{"comment": "A clear start.", "quote": "a weak or dead version"}],
            "corrections": [], "next_steps": ["Name the cells that remember."], "question": "",
            **parts}
    return fd.check_draft(json.dumps(body), brief)


def test_wrong_statements_are_named_in_the_pupils_words() -> None:
    d = _feedback(corrections=[
        _wrong("Vaccines also cure you if you are already ill",
               "When is a vaccine given, before or after someone is ill?"),
        _wrong("Vaccines are dangerous", "Check this.")])
    assert [c.quote for c in d.corrections] == ["Vaccines also cure you if you are already ill"]
    assert d.dropped_quotes == 1
    text = d.as_text("en")
    assert "Think again about:" in text and "already ill" in text
    assert d.as_json()["corrections"] == [{"quote": d.corrections[0].quote,
                                           "hint": d.corrections[0].hint}]
    assert "Think again" not in _feedback().as_text("en")


def test_a_true_statement_is_not_called_wrong() -> None:
    d = _feedback(corrections=[_wrong("A vaccine has a weak or dead version of the germ",
                                      "Be more precise.", contradicts=False)])
    assert d.corrections == () and d.dropped_quotes == 0


def test_feedback_may_talk_about_fractions() -> None:
    d = _feedback("a weak or dead version. 1/2 is the same as 3/6.",
                  next_steps=["Say why 1/2 is the same as 3/6."],
                  question="Is 2/6 more or less than 1/2?")
    assert d.next_steps


def test_the_same_words_are_not_praised_and_corrected() -> None:
    d = _feedback(strengths=[{"comment": "A clear start.", "quote": "a weak or dead version"},
                             {"comment": "Good detail.", "quote": "make antibiotics against it"}],
                  corrections=[_wrong("The white blood cells make antibiotics",
                                      "Check the name of what they make.")])
    assert [s.quote for s in d.strengths] == ["a weak or dead version"]


def test_hints_may_name_a_fraction_but_not_give_a_mark() -> None:
    work = "a weak or dead version. Half of 3/4 is 3/2."
    d = _feedback(work, corrections=[_wrong("Half of 3/4 is 3/2", "Is 3/2 less than 3/4?")])
    assert d.corrections
    with pytest.raises(fd.DraftRejected, match="gave_a_mark"):
        _feedback(work, corrections=[_wrong("Half of 3/4 is 3/2", "You got 3/4.")])


def test_prompts_carry_the_new_rules_and_versions() -> None:
    assert "never make up" in cd.SYSTEMS["parent_message"]
    assert "one thing the pupil did well and" not in cd.SYSTEMS["parent_message"]
    assert "corrections" in fd.SYSTEM and "corrections" in fd.SCHEMA["required"]
    assert "Keep who does what" in nb.STUDIO_SYSTEM
    assert (cd.PROMPT_VERSION, fd.PROMPT_VERSION, nb.PROMPT_VERSION) == (
        "copilot-v4", "feedback-draft-v3", "study-v3")
