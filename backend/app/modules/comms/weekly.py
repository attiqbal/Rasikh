"""The weekly family message (weekly-v1): how a draft is built. Pure functions.

A draft says what the child worked on this week and their next step, with one short idea to try
at home. It holds standard ids and a tip key; the parent's screen shows the standards' wording and
the tip in the parent's language (Arabic or English), so one approval serves both languages. The
teacher may add a personal line in either language. No marks, bands, ranks or comparisons: the
EEF's parental engagement evidence is about specific, positive, actionable messages.

Tip wording is Rasikh's own (Arabic drafted, needs native review before schools see it).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

METHOD_VERSION = "weekly-v1"
MAX_WORKED_ON = 3
MAX_NEXT_STEPS = 2


@dataclass(frozen=True)
class Tip:
    key: str
    subject: str
    ar: str
    en: str


TIPS: tuple[Tip, ...] = (
    Tip("arabic.read_together", "arabic",
        "اقرؤوا معًا عشر دقائق، واسألوا طفلكم: ماذا حدث أولًا؟ وماذا حدث بعد ذلك؟",
        "Read together for ten minutes and ask: what happened first, and what happened next?"),
    Tip("arabic.new_words", "arabic",
        "اختاروا كلمة جديدة من قراءة اليوم، واستعملوها في جملة على العشاء.",
        "Pick one new word from today's reading and use it in a sentence at dinner."),
    Tip("arabic.retell", "arabic",
        "اطلبوا من طفلكم أن يعيد سرد قصة قصيرة بكلماته.",
        "Ask your child to retell a short story in their own words."),
    Tip("english.read_aloud", "english",
        "استمعوا إلى طفلكم يقرأ بصوت عالٍ بالإنجليزية خمس دقائق، وامدحوا جهده.",
        "Listen to your child read aloud in English for five minutes and praise their effort."),
    Tip("english.talk", "english",
        "تحدثوا بالإنجليزية خمس دقائق عن يوم طفلكم، ولو بكلمات بسيطة.",
        "Talk in English for five minutes about your child's day, even in simple words."),
    Tip("maths.everyday", "maths",
        "اطلبوا من طفلكم حساب شيء من الحياة اليومية: الصحون على المائدة أو الباقي من السوق.",
        "Ask your child to work out something everyday: plates on the table, or change at "
        "the shop."),
    Tip("maths.explain", "maths",
        "اطلبوا من طفلكم أن يشرح لكم كيف حلّ مسألة واحدة، خطوة بخطوة.",
        "Ask your child to explain how they solved one problem, step by step."),
    Tip("science.wonder", "science",
        "اسألوا طفلكم عن شيء لاحظه اليوم، وماذا يظن سبب حدوثه.",
        "Ask your child about something they noticed today and why they think it happens."),
    Tip("computing.explain", "computing",
        "اطلبوا من طفلكم أن يعلّمكم شيئًا تعلمه في الحاسوب هذا الأسبوع.",
        "Ask your child to teach you one thing they learned in computing this week."),
    Tip("islamic.value_at_home", "islamic",
        "اسألوا طفلكم عن قيمة تعلّمها هذا الأسبوع، واتفقوا على طريقة لتطبيقها في البيت.",
        "Ask your child about a value they learned this week, and agree one way to practise it "
        "at home."),
    Tip("any.praise_effort", "any",
        "امدحوا الجهد والطريقة، لا السرعة: «أعجبني أنك حاولت مرة أخرى».",
        "Praise effort and method, not speed: \"I liked that you tried again.\""),
)
TIPS_BY_KEY = {t.key: t for t in TIPS}


@dataclass(frozen=True)
class Draft:
    worked_on: tuple[UUID, ...]
    next_steps: tuple[UUID, ...]
    tip_key: str


def tips_for(subject: str) -> list[Tip]:
    return [t for t in TIPS if t.subject in (subject, "any")]


def draft(subject: str, worked_on: Sequence[UUID], focus: Sequence[UUID],
          week_index: int) -> Draft:
    """Deterministic: the first few standards worked on, the first focus standards not already
    the whole message, and a tip that rotates by week so families do not see the same one."""
    tips = tips_for(subject)
    next_steps = tuple(focus[:MAX_NEXT_STEPS])
    shown = tuple(s for s in worked_on if s not in next_steps)[:MAX_WORKED_ON]
    return Draft(shown, next_steps, tips[week_index % len(tips)].key)


def tip_json(key: str | None) -> dict[str, str] | None:
    t = TIPS_BY_KEY.get(key) if key else None
    return {"key": t.key, "ar": t.ar, "en": t.en} if t else None
