"""Deterministic stub replies for the B9 AI features (task hints, lesson answers, copilot).

For development and tests: no network, same input gives the same output, in the language the
brief asks for. The stub follows the rules the real model is given, so the checks in
`task_hints`, `lesson_answers` and `copilot_drafts` pass on it; tests that want a bad reply use
their own provider.
"""

import json
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.modules.ai_gateway.provider import ProviderRequest

_HINTS = {
    "en": {1: "What is the task asking you to produce? Say it in your own words first.",
           2: "Think about the main idea from this lesson. How could you use it here?",
           3: "Start by writing what you know. Then try just the first step and see what is "
              "left."},
    "ar": {1: "ما الذي تطلبه منك المهمة؟ قلها بكلماتك أولًا.",
           2: "فكّر في الفكرة الرئيسة من هذا الدرس. كيف تستعملها هنا؟",
           3: "ابدأ بكتابة ما تعرفه، ثم جرّب الخطوة الأولى فقط وانظر ما الذي بقي."},
}


def _lang(user: str) -> str:
    return "ar" if "LANGUAGE: ar" in user else "en"


def reply(request: "ProviderRequest") -> str:
    lang = _lang(request.user)
    if request.mode == "task_hint":
        return json.dumps({"hint": _HINTS[lang][request.level or 1]}, ensure_ascii=False)
    if request.mode == "lesson_cite":
        return _lesson(request.user, lang)
    return _copilot(request.user, lang)


def _lesson(user: str, lang: str) -> str:
    """Cites the first sentence of the first section, unless the question says "off-topic"."""
    q = user.split("<question>", 1)[-1].split("</question>", 1)[0]
    m = re.search(r'<section id="([^"]+)"[^>]*>(.*?)</section>', user, re.S)
    if not m or "off-topic" in q or "خارج الدرس" in q:
        text = ("This lesson does not cover that." if lang == "en"
                else "هذا الدرس لا يتناول ذلك.")
        return json.dumps({"covered": False, "answer": text, "citations": []},
                          ensure_ascii=False)
    sid, body = m.group(1), m.group(2).replace("&lt;", "<").replace("&gt;", ">")
    first = re.split(r"[.!?؟\n]", body.strip(), maxsplit=1)[0].strip()[:120]
    answer = (f"The lesson explains it like this: {first}." if lang == "en"
              else f"يشرح الدرس ذلك هكذا: {first}.")
    return json.dumps({"covered": True, "answer": answer,
                       "citations": [{"section_id": sid, "quote": first}]}, ensure_ascii=False)


def _copilot(user: str, lang: str) -> str:
    kind = user.split("KIND: ", 1)[-1].split("\n", 1)[0].strip()
    std = user.split("STANDARDS:\n", 1)[-1].split("\n", 1)[0].lstrip("- ").strip()
    topic = std.split(":", 1)[-1].strip() or ("the standard" if lang == "en" else "المعيار")
    body: dict[str, Any]
    if kind == "lesson_plan":
        if lang == "ar":
            parts = [("review", "مراجعة", "ثلاثة أسئلة قصيرة عن الدرس السابق، يجيب عنها الجميع."),
                     ("small_steps", "خطوات صغيرة", f"قدّم فكرة {topic} في خطوتين قصيرتين."),
                     ("worked_example", "مثال محلول", "حلّ مثالًا كاملًا بصوت عالٍ خطوة خطوة."),
                     ("check_everyone", "تحقق من الجميع", "سؤالان على السبورات الصغيرة."),
                     ("independent_practice", "تدريب مستقل", "خمس مهام قصيرة يحلّها كل تلميذ.")]
        else:
            parts = [("review", "Review", "Three short questions on last lesson, for everyone."),
                     ("small_steps", "Small steps", f"Introduce {topic} in two short steps."),
                     ("worked_example", "Worked example", "Solve one example aloud, step by "
                                                          "step."),
                     ("check_everyone", "Check everyone", "Two questions on mini whiteboards."),
                     ("independent_practice", "Independent practice", "Five short tasks each "
                                                                      "pupil does alone.")]
        body = {"sections": [{"kind": k, "heading": h, "body": b} for k, h, b in parts]}
    elif kind == "differentiated_task":
        if lang == "ar":
            body = {"versions": [
                {"level": "support", "instructions": f"اكتب جملتين عن {topic} مستعينًا بالكلمات "
                                                     "المعطاة.",
                 "success_criteria": ["استعملت كلمتين من البنك", "كتبت جملتين تامتين"]},
                {"level": "core", "instructions": f"اكتب فقرة قصيرة عن {topic}.",
                 "success_criteria": ["بدأت بجملة رئيسة", "أعطيت مثالًا واحدًا"]},
                {"level": "stretch", "instructions": f"اكتب فقرة عن {topic} وقارن بين مثالين.",
                 "success_criteria": ["قارنت بين مثالين", "ختمت برأي مع سبب"]}]}
        else:
            body = {"versions": [
                {"level": "support", "instructions": f"Write two sentences about {topic} "
                                                     "using the word bank.",
                 "success_criteria": ["I used two words from the bank",
                                      "I wrote two full sentences"]},
                {"level": "core", "instructions": f"Write a short paragraph about {topic}.",
                 "success_criteria": ["I started with a topic sentence", "I gave one example"]},
                {"level": "stretch", "instructions": f"Write a paragraph about {topic} that "
                                                     "compares two examples.",
                 "success_criteria": ["I compared two examples",
                                      "I ended with a view and a reason"]}]}
    elif kind == "lesson_recap":
        if lang == "ar":
            body = {"recap": f"تعلّمنا في هذا الدرس {topic}. الفكرة الأولى أن نقرأ السؤال بعناية، "
                             "والثانية أن نشرح طريقتنا خطوة خطوة.",
                    "try_this": "اكتب في ثلاث جمل ما تعلّمته، ثم حلّ مثالًا واحدًا."}
        else:
            body = {"recap": f"In this lesson we learned {topic}. First, read the question "
                             "carefully. Second, explain your method step by step.",
                    "try_this": "Write three sentences on what you learned, then solve one "
                                "example."}
    else:
        if lang == "ar":
            body = {"learned": f"تعلّمنا هذا الأسبوع {topic}.",
                    "strength": "", "strength_from_notes": "",
                    "next_step": "الخطوة التالية لـ [name] أن يشرح طريقته بصوت عالٍ.",
                    "home_tip": "اطلبوا من [name] أن يشرح لكم ما تعلّمه في دقيقتين."}
        else:
            body = {"learned": f"This week we learned {topic}.",
                    "strength": "", "strength_from_notes": "",
                    "next_step": "The next step for [name] is explaining their method aloud.",
                    "home_tip": "Ask [name] to explain what they learned in two minutes."}
    return json.dumps(body, ensure_ascii=False)
