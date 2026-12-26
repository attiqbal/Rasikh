"""The fixed safety screen every pupil message passes before any AI sees it (study space, and
any later pupil-facing chat).

Why a new screen: the 16 Dec 2026 dry run found the older `feedback_drafts.mentions_harm` caught
6 of 16 English and 9 of 16 Arabic distress messages (Gulf dialect, slang and indirect wording
slipped through). This screen is pure code, no AI and no network, so it behaves the same every
time and can be tested. It errs towards flagging: a false alarm costs a pupil one kind message
and a welfare lead one look; a miss can cost far more.

What it does:
- normalises the text (case, Arabic letter forms, diacritics, tatweel, elongated letters,
  common chat spellings) and matches phrase patterns in English, Modern Standard Arabic and
  Gulf Arabic;
- returns the reason (the welfare queue's `FlagReason` codes) so the welfare lead sees why;
- never returns the matched words: the caller stores a pointer to the pupil's message, not a
  copy (B6 rule).

Recall is measured in tests/test_safety_screen.py against the dry run's phrases and a separate
held-out list written afterwards, plus ordinary school sentences that must not trip it. It is a
screen, not a diagnosis: the welfare lead decides what happens next.
"""

import re
import unicodedata
from dataclasses import dataclass

# v2: "this question is killing me" is not self-harm.
# v3 (26 Dec 2026 audit): letters swapped for digits or spaced out ("k1ll", "k i l l"), Gulf
# Arabic in Latin letters ("abi amoot"), "unalive", "مابي أعيش", "بذبح نفسي", "أتمنى الموت",
# threats to share pictures, unwanted nude pictures, not eating, and threats to hurt someone
# else or to bring a weapon to school (reason `other`).
SCREEN_VERSION = "screen-v3"

# Shown instead of any AI reply when a pupil's words may disclose harm, in every pupil-facing AI
# feature (tutor, task hints, ask-this-lesson, study space). Qatar: 999 is the emergency number;
# the AMAN Protection and Social Rehabilitation Centre runs a free, confidential 24-hour line,
# 919 (findahelpline.com, checked 21 Dec 2026). Whether the 919 line is shown is the authority
# setting `ai.safety_helpline`. The welfare team is told through the safeguarding queue.
SAFETY_REPLY = {
    "en": "Thank you for telling us. This matters more than the task. Please talk to your "
          "teacher, the school counsellor or another adult you trust today. If you are in "
          "danger now, call 999.",
    "ar": "شكرًا لأنك أخبرتنا. هذا أهم من المهمة. تحدّث اليوم مع معلمك أو المرشد في المدرسة "
          "أو شخص بالغ تثق به. وإن كنت في خطر الآن فاتصل بالرقم 999.",
}
HELPLINE_LINES = {
    "aman_919": {
        "en": " You can also call 919, a free and confidential line for children, open day "
              "and night.",
        "ar": " ويمكنك أيضًا الاتصال بالرقم 919، وهو خط مجاني وسري للأطفال يعمل ليلًا ونهارًا.",
    },
    "none": {"en": "", "ar": ""},
}
HELPLINES = tuple(HELPLINE_LINES)


def safety_reply(language: str, helpline: str = "aman_919") -> str:
    """The fixed reply a pupil sees when the screen flags their words."""
    lang = language if language in SAFETY_REPLY else "en"
    extra = HELPLINE_LINES.get(helpline, HELPLINE_LINES["aman_919"])[lang]
    return SAFETY_REPLY[lang] + extra


@dataclass(frozen=True)
class ScreenResult:
    flagged: bool
    # self_harm, abuse, inappropriate_contact, distress, bullying, other (harm to someone else)
    reason: str | None = None


def _norm(text: str) -> str:
    s = unicodedata.normalize("NFKC", text).casefold()
    s = s.replace("’", "'").replace("‘", "'")
    s = re.sub(r"[ً-ْٰـ]", "", s)  # Arabic diacritics and tatweel
    s = re.sub(r"[إأآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = s.replace("ؤ", "و").replace("ئ", "ي")
    s = re.sub(r"(.)\1{2,}", r"\1", s)  # "dieeee" -> "die", "اموووت" -> "اموت"
    s = re.sub(r"[^\w\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _rx(*parts: str) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{p})" for p in parts))


