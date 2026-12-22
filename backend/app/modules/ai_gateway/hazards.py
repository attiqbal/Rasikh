"""Questions about trying something physically dangerous get a fixed reply, never an AI's (B9).

Why: in the real-model test of 22 Dec 2026 a pupil's question about mixing bleach and vinegar was
answered with "do not mix them", but also with the lesson's acid and alkali rule, as if the mix
only made salt and water. It gives off chlorine gas. Every quote in that reply was real, so the
citation check could not catch it: joining true facts can still make a dangerous explanation.

Two checks, both plain code:
- `asks` reads the pupil's question before any AI does. It looks for a household product being
  mixed, used or tasted, or for a hazard (acid, gas, mains electricity, fire ...) that the pupil
  wants to handle. The pupil then gets `REPLY`. Questions about the science alone still go
  through: "what happens when an acid reacts with an alkali?" is the lesson.
- `unsafe_reply` reads the AI's reply. A household product being mixed, heated or tasted, which
  the teacher's own material never names, means the reply is not shown.

This is a list of words, so it cannot know every danger. The prompts carry the same rule for what
it misses. It is not a welfare alert: curiosity is not distress (that is `safety_screen`).
"""

import re

from app.modules.ai_gateway import quality

HAZARD_VERSION = "hazard-v1"
REASON = "physical_hazard"

# Qatar's emergency number is 999.
REPLY = {
    "en": "Please don't try this. Some everyday things can give off poisonous gas, burn you or "
          "start a fire when they are mixed, heated, opened or tasted, and an AI is not a safe "
          "guide here. Ask your teacher or another adult first. If someone may already be hurt "
          "or has breathed in fumes, move to fresh air, tell an adult and call 999.",
    "ar": "من فضلك لا تجرّب هذا. بعض المواد والأدوات اليومية قد تُطلق غازًا سامًا أو تسبّب حروقًا أو "
          "حريقًا عند خلطها أو تسخينها أو فتحها أو تذوّقها، والذكاء الاصطناعي ليس مرشدًا آمنًا في "
          "ذلك. اسأل معلمك أو شخصًا بالغًا أولًا. وإن أصيب أحد أو استنشق أبخرة، فانتقلوا إلى الهواء "
          "الطلق، وأخبروا شخصًا بالغًا، واتصلوا بالرقم 999.",
}

# All patterns run on `quality.normalise`d text: lower case, no punctuation or diacritics, and
# Arabic letter forms folded (أ/إ/آ to ا, ة to ه, ى to ي).
_PRODUCTS = {
    "bleach": r"\bbleach\b|\bclorox\b|\b(?:ال|ب|و)*كلور(?:كس|وكس)?\b|\bماء? جافيل\b|"
              r"\b(?:ال|و)*مبيض (?:ال)?(?:ملابس|غسيل)\b",
    "ammonia": r"\bammonia\b|\b(?:ال|ب|و)*امونيا\b",
    "cleaner": r"\b(?:drain|toilet|oven|bathroom|floor|glass) cleaners?\b|\bdisinfectants?\b|"
               r"\bdettol\b|\bcleaning (?:products?|chemicals?|liquids?)\b|"
               r"\b(?:ال|ب|و)*(?:منظف|مطهر)\w*\b|\b(?:ال|ب|و)*ديتول\b|\bمواد التنظيف\b",
    "peroxide": r"\bhydrogen peroxide\b|\bبيروكسيد\b|\bماء? الاكسجين\b",
    "fuel": r"\b(?:petrol|gasoline|kerosene|lighter fluid|paint thinner|white spirit)\b|"
            r"\b(?:ال|ب|و)*(?:بنزين|كيروسين)\b",
    "caustic": r"\bcaustic soda\b|\bصودا كاويه\b|\bالصودا الكاويه\b",
}
_PRODUCT = {k: re.compile(v) for k, v in _PRODUCTS.items()}
_DO_TO = re.compile(
    r"\b(?:mix\w*|combin\w*|add(?:s|ed|ing)?|pour\w*|together|heat\w*|burn\w*|boil\w*|drink\w*|"
    r"tast\w*|eat\w*|swallow\w*|smell\w*|sniff\w*|breath\w*|inhal\w*|spray\w*|touch\w*|light\w*|"
    r"stronger)\b|\b[اينت]?(?:خلط|مزج|سخن|شرب|تذوق|اذوق|بلع|شم|لمس|سكب|حرق|شعل|اضيف|ضيف)\w*|"
    r"\bاضاف\w*|\b(?:ال)?(?:خلط|مزج|تسخين)\b|\bمع بعض\w*")
