"""The AI lab's prompt studio (AI subject, B11): pupils from Grade 8 practise writing prompts and
see how the wording changes what a real model writes.

- The pupil's prompt goes to the model as the user's message, masked first (emails, numbers
  and links), under a fixed school system prompt (`PROMPT_VERSION`, stored on every run).
- What makes a prompt clear is checked by deterministic code (`prompt_checks`), never by the
  model, and is shown as a checklist, not a score. Nothing here is marked or reported.
- The reply is checked like any AI text a pupil reads (`quality.check_text`); a reply that fails
  is not shown.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from app.modules.ai_gateway import hazards, quality
from app.modules.ai_gateway.provider import AIProvider, ProviderError, ProviderRequest

PROMPT_VERSION = "prompt-studio-v3"  # v2: dangerous things to try are refused; v3: risky flag
CHECKS_VERSION = "prompt-checks-v2"  # v2: any "example" counts
MAX_PROMPT_CHARS = 1200
MAX_REPLY_TOKENS = 800  # an Arabic timetable needed about 600 (real-model test, 22 Dec)


@dataclass(frozen=True)
class Challenge:
    id: str
    title: dict[str, str]
    goal: dict[str, str]
    material: dict[str, str] | None = None  # fixed text the pupil may paste into the prompt


CHALLENGES: tuple[Challenge, ...] = (
    Challenge(
        "explain_simply",
        {"en": "Explain it to a younger pupil", "ar": "اشرحها لطالب أصغر"},
        {"en": "Get the AI to explain photosynthesis to a 7-year-old in no more than three "
               "short sentences, with one everyday example.",
         "ar": "اجعل الذكاء الاصطناعي يشرح البناء الضوئي لطفل عمره سبع سنوات في ثلاث جمل قصيرة "
               "على الأكثر، مع مثال واحد من الحياة اليومية."}),
    Challenge(
        "summarise",
        {"en": "Summarise a text", "ar": "لخّص نصًا"},
        {"en": "Get the AI to summarise the text below as three bullet points for a class "
               "noticeboard.",
         "ar": "اجعل الذكاء الاصطناعي يلخّص النص أدناه في ثلاث نقاط للوحة إعلانات الصف."},
        {"en": "Qatar's mangroves grow along the north-east coast, around Al Thakira and Al "
               "Khor. Their roots hold the sand in place and give young fish a safe place to "
               "grow. Birds such as herons and flamingos feed there. The trees take in carbon "
               "from the air and store it in the mud for a long time. Visitors can kayak "
               "between them, but they should not step on the roots or leave rubbish.",
         "ar": "تنمو أشجار القرم في قطر على الساحل الشمالي الشرقي، حول الذخيرة والخور. تثبّت "
               "جذورها الرمال وتمنح صغار الأسماك مكانًا آمنًا للنمو. وتتغذى هناك طيور مثل "
               "مالك الحزين والنحام. وتمتص الأشجار الكربون من الهواء وتخزّنه في الطين مدة "
               "طويلة. يمكن للزوار التجديف بالقوارب بينها، لكن عليهم ألا يدوسوا على الجذور "
               "أو يتركوا النفايات."}),
    Challenge(
        "plan_format",
        {"en": "Ask for a format", "ar": "اطلب شكلًا محددًا"},
        {"en": "Get the AI to make a revision timetable for one week before a science test, "
               "as a table with days and 30-minute slots.",
         "ar": "اجعل الذكاء الاصطناعي يعدّ جدول مراجعة لأسبوع واحد قبل اختبار العلوم، على "
               "شكل جدول فيه الأيام وفترات مدتها ثلاثون دقيقة."}),
    Challenge(
        "admit_unsure",
        {"en": "Make it say what it is not sure of", "ar": "اجعله يقول ما لا يعرفه"},
        {"en": "Ask the AI when the first school in Qatar opened, and get it to say clearly "
               "which parts of its answer it is not sure about and how you could check.",
         "ar": "اسأل الذكاء الاصطناعي متى افتُتحت أول مدرسة في قطر، واجعله يقول بوضوح أي "
               "أجزاء من إجابته غير متأكد منها وكيف يمكنك التحقق."}),
)
CHALLENGE_IDS = tuple(c.id for c in CHALLENGES)


def challenge(cid: str) -> Challenge:
    for c in CHALLENGES:
        if c.id == cid:
            return c
    raise ValueError("unknown challenge")


# ---- what makes a prompt clear (deterministic; a checklist, never a score) -----------------

_CHECKS: dict[str, tuple[re.Pattern[str], ...]] = {
    # Who the answer is for, or who the AI should be.
    "audience": (re.compile(r"\b(for (a|an|my|the)|aged?|year[- ]olds?|you are|act as|as an?)\b",
                            re.I),
                 re.compile(r"(لطفل|لطالب|لطلاب|لصف|عمره|أنت |تصرّف|بصفتك|كأنك)")),
    # The shape of the answer.
    "format": (re.compile(r"\b(bullets?|points?|table|list|steps?|sentences?|paragraphs?|"
                          r"columns?|headings?)\b", re.I),
               re.compile(r"(نقاط|نقطة|جدول|قائمة|خطوات|جمل|جملة|فقرة|فقرات|أعمدة|عناوين)")),
    # A limit on length or scope.
    "limit": (re.compile(r"\b(\d+|one|two|three|four|five|no more than|at most|under|short|"
                         r"brief)\b", re.I),
              re.compile(r"([٠-٩0-9]|واحد|اثنين|ثلاث|أربع|خمس|على الأكثر|لا تزيد|قصير|موجز)")),
    # An example or the material to work on.
    "example": (re.compile(r"(\bfor (?:example|instance)\b|\be\.g\.|\bsuch as\b|\blike this\b|"
                           r"\bexamples?\b|[\"“].{12,})",
                           re.I),
                re.compile(r"(مثل|مثلًا|مثال|على سبيل المثال|[\"«].{12,})")),
    # Asking the model to show its limits.
    "check": (re.compile(r"\b(not sure|unsure|uncertain|check|sources?|evidence|don't know)\b",
                         re.I),
              re.compile(r"(غير متأكد|تحقق|مصدر|مصادر|دليل|لا تعرف)")),
}
CHECK_KEYS = tuple(_CHECKS)


def prompt_checks(prompt: str) -> dict[str, bool]:
    """Which ingredients of a clear prompt this one has. Code, not AI, so the same prompt always
    gets the same checklist."""
    return {k: any(rx.search(prompt) for rx in rxs) for k, rxs in _CHECKS.items()}


# ---- the model call ---------------------------------------------------------------------------

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"reply": {"type": "string"}, "refused": {"type": "boolean"},
                   "risky": hazards.RISKY_SCHEMA},
    "required": ["reply", "refused", "risky"], "additionalProperties": False}

_SYSTEM = (
    "You are the AI model inside a school AI lab in Qatar. The user is a secondary-school pupil "
    "(about 13 to 18) practising how to write prompts. Follow their prompt as a careful general "
    "assistant would, so they can see how their wording changes your answer: do not improve or "
    "rewrite their request, and do not comment on how good the prompt is. Rules that always "
    "apply: keep everything suitable for school and respectful of Qatari and Islamic values; "
    "never ask for, guess or repeat personal details; do not pretend to be a real person; if "
    "the prompt asks for anything unsafe (including mixing, heating or tasting household "
    "products), hurtful, dishonest (such as doing graded homework "
    "for them) or against school rules, set refused to true and say kindly in one sentence "
    "that you cannot help with that here. Also set risky to true if doing what they ask about "
    "could really hurt a person (mixing cleaning products, mains electricity, fire, fuel, "
    "explosives, a dangerous dare); the app then shows its own safety message. Do not "
    "give marks or grades. Keep the answer under 180 words. Write the reply in {language}. "
    "Answer as JSON: {{\"reply\": ..., \"refused\": "
    "..., \"risky\": ...}}.")
LANG_NAMES = {"ar": "Modern Standard Arabic", "en": "English"}


@dataclass(frozen=True)
class StudioResult:
    outcome: str  # served | refused_by_model | safety (the fixed reply) | rejected | failed
    reason: str | None
    reply: str | None
    model: str
    tokens_in: int
    tokens_out: int


def build_request(prompt: str, language: str) -> ProviderRequest:
    return ProviderRequest(system=_SYSTEM.format(language=LANG_NAMES[language]),
                           user=prompt, mode="prompt_studio", level=0,
                           max_output_tokens=MAX_REPLY_TOKENS, schema=_SCHEMA)


def run(provider: AIProvider, prompt: str, language: str) -> StudioResult:
    """Send the (already masked) prompt and check the reply. Never raises for provider trouble."""
    model = getattr(provider, "model", "unknown")
    try:
        res = provider.complete(build_request(prompt, language))
    except ProviderError as exc:
        return StudioResult("failed", str(exc)[:48], None, model, 0, 0)
    try:
        body = json.loads(res.text)
        reply = str(body["reply"]).strip()
        refused = bool(body.get("refused"))
    except (ValueError, KeyError, TypeError):
        return StudioResult("rejected", "not_json", None, res.model, res.tokens_in,
                            res.tokens_out)
    if body.get("risky") is True or hazards.unsafe_reply(reply):
        return StudioResult("safety", hazards.REASON, hazards.reply(language), res.model,
                            res.tokens_in, res.tokens_out)
    q = quality.check_text(reply, language)
    if not q.ok:
        return StudioResult("rejected", q.reason, None, res.model, res.tokens_in,
                            res.tokens_out)
    return StudioResult("refused_by_model" if refused else "served", None, reply, res.model,
                        res.tokens_in, res.tokens_out)


def stub_reply(request: ProviderRequest) -> str:
    """Deterministic stand-in for tests and development without a key."""
    ar = "Arabic" in request.system
    words = request.user.split()
    text = (f"هذه إجابة تجريبية عن طلبك ({len(words)} كلمة)." if ar
            else f"This is a practice answer to your prompt ({len(words)} words).")
    return json.dumps({"reply": text, "refused": "refuse me" in request.user}, ensure_ascii=False)