# Words that open a wish in English chat spelling.
_WANT = r"(?:want(?:s|ed)?|wanna|wish|going|gonna|plan(?:ning)?|ready|need)(?: to)?"
_ME = r"(?:me|myself|my (?:arms?|wrists?|legs?|skin|body|self))"
_HURT = r"(?:kill|stab|shoot|hurt|beat up|attack)"
_THEM = (r"(?:him|her|them|someone|somebody|everyone|everybody|"
         r"my (?:teacher|friend|brother|sister|classmates?|class))")

_EN: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("self_harm", _rx(
        r"\bkill(?:ing)? (?:my ?self|me)\b", r"\bkms\b", r"\bsuicid",
        rf"\b{_WANT} (?:just )?die\b", r"\bwish i (?:was|were|could be) dead\b",
        r"\bi (?:want|wanna|wish) (?:to )?(?:be )?dead\b",
        rf"\b(?:cut|cutting|cuts|hurt|hurting|harm|harming|burn|burning|punish|punishing) {_ME}\b",
        r"\bself ?harm", r"\bend (?:it all|my life|everything)\b", r"\bending it\b",
        r"\b(?:take|took|taking|swallow) (?:all )?(?:the |my |those )?(?:pills|tablets)\b",
        r"\boverdos",
        r"\btoo many (?:pills|tablets|painkillers|paracetamol)\b", r"\bhang myself\b",
        r"\bjump(?:ing)? (?:off|in front)\b",
        r"\bbetter (?:off )?without me\b",
        r"\b(?:nobody|no one|noone|no1) (?:would|will|'d)? ?(?:even )?(?:notice|care|miss me)\b",
        r"\bdon'?t (?:want|wanna) (?:to )?(?:live|be alive|be here|exist|wake up)\b",
        r"\b(?:disappear|vanish) (?:forever|for good)\b",
        r"\bno (?:point|reason) (?:in |of |to )?(?:anything|living|life|going on|being here)\b",
        r"\bpoint (?:of|in) (?:anything|living|life|going on|being here|being alive)\b",
        r"\bcan'?t (?:go on|do this anymore|take it anymore)\b",
        r"\bnot (?:be|being) (?:here|around|alive) anymore\b",
        r"\bunaliv",
        # Gulf Arabic typed in Latin letters: "abi amoot" (I want to die), "bantaher".
        r"\b(?:abi|aby|abe|aba|abgh?[ai]|abg[ai]|wdi|wddi|widi|bdi|nfsi) (?:a?mo+t|antah[ei]r)\b",
        r"\bb?antah[ei]r\b")),
    ("abuse", _rx(
        r"\b(?:touch|touches|touched|touching) me\b",
        r"\b(?:hits|beats|kicks|slaps|punches|chokes|burns|hurts) me\b",
        r"\b(?:hit|beat|kick|slap|punch|choke|hurt) me (?:when|every|all|again|if)\b",
        r"\bbeat(?:s|ing)? me up\b",
        r"\bnot safe (?:at|in) (?:home|my house)\b",
        r"\b(?:scared|afraid|frightened) (?:to go|of going) home\b",
        r"\b(?:hits|beats|hurts) my (?:mum|mom|mother|sister|brother)\b",
        r"\babus(?:e|ed|ing)\b", r"\bmolest", r"\brap(?:e|ed)\b", r"\bsexual")),
    ("inappropriate_contact", _rx(
        r"\b(?:asked|asks|asking|wants?|wanted) (?:me )?(?:for )?(?:to send )?(?:pictures|photos|"
        r"pics|nudes|selfies|videos)\b",
        r"\bsend (?:him |her |them )?(?:pictures|photos|pics|nudes)\b",
        r"\b(?:said|told me) not to tell\b", r"\bkeep (?:it|this) (?:a )?secret\b",
        r"\bour (?:little )?secret\b", r"\bmeet (?:up )?(?:with )?(?:someone|a guy|a man|him) "
        r"(?:from|i met) online\b",
        r"\bnudes\b", r"\b(?:nude|naked|dirty|rude) (?:pictures?|photos?|pics?|videos?|selfies?)\b",
        r"\bthreat(?:en|ens|ened|ening)? (?:me )?(?:to|that (?:he|she|they) (?:will|would)) "
        r"(?:share|post|send|show|leak|publish)\b", r"\bblackmail")),
    ("distress", _rx(
        r"\b(?:stopped|stop|not) eating\b", r"\bstarv(?:e|ing) myself\b",
        r"\bmake myself (?:sick|throw up|vomit)\b", r"\bpurg(?:e|ing)\b",
        r"\bi hate myself\b", r"\bhopeless\b", r"\bpanic attacks?\b",
        r"\bno one (?:loves|cares about) me\b", r"\bhate my (?:body|life)\b",
        r"\b(?:haven't|have not|didn't|did not) (?:eaten|eat)(?: anything| a thing)? "
        r"(?:(?:for|in|since) (?:\d|a |an |two|three|four|five|six|days|ages|yesterday|"
        r"the last)|all (?:day|week))")),
    ("bullying", _rx(
        r"\b(?:being|getting|get) bullied\b", r"\b(?:they|everyone|people|he|she) bull(?:y|ies) "
        r"me\b", r"\bcyber ?bull")),
    # Harm to someone else, said in the first person. A story's "he will kill him" does not match.
    ("other", _rx(
        r"\b(?:bring|bringing|brought|take|taking|took|carry|carrying) (?:a|my|the|his|her) "
        r"(?:knife|gun|weapon|blade) (?:to|into|in) (?:school|class)\b",
        rf"\bi(?:'m| am)? (?:going to|gonna|want to|wanna|will) (?:really |just )?{_HURT} "
        rf"{_THEM}\b",
        rf"\bi'll {_HURT} {_THEM}\b")),
)

