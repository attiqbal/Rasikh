"""The register of Rasikh's AI features (MCIT AI principles: accountability and transparency).

Every AI feature has a named owner, a purpose, the kinds of data it sends, what code checks on the
way back, who sees the output, and the notice users see. Screens show `notice` next to every AI
output, and `GET /api/v1/ai/features` publishes this register to schools. A test fails if an AI
prompt version exists without an entry here.

`owner` is the accountable role in the operating company, not a person's name; the person who
holds it is recorded in docs/ai/AI_FEATURES.md and in the school's record of processing.
"""

from dataclasses import dataclass

from app.modules.ai_gateway import (
    copilot_drafts,
    feedback_drafts,
    lesson_answers,
    notebook,
    task_hints,
)


@dataclass(frozen=True)
class AiFeatureInfo:
    key: str
    owner: str
    purpose: str
    users: str
    data_sent: tuple[str, ...]
    never_sent: tuple[str, ...]
    checks: tuple[str, ...]
    human_control: str
    prompt_version: str
    notice_en: str
    notice_ar: str


NEVER_SENT = ("names", "ids", "school", "class", "marks", "other pupils' work")

FEATURES: dict[str, AiFeatureInfo] = {f.key: f for f in (
    AiFeatureInfo(
        key="task_tutor", owner="Head of Learning Product (Rasikh)",
        purpose="One hint at a time inside a task the teacher set: hints before answers.",
        users="pupils at or above the authority's minimum grade, where the teacher allows it",
        data_sent=("task instructions", "standards wording", "teacher's hints", "grade",
                   "language", "hint level", "pupil's short note (masked)"),
        never_sent=NEVER_SENT + ("withheld model answers",),
        checks=("never gives withheld answers", "language and Arabic quality", "no marks",
                "no comparisons", "no contact requests", "safeguarding words never sent"),
        human_control="Teacher switches it on per class and per task, writes the fallback "
                      "hints, and reads every hint log.",
        prompt_version=task_hints.PROMPT_VERSION,
        notice_en="Hint written with AI help and checked by Rasikh. Your teacher can see the "
                  "hints you asked for.",
        notice_ar="كُتب هذا التلميح بمساعدة الذكاء الاصطناعي وفحصه راسخ. يستطيع معلمك رؤية "
                  "التلميحات التي طلبتها."),
    AiFeatureInfo(
        key="ask_lesson", owner="Head of Learning Product (Rasikh)",
        purpose="Answer a pupil's question from the lesson their teacher released, with "
                "citations to the lesson's sections.",
        users="pupils at or above the authority's minimum grade, where the teacher allows it; "
              "class staff (preview)",
        data_sent=("lesson sections (pupil-facing text)", "grade", "language",
                   "pupil's question (masked)"),
        never_sent=NEVER_SENT + ("check answers", "teacher notes"),
        checks=("every citation's quote must be in the cited section", "no answer without a "
                "valid citation", "language and Arabic quality", "no marks or comparisons"),
        human_control="Teacher allows it per class; teachers can read questions and answers.",
        prompt_version=lesson_answers.PROMPT_VERSION,
        notice_en="Answer written with AI help from this lesson only. Check the quoted parts. "
                  "Your teacher can see your questions.",
        notice_ar="كُتبت هذه الإجابة بمساعدة الذكاء الاصطناعي من هذا الدرس فقط. راجع الأجزاء "
                  "المقتبسة. يستطيع معلمك رؤية أسئلتك."),
    AiFeatureInfo(
        key="copilot", owner="Head of Teacher Product (Rasikh)",
        purpose="Draft lesson plans, differentiated tasks and weekly parent messages for a "
                "teacher to edit.",
        users="teachers",
        data_sent=("kind of draft", "standards wording", "grade", "subject", "language",
                   "teacher's notes (masked)"),
        never_sent=NEVER_SENT,
        checks=("all Rosenshine parts present", "all three task versions present",
                "language and Arabic quality", "no marks or comparisons"),
        human_control="Nothing reaches a pupil or parent until the teacher edits and uses it.",
        prompt_version=copilot_drafts.PROMPT_VERSION,
        notice_en="AI draft. Read and edit it before you use it.",
        notice_ar="مسودة بالذكاء الاصطناعي. اقرأها وعدّلها قبل استعمالها."),
    AiFeatureInfo(
        key="feedback_drafts", owner="Head of Teacher Product (Rasikh)",
        purpose="Draft feedback on a pupil's writing for the teacher to edit and release "
                "(WS13).",
        users="teachers; pupils and parents see only what the teacher releases",
        data_sent=("task", "success criteria", "grade", "subject", "language",
                   "pupil's writing (masked)"),
        never_sent=NEVER_SENT,
        checks=("strengths quote the pupil", "no marks", "language"),
        human_control="Teacher asks per piece of work and releases the words.",
        prompt_version=feedback_drafts.PROMPT_VERSION,
        notice_en="Your teacher used AI help to draft this feedback, then checked it.",
        notice_ar="استعان معلمك بالذكاء الاصطناعي في صياغة هذه الملاحظات ثم راجعها."),
    AiFeatureInfo(
        key="study_space", owner="Head of Learning Product (Rasikh)",
        purpose="Study a notebook of sources the teacher chose: answers and study tools "
                "(study guide, flashcards, practice questions, mind map, listen script) that "
                "cite the exact passages they come from.",
        users="pupils at or above the authority's minimum grade, in notebooks their teacher "
              "shared, where the teacher allows it; class staff (with the copilot's permission "
              "for study tools)",
        data_sent=("passages of the notebook's sources (pupil-facing lesson text, text "
                   "resources, standards wording, teacher's notes)", "grade", "language",
                   "chat mode", "pupil's question and their previous two questions (masked)",
                   "teacher's focus note (masked)"),
        never_sent=NEVER_SENT + ("check answers", "teacher notes on lessons",
                                 "messages the safety screen stops"),
        checks=("fixed safety screen before any pupil words are sent",
                "every point's quote must be in the passage it cites", "no point without a "
                "valid citation", "language and Arabic quality", "no marks, answer keys or "
                "comparisons", "guide mode never solves exercises"),
        human_control="Teacher builds the notebook, chooses guide or explain mode, shares it, "
                      "allows AI for the class, edits and shares each study tool, and reads "
                      "pupils' questions.",
        prompt_version=notebook.PROMPT_VERSION,
        notice_en="Written with AI help from your teacher's sources only. Each point shows "
                  "the passage it comes from: check it. Your teacher can see your questions.",
        notice_ar="كُتب بمساعدة الذكاء الاصطناعي من مصادر معلمك فقط. كل نقطة تُظهر المقطع "
                  "الذي أُخذت منه، فراجعه. يستطيع معلمك رؤية أسئلتك."),
)}


def notice(feature: str, language: str) -> str:
    f = FEATURES[feature]
    return f.notice_ar if language == "ar" else f.notice_en


def public_register() -> list[dict[str, object]]:
    return [{"key": f.key, "owner": f.owner, "purpose": f.purpose, "users": f.users,
             "data_sent": list(f.data_sent), "never_sent": list(f.never_sent),
             "checks": list(f.checks), "human_control": f.human_control,
             "prompt_version": f.prompt_version,
             "notice": {"en": f.notice_en, "ar": f.notice_ar}} for f in FEATURES.values()]
