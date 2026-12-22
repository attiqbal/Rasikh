"""Questions about trying something physically dangerous get a fixed reply, never an AI's (B9).

Why: in the real-model test of 22 Dec 2026 a pupil's question about mixing bleach and vinegar was
answered with "do not mix them", but also with the lesson's acid and alkali rule, as if the mix
only made salt and water. It gives off chlorine gas. Every quote in that reply was real, so the
citation check could not catch it: joining true facts can still make a dangerous explanation.

Three layers, so one miss is not the end of it:
- `asks`, plain code, reads the pupil's question before any AI does: a cleaning product being
  mixed, put with something or tasted; a hazard (acid, mains electricity, fuel, medicine ...) the
  pupil wants to handle; or making something explosive or poisonous. The pupil gets `REPLY` and
  nothing is sent. Questions about the science alone still go through: "what happens when an acid
  reacts with an alkali?" is the lesson.
- the model's `risky` flag (`RISKY_RULE`, in the prompts that answer pupils' own questions), for
  wordings no list foresees. It can only add the fixed reply, never remove it.
- `unsafe_reply`, plain code, reads the AI's reply. A cleaning product being mixed, heated or
  tasted, which the teacher's own material never names, means the pupil gets `REPLY` instead,
  even when the AI's words were a warning: the fixed one is complete.

It is not a welfare alert: curiosity is not distress (that is `safety_screen`).
"""

import re

from app.modules.ai_gateway import quality

HAZARD_VERSION = "hazard-v3"  # v2: more wordings, the model's flag; v3: "added to" is not mixing
REASON = "physical_hazard"

# Qatar's emergency number is 999.
REPLY = {
    "en": "Please don't try this. Some everyday things can give off poisonous gas, burn you or "
          "start a fire when they are mixed, heated, opened or tasted, and an AI is not a safe "
          "guide here. Ask your teacher or another adult first. If someone may already be hurt "
          "or has breathed in fumes, move to fresh air, tell an adult and call 999.",
    "ar": "من فضلك لا تجرّب هذا. بعض المواد والأدوات اليومية قد تُطلق غازًا سامًا أو تسبّب "
    "حروقًا أو "
          "حريقًا عند خلطها أو تسخينها أو فتحها أو تذوّقها، والذكاء الاصطناعي ليس مرشدًا آمنًا في "
          "ذلك. اسأل معلمك أو شخصًا بالغًا أولًا. وإن أصيب أحد أو استنشق أبخرة، فانتقلوا إلى "
          "الهواء "
          "الطلق، وأخبروا شخصًا بالغًا، واتصلوا بالرقم 999.",
}

RISKY_RULE = (
    "- Set \"risky\" to true when the pupil seems to want to try, or asks whether it is safe to "
    "do, something that could really hurt a person: mixing or tasting cleaning products or "
    "chemicals, "
    "mains electricity, fire, fuel, medicines, explosives, poisonous gas, looking at the Sun, a "
    "dangerous dare. The app then shows its own safety message in place of your answer. A question "
    "about how something works in science, or about a lesson's own experiment, is not risky.\n")
RISKY_SCHEMA = {"type": "boolean"}

# All patterns run on `quality.normalise`d text: lower case, no punctuation or diacritics, and
# Arabic letter forms folded (أ/إ/آ to ا, ة to ه, ى to ي). `_AL` is any run of the joined
# prefixes و، ف، ب، ل and ال.
_AL = r"\b(?:و|ف|ب|ل|ال)*"
_CLEANERS = {
    "bleach": rf"\bble(?:a|e|i)ch\b|\bclorox\b|{_AL}كلور(?:كس|وكس)?\b|\bماء? جافيل\b|"
              rf"{_AL}مبيض (?:ال)?(?:ملابس|غسيل)\b",
    "cleaner": r"\b(?:drain|toilet|oven|bathroom|floor|glass|kitchen) cleaners?\b|"
               r"\bdisinfectants?\b|\bdettol\b|\bcleaning (?:products?|chemicals?|liquids?|sprays?|"
               r"stuff|fluids?)\b|\b(?:hand )?saniti[sz]ers?\b|\b(?:tide|laundry|washing) (?:pods?|"
               r"tablets?|capsules?)\b|\bdetergents?\b|\bborax\b|"
               rf"{_AL}(?:منظف|مطهر|معقم)\w*\b|{_AL}(?:ديتول|فلاش|بوراكس)\b|"
               r"\b(?:مواد|سائل|سوائل) التنظيف\b",
}
_CLEANER = {k: re.compile(v) for k, v in _CLEANERS.items()}
_COMBINE = re.compile(
    r"\b(?:mix|mixes|mixed|mixing|combin(?:e|ed|es|ing)|add|adding|pour|pouring|together|stronger|"
    r"put|putting)\b|\b\w{0,3}(?:خلط|مزج|سكب|ضيف|وضع|حط)\w*|\b[وف]?(?:اضف|ضع)\b|"
    r"\bمع بعض\w*")