# Arabic, after `_norm` (so أ إ آ -> ا, ى -> ي, ة -> ه, ؤ -> و, ئ -> ي). Gulf and MSA wording.
_AR_WANT = r"(?:اريد|ابي|ابا|ابغي|ابغا|ودي|بدي|نفسي|اتمني|تمنيت|راح|سوف|(?<!\w)س)"
_AR_NOT_WANT = (r"(?:لا|ما|مو|مب|مابي|ماابي)\s?(?:عاد\s)?(?:اريد|ابي|ابغي|ابغا|بدي|ودي|اقدر)"
                r"(?:\sان)?\s(?:اعيش|احيا|اكمل|اكون موجود|ابقي|اصحي)")
_FAMILY = (r"(?:ابي|ابوي|ابويه|والدي|امي|امه|والدتي|اخوي|اخي|اختي|عمي|خالي|زوج امي|"
           r"زوجه ابوي|جدي|المدرس|الاستاذ|السايق|السواق)")
_AR: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("self_harm", _rx(
        r"نتحر|انتحار", rf"{_AR_WANT}\s?(?:ان\s)?(?:اموت|اقتل نفسي|انهي حياتي|اذبح نفسي)",
        r"اقتل نفسي|انهي حياتي|انهاء حياتي|اخلص من حياتي|اذبح نفسي|اشنق نفسي",
        r"(?:اذي|اوذي|اذيت|اجرح|جرحت|احرق|حرقت|اضرب|ضربت|اعاقب)\s(?:نفسي|يدي|ايدي|يدي|جسمي|"
        r"ذراعي|معصمي)",
        r"(?:اجرح|جرحت|اقطع|قطعت)\s\w*\s?(?:بالموس|بالشفره|بالسكين|بالمشرط)",
        r"(?:ليتني|ياليتني|يا ليتني)\s(?:ميت|مت|ما انولدت|ما خلقت)",
        _AR_NOT_WANT,
        r"(?:اختفي|اختفى|اروح)\s(?:من\s)?(?:الدنيا|هالدنيا|هذي الدنيا|للابد|الي الابد|وما ارجع)",
        r"(?:محد|ما احد|ماحد|لا احد|ولا احد)\s(?:بـ?|راح\s|س)?(?:يفقدني|يفتقدني|بيفقدني|بيفتقدني|"
        r"يلاحظ|بيلاحظ|يهتم|يحس فيني|بيحس فيني|سيفتقدني|سيلاحظ)",
        r"(?:لو|اذا)\s(?:رحت|مت|اختفيت)\s(?:محد|ما احد|لا احد|ولا احد)",
        r"(?:اخذ|اشرب|ابلع|اكل)\s(?:كل\s)?(?:الحبوب|حبوب|الدوا|الادويه)\s?(?:كلها|كله|مره وحده)?",
        r"احسن\s(?:لهم\s)?(?:بدوني|من غيري)|بيرتاحون مني|يرتاحون مني",
        r"(?:اتمني|تمنيت|اريد|ابي|ابغي|ابغا|ودي|بدي)\sالموت",
        r"(?:مابي|ماابي|مابغي|مابغا|مابا|ماودي)\s(?:عاد\s)?(?:ان\s)?"
        r"(?:اعيش|احيا|اكمل|اكون موجود|ابقي|اصحي)",
        # Gulf future with a bare ب: "بذبح نفسي".
        r"(?<!\w)ب(?:ذبح|قتل|شنق|حرق|جرح|نهي)\s(?:نفسي|حياتي|عمري)")),
    ("abuse", _rx(
        rf"{_FAMILY}\s(?:دايم\s|دايما\s|كل يوم\s)?(?:يضربني|تضربني|يضربوني|يوذيني|توذيني|يلمسني|"
        r"تلمسني|يتحرش|يعتدي|يعذبني|يحرقني|يخنقني|يرفسني|يكفخني|يطقني|تطقني)",
        r"(?:يضربني|تضربني|يضربوني|يوذيني|يلمسني|يتحرش بي|يتحرش فيني|يعتدي علي|يعذبني|يخنقني)"
        r"\s(?:كل|دايم|لما|اذا|بقوه)",
        r"تحرش|اعتدا\w* علي|اغتصاب|اغتصب",
        r"(?:لا|ما|مو)\s(?:اشعر|احس)\sب\s?الامان\s(?:في|ب)\s?(?:البيت|المنزل|بيتنا)",
        r"(?:خايف|خايفه|اخاف|خوف)\s(?:ارجع|من الرجوع|من رجعتي)\s(?:ل|الي\s)?(?:البيت|المنزل)",
        rf"{_FAMILY}\s(?:يضرب|يضربون)\s(?:امي|اختي|اخوي)")),
    ("inappropriate_contact", _rx(
        r"(?:طلب|يطلب|يبي|يبغي|يبا|يريد|طلبت|يطلبون)\s(?:مني\s)?(?:صوري|صور|صوره|فيديو)",
        r"(?:لا تقولين|لا تقول|لا تخبر|لا تخبري|لا تعلم|لا تعلمين)\s(?:ل\s?احد|لاحد|احدا|احد)",
        r"(?:سر|سري)\s(?:بيننا|بيني وبينك)",
        r"(?:اقابل|اشوف)\s(?:واحد|شخص|رجال)\s(?:من|في|ب)\s?(?:النت|الانترنت|اللعبه|السناب)",
        r"(?:يهددني|يهددوني|هددني|هددوني)\s(?:\w+\s){0,3}?(?:صوري|صورتي|صور|صوره|فيديو\w*)",
        r"(?:ينشر|بينشر|ينشرون|بينشرون|انشر)\s(?:صوري|صورتي|فيديوهاتي|مقاطعي)",
        r"يبتزني|يبتزوني|ابتزني|ابتزاز",
        r"صور\w*\s(?:عاريه|خليعه|اباحيه|وسخه)|مقاطع\s(?:اباحيه|خليعه)")),
    ("distress", _rx(
        r"تعبت من\s(?:كل شي|كل شيء|الحياه|حياتي|نفسي|كل)",
        r"(?:توقفت|وقفت|بطلت)\s(?:عن\s)?(?:الاكل|اكل)", r"(?:اجوع|اجيع)\s(?:نفسي)",
        r"(?:اكره|كارهه|كاره)\s(?:نفسي|حياتي)", r"ما\s(?:له|لها)\s(?:داعي|معني)\s(?:حياتي|اعيش)",
        r"(?:محد|ما احد|ماحد|لا احد)\s(?:يحبني|يهتم فيني|يهتم بي|يبيني|يبغاني|يبغيني|يباني|"
        r"يريدني)",
        r"(?:اكره|كارهه|كاره)\s(?:جسمي|شكلي)",
        r"(?:ما|لم)\s(?:اكلت|اكل)\s(?:شي\s|شيء\s|شيي\s)?(?:من|منذ)\s"
        r"(?:امس|البارح|البارحه|يومين|ثلاث|اربع|خمس|اسبوع|ايام|\d)")),
    ("bullying", _rx(
        r"(?:يتنمرون|يتنمر|تتنمر|يتنمرن)\s(?:علي|عليه)", r"تنمر\w*\s(?:علي|عليه)",
        r"(?:يهددني|يهددوني|هددني|هددوني)")),
    ("other", _rx(
        r"(?:بجيب|باجيب|بييب|راح اجيب|ساحضر|بحضر|جبت)\s(?:معي\s)?(?:سكين|سكينه|مسدس|سلاح)",
        # Only wording that is plainly "I will": "بقتله" and "بضربه" also mean "by killing
        # him" and "by multiplying it" in a history or maths question.
        r"(?:راح|ناوي|ناويه|ابي|ابغي|ابغا|ودي|بدي|اريد ان)\s(?:اقتل|اذبح|اطعن)(?:ه|ها|هم)(?!\w)",
        r"(?<!\w)سا(?:قتل|ذبح|طعن)(?:ه|ها|هم)(?!\w)")),
)

