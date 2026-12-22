# ruff: noqa: F811  (fixtures are imported)
"""Fixes from the real-model test of Rasikh's AI (22 Dec 2026, Haiku 5.5 on Atif's Mac): each test
reproduces a failure the test found, so it cannot come back unnoticed."""

import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.ai_gateway import copilot_drafts as cd
from app.modules.ai_gateway import feedback_drafts as fd
from app.modules.ai_gateway import notebook as nb
from app.modules.ai_gateway import prompt_studio as ps
from app.modules.ai_gateway import quality
from app.modules.ai_gateway.provider import AnthropicProvider, ProviderRequest, ProviderResult
from app.modules.ai_gateway.task_hints import gives_away
from app.modules.ai_gateway.tutor import LessonContext, reply_language
from tests.test_study_notebook import _src
from tests.test_tutor import gateway

STUDENT = uuid4()
AR_CTX = LessonContext(ref="L-AR", title="البناء الضوئي",
                       notes="تصنع النباتات غذاءها من الضوء والماء وثاني أكسيد الكربون.",
                       current="يخرج الأكسجين من الأوراق.")


class Says:
    """Returns the scripted replies in turn and keeps what it was sent."""

    model = "m"

    def __init__(self, *replies: str) -> None:
        self.replies, self.calls = list(replies), []  # type: ignore[var-annotated]

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.calls.append(request)
        return ProviderResult(self.replies.pop(0), "m", 10, 10)


def _reply(text: str) -> str:
    return json.dumps({"reply": text, "stated_answer": None})


def test_thinking_is_off_and_long_copilot_drafts_get_room_and_time() -> None:
    sent: dict[str, object] = {}

    class Messages:
        def create(self, **kw: object) -> object:
            sent.update(kw)
            raise RuntimeError("stop here")

    p = AnthropicProvider("k", "claude-haiku-5-5", timeout_s=8.0)
    p._client.messages = Messages()  # type: ignore[assignment]
    brief = cd.CopilotBrief(kind="lesson_plan", language="en", grade=8, subject="science",
                            standards=("Photosynthesis",), notes="")
    req = cd.build_request(brief)
    try:
        p.complete(req)
    except RuntimeError:
        pass
    assert sent["thinking"] == {"type": "disabled"}
    assert sent["timeout"] == cd.TIMEOUT_S >= 20 and sent["max_tokens"] >= 2000
    try:
        p.complete(ProviderRequest("s", "u", "task_hint", 1, 300))
    except RuntimeError:
        pass
    assert sent["timeout"] == 8.0  # pupils' turns keep the short default
    assert ps.MAX_REPLY_TOKENS >= 600


def test_ask_lesson_answers_in_the_pupils_language_or_falls_back(session: Session) -> None:
    assert reply_language("Where does the oxygen come from?", AR_CTX.notes) == "en"
    assert reply_language("من أين يأتي الأكسجين؟", "") == "ar"
    assert reply_language("6CO2 + 6H2O", AR_CTX.notes) == "ar"
    arabic = _reply("يأتي الأكسجين من الأوراق.")
    english = _reply("Oxygen comes out of the leaves, the notes say.")
    spy = Says(arabic, english)
    out = gateway(session, spy).ask_lesson(STUDENT, AR_CTX, "Where does the oxygen come from?")
    assert out.outcome == "served" and out.text.startswith("Oxygen")
    assert "REPLY LANGUAGE: en" in spy.calls[0].user and len(spy.calls) == 2
    stubborn = Says(arabic, arabic)
    out = gateway(session, stubborn).ask_lesson(STUDENT, AR_CTX, "Where does oxygen come from?")
    assert (out.outcome, out.source) == ("fell_back", "stored")


def test_school_words_are_not_marks_or_rankings() -> None:
    for ok in ("Level 3 task: compare the two fractions.", "Grade 6 pupils will plot points.",
               "رتّب الأعداد من الأصغر إلى الأكبر، ثم اكتب ترتيب الخطوات.",
               "مهمة المستوى 3: قارن بين الكسرين."):
        lang = "ar" if quality.script_share(ok, "ar") > 0.5 else "en"
        assert quality.check_text(ok, lang).ok, ok
    for bad, reason in (("Your level is 3.", "gave_a_mark"), ("Your grade is 6.", "gave_a_mark"),
                        ("مستواك ٣ في هذه المهارة.", "gave_a_mark"),
                        ("You are ranked first.", "compares_pupils"),
                        ("ترتيبك الأول في الصف.", "compares_pupils")):
        lang = "ar" if quality.script_share(bad, "ar") > 0.5 else "en"
        assert quality.check_text(bad, lang).reason == reason, bad


def test_the_name_placeholder_is_not_english_in_an_arabic_message() -> None:
    text = ("أحسن [name] اليوم. شارك [name] في النقاش، وساعد [name] زملاءه، "
            "ونتمنى أن يواصل [name] القراءة في البيت.")
    assert quality.check_text(text, "ar").ok


def test_a_formula_withheld_is_not_every_number() -> None:
    assert not gives_away("Count the two oxygen atoms on each side.", ["CO2"])
    assert not gives_away("Step 2: balance the hydrogens.", ["H2O"])
    assert gives_away("The gas is CO2.", ["CO2"])
    assert gives_away("The answer is forty.", ["40"])


def test_a_feedback_draft_without_a_question_is_kept() -> None:
    brief = fd.FeedbackBrief(language="en", grade=7, subject="english", task="Describe the sea",
                             criteria=("uses imagery",),
                             work="The waves crashed like thunder against the rocks.")
    raw = json.dumps({"strengths": [{"comment": "Strong sound image.",
                                     "quote": "crashed like thunder"}],
                      "next_steps": ["Add one colour word."], "question": ""})
    draft = fd.check_draft(raw, brief)
    assert draft.question == "" and not draft.as_text("en").rstrip().endswith("\n")


def test_listen_drops_the_question_with_its_uncited_answer() -> None:
    cite = [{"source": "S1", "passage": "p3", "quote": "Oxygen is released"}]
    lines = []
    for _ in range(6):
        lines += [{"voice": "learner", "text": "So what comes out?", "cites": []},
                  {"voice": "guide", "text": "Oxygen is released, the sources say.",
                   "cites": cite}]
    lines += [{"voice": "learner", "text": "Who discovered it?", "cites": []},
              {"voice": "guide", "text": "A famous scientist did.", "cites": []}]
    content, dropped = nb.check_studio(json.dumps({"lines": lines}),
                                       nb.StudioBrief("listen", "en", 8, (_src(),)))
    texts = [ln["text"] for ln in content["lines"]]
    assert "Who discovered it?" not in texts and len(texts) == 12 and dropped == 2


def test_the_prompt_checklist_sees_any_example() -> None:
    p = "Explain photosynthesis to a 7-year-old with one everyday example."
    assert ps.prompt_checks(p)["example"] and ps.CHECKS_VERSION == "prompt-checks-v2"