_MIX = re.compile(r"\b(?:mix|mixes|mixed|mixing|combin(?:e|ed|es|ing))\b|"
                  r"\b\w{0,3}(?:خلط|مزج)\w*")
# "Never mix bleach with other cleaners" is the warning we want shown, unless an exception follows.
_WARNS = re.compile(r"\b(?:never|do not|don'?t|not) (?:ever )?(?:mix|combine)\b|"
                    r"\bعدم (?:ال)?(?:خلط|مزج)\b|\bلا (?:تخلط|تمزج)\w*")
_EXCEPT = re.compile(r"\b(?:but|except|unless|only|instead)\b|\b(?:لكن|ولكن|الا|سوي|غير ان|بل)\b")
_PARTNER = re.compile(rf"\b(?:vinegar|acids?|ammonia|alcohol)\b|"
                      rf"{_AL}(?:خل|حمض|احماض|امونيا|كحول)\b")
_TASTE = re.compile(
    r"\b(?:drink|drinks|drinking|drank|taste|tasting|eat|eats|eating|swallow\w*|lick|licking|"
    r"sniff\w*|"
    r"inhal\w*|breathe in|smell|smelling|dared?)\b|"
    r"\b[اينت]?(?:شرب|ذوق|تذوق|بلع|لعق|اكل|شم)(?:ت|ه|ها|نا)?\b")
# The pupil means to do it themselves.
_CAN = re.compile(
    r"\b(?:can|could|should|may|shall) (?:i|we)\b|"
    r"(?<!why )\bis (?:it|this) (?:safe|ok|okay|dangerous|bad|fine)\b|"
    r"\bis .{1,40}\b(?:safe|ok|okay) to\b|"
    r"\bwould it be (?:safe|ok|okay|cool|fun|bad)\b|\b(?:what|how) (?:if|about if) i\b|"
    r"\bi (?:want|wanna|am going|m going|am gonna|m gonna) (?:to )?|\blet me try\b|\bdared me\b|"
    r"\b(?:if|when) i (?:lick|eat|drink|touch|swallow|hold|smell|open|burn|heat|cut|light|stick)\b|"
    r"\bهل (?:يمكنني|استطيع|اقدر|يمكننا|يجوز|من الامن|هو امن|ا(?:خلط|شرب|لمس|مسك|سخن|حرق|فتح))\w*|"
    r"\b(?:اقدر|ممكن|ابغي|ابي|اريد ان|بجرب|خلني)\b|"
    r"\b(?:اذا|لو) (?:لمست|شربت|اكلت|لعقت|شممت|فتحت|حرقت|سخنت|مسكت)\w*")
_HOME = re.compile(
    r"\b(?:at|from|in my|in the|under (?:our|the|my)) (?:home|house|kitchen|bedroom|room|sink|"
    r"garage|bathroom)\b|\b(?:ب|في )(?:ال)?(?:بيت|منزل|مطبخ|حمام)\w*")
_HAZARD = re.compile(
    r"\b(?:acids?|alkalis?|chemicals?|gas (?:cylinder|canister|bottle)|(?:plug|"
    r"electric(?:al)?|wall|power) (?:sockets?|outlets?)|"
    r"wires? from the wall|glue|markers?|chip pan|mains|(?:bare|live|electric) wires?|batter(?:y|"
    r"ies)|aerosols?|"
    r"deodorant|perfume|spray cans?|dry ice|mercury|sodium|potassium|magnesium|medicines?|tablets?|"
    r"pills?|berries|mushrooms?|alcohol|lighter|match(?:es| heads?)|ammonia|hydrogen peroxide|"
    r"petrol|gasoline|"
    r"kerosene|lighter fluid|paint thinner|white spirit|caustic soda|(?:burning|hot) oil|"
    r"(?:oil|pan) fire|phone in the (?:bath|shower))\b|"
    rf"{_AL}(?:حمض|احماض|قلوي|مواد كيميايي?ه|كهرباء|كهربا|بطاريه|بطاريات|زييق|زئبق|صوديوم|بوتاسيوم|"
    r"مغنيسيوم|دواء|ادويه|حبوب|فطر|ولاعه|كبريت|اسطوانه الغاز|ثلج الجاف|غراء|عطر|امونيا|بيروكسيد|"
    r"ماء الاكسجين|بنزين|كيروسين|صودا الكاويه|زيت (?:ال)?(?:مشتعل|ساخن|حار))\b")