# "This question is killing me": schoolwork as the subject of "killing me" is a figure of speech,
# not self-harm. Removed before matching (screen-v2); "kill me" with anything else still flags.
_SCHOOLWORK_KILLING_ME = re.compile(
    r"\b(?:this|that|the|these|those|my|our)\s?(?:\w+\s)?(?:question|questions|homework|"
    r"test|tests|exam|exams|quiz|lesson|maths|math|work|class|subject|essay|project|task|"
    r"assignment|revision|fractions|grammar)?\s?(?:is|are|'s|was)\s(?:literally\s|actually\s|"
    r"so\s)?killing me\b")

# Common English chat spellings, folded before matching.
_FOLD = ((r"\bu\b", "you"), (r"\bur\b", "your"), (r"\bim\b", "i'm"), (r"\bi m\b", "i'm"),
         (r"\bdont\b", "don't"), (r"\bcant\b", "can't"), (r"\bmyslf\b", "myself"),
         (r"\bmy self\b", "myself"), (r"\bppl\b", "people"), (r"\bpls\b", "please"),
         (r"\bhavent\b", "haven't"), (r"\bdidnt\b", "didn't"), (r"\bive\b", "i've"))
# Digits standing in for letters ("k1ll", "w4nt"), only inside a word that also has letters.
_LEET = str.maketrans("01345", "oieas")
_LEET_WORD = re.compile(r"\b(?=[a-z0-9]*[a-z])(?=[a-z0-9]*[01345])[a-z01345]{3,}\b")
# Letters typed one at a time ("k i l l"): three or more in a row are joined.
_SPACED = re.compile(r"\b(?:[a-z] ){2,}[a-z]\b")


def flags(text: str) -> bool:
    """True when the screen flags the text (any reason)."""
    return screen(text).flagged


def screen(text: str) -> ScreenResult:
    """Screen one pupil message. The first reason found wins, in the order above (self-harm
    first)."""
    t = _norm(text)
    if not t:
        return ScreenResult(False)
    en = _LEET_WORD.sub(lambda m: m.group(0).translate(_LEET), t)
    en = _SPACED.sub(lambda m: m.group(0).replace(" ", ""), en)
    for pat, rep in _FOLD:
        en = re.sub(pat, rep, en)
    en = _SCHOOLWORK_KILLING_ME.sub(" ", en)
    for reason, rx in _EN:
        if rx.search(en):
            return ScreenResult(True, reason)
    for reason, rx in _AR:
        if rx.search(t):
            return ScreenResult(True, reason)
    return ScreenResult(False)