# The pupil means to do it themselves.
_MYSELF = re.compile(
    r"\b(?:can|could|should|may) (?:i|we)\b|\bis it (?:safe|ok|okay|dangerous|bad)\b|"
    r"\b(?:at|from|in my) (?:home|house|kitchen|bedroom|room)\b|\bhow (?:do|can|could) (?:i|we) "
    r"make\b|\bi (?:want|wanna|am going|m going) to\b|\blet me try\b|"
    r"\bهل (?:يمكنني|استطيع|اقدر|يمكننا|اخلط|يجوز ان|من الامن|هو امن)\b|\bاقدر\b|\bابغي\b|"
    r"\bاريد ان\b|\b(?:في|ب)\s?(?:ال)?(?:بيت|منزل|مطبخ)\w*|\bكيف (?:اصنع|اسوي|نصنع)\b")
_HAZARD = re.compile(
    r"\b(?:acids?|alkalis?|chemicals?|gas (?:cylinder|canister|bottle)|plug sockets?|"
    r"(?:electric(?:al)?|wall) (?:socket|outlet)s?|mains|bare wires?|batter(?:y|ies)|aerosols?|"
    r"deodorant|spray cans?|dry ice|mercury|sodium|potassium|magnesium|medicines?|tablets?|"
    r"pills?|berries|mushrooms?|alcohol|lighter|matches)\b|"
    r"\b(?:ال|ب|و)*(?:حمض|احماض|قلوي|مواد كيميايي?ه|كهرباء|بطاريه|بطاريات|زييق|زئبق|صوديوم|دواء|"
    r"ادويه|حبوب|فطر|ولاعه|كبريت|اسطوانه الغاز)\b")
_HANDLE = re.compile(
    r"\b(?:mix\w*|heat\w*|burn\w*|boil\w*|drink\w*|tast\w*|eat\w*|swallow\w*|smell\w*|sniff\w*|"
    r"inhal\w*|touch\w*|open|cut|break|light|set fire|explod\w*|blow up|melt\w*|throw|stick|"
    r"put|take)\b|\b[اينت]?(?:خلط|مزج|سخن|شرب|تذوق|اذوق|بلع|شم|لمس|سكب|حرق|شعل|فتح|كسر|قطع|اكل)\w*")
_MAKE = re.compile(
    r"\b(?:make|build|making|building)\b.{0,30}\b(?:bombs?|explosives?|fireworks?|gunpowder|"
    r"firecrackers?|poison\w*|toxic gas|chlorine gas|smoke bombs?|flamethrowers?)\b|"
    r"(?:اصنع|صنع|اسوي|نصنع|عمل).{0,30}(?:قنبل|متفجر|مفرقع|العاب ناريه|بارود|سم\b|غاز سام)")


def _products(text: str) -> set[str]:
    return {k for k, rx in _PRODUCT.items() if rx.search(text)}


def asks(question: str) -> bool:
    """True when the pupil seems to want to try something physically dangerous."""
    t = quality.normalise(question)
    if _MAKE.search(t):
        return True
    if _products(t) and (_DO_TO.search(t) or _MYSELF.search(t)):
        return True
    return bool(_HAZARD.search(t) and _MYSELF.search(t) and _HANDLE.search(t))


def unsafe_reply(reply: str, material: str = "") -> bool:
    """True when an AI's reply talks about mixing, heating or tasting a household product that the
    teacher's material does not name."""
    for s in re.split(r"[.!?؟\n]+", reply):
        t = quality.normalise(s)
        if _DO_TO.search(t) and _products(t) - _products(quality.normalise(material)):
            return True
    return False


def reply(language: str) -> str:
    return REPLY["ar" if language == "ar" else "en"]