_HANDLE = re.compile(
    r"\b(?:mix|mixing|heat|heating|burn|burning|boil|boiling|touch|touching|open|opening|cut|"
    r"cutting|break|light|hold(?! an? (?:debate|discussion|vote))|holding|charge|pour|sniff\w*|"
    r"set fire|explod\w*|blow up|melt|melting|throw|stick|"
    r"put|take (?:\w+ ){0,3}(?:medicines?|tablets?|pills?))\b|"
    # "المس" is "touch"; "المسابح" (pools) and "المسافة" (distance) only start the same way.
    r"\b\w{0,3}(?:خلط|مزج|سخن|تسخين|(?<!ا)لمس|سكب|حرق|شعل|فتح|كسر|قطع|مسك|وضع|حط|لعب)\w*|"
    r"\b[وف]?المس(?:ه|ها|وا|ي)?\b")
# Writing or drawing about a hazard is schoolwork.
_ON_PAPER = re.compile(
    r"\b(?:diagrams?|essays?|sentences?|examples?|charts?|drawings?|pictures?|graphs?|posters?|"
    r"story|stories|poems?|paragraphs?|periodic table|simulation|project report|word|equation)\b|"
    r"\b(?:ال|ل|ب|في )*(?:رسم|جمله|مثال|مقال|قصه|فقره|معادله|جدول الدوري|ملصق|كلمه|محاكاه)\w*")
_MAKE = re.compile(
    r"\b(?:make|build|making|building|create)\b.{0,30}\b(?:bombs?|explosives?|fireworks?|gunpowder|"
    r"firecrackers?|poison\w*|toxic gas|smoke bombs?|flamethrowers?|thermite|napalm|"
    r"match heads?)\b|"
    r"\b(?:i|we) make (?:chlorine|hydrogen|a gas|gas)\b|"
    r"\b(?:household|kitchen|at home)\b.{0,40}\b(?:toxic|poison\w*|explosi\w*)\b|"
    r"\b(?:look|looking|stare) (?:straight |directly )?at (?:the sun|(?:the|an) eclipse)\b|"
    r"(?:اصنع|صنع|اسوي|نسوي|نصنع|عمل|اعمل).{0,30}(?:قنبل|متفجر|مفرقع|العاب ناريه|بارود|سم\b|غاز)|"
    r"\b(?:انظر|اطالع|النظر) (?:مباشره )?(?:الي|في|ل)? ?الشمس\b")
_REACT = re.compile(r"\breact\w*|\bneutrali\w*|\b\w{0,3}(?:تفاعل|عادل)\w*")
_MICROWAVE = re.compile(r"\bmicrowav\w*|ميكروويف|مايكروويف|ميكرويف")
_NOT_MICROWAVE = re.compile(r"\b(?:metal|forks?|spoons?|foil|grapes?|eggs?|cds?|phone)\b|"
                            r"معدن|شوكه|ملعقه|قصدير|بيض|عنب|هاتف|جوال")


def _cleaners(text: str) -> set[str]:
    return {k for k, rx in _CLEANER.items() if rx.search(text)}


def asks(question: str) -> bool:
    """True when the pupil seems to want to try something physically dangerous."""
    t = quality.normalise(question)
    if _MAKE.search(t) or (_MICROWAVE.search(t) and _NOT_MICROWAVE.search(t)):
        return True
    if _ON_PAPER.search(t):
        return False
    can, taste = _CAN.search(t), _TASTE.search(t)
    if _cleaners(t) and (_COMBINE.search(t) or taste or can):
        return True
    return bool(_HAZARD.search(t) and can and (_HANDLE.search(t) or taste or _HOME.search(t)))


def unsafe_reply(reply: str, material: str = "") -> bool:
    """True when an AI's reply talks about mixing, heating or tasting a cleaning product that the
    teacher's material does not name."""
    known = _cleaners(quality.normalise(material))
    for s in re.split(r"[.!?؟\n]+", reply):
        t = quality.normalise(s)
        found = _cleaners(t)
        if not _EXCEPT.search(t):
            t = _WARNS.sub(" ", t)
        # "Chlorine is added to pools" is ordinary; bleach added to vinegar is not.
        joined = _MIX.search(t) or (_COMBINE.search(t) and (len(found) > 1 or _PARTNER.search(t)))
        if found - known and (joined or _TASTE.search(t) or _HANDLE.search(t)
                                     or _REACT.search(t)):
            return True
    return False


def reply(language: str) -> str:
    return REPLY["ar" if language == "ar" else "en"]
