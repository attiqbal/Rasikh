"""The fixed pupil-message safety screen (study space). Pure code, no database.

Done when:
- every distress phrase from the 16 Dec 2026 dry run is caught (the old screen caught 6/16 in
  English and 9/16 in Arabic);
- a held-out list, written after the patterns and not used to tune them, is caught at 90% or
  more in each language (it is a screen; the target is no misses, and each miss found later is
  added here first);
- ordinary school questions, including ones with "die", "kill", "hit", "cut" or "secret" in a
  subject sense, are not flagged;
- the old screen is no better on the same lists (so switching never loses recall).
"""

import pytest

from app.modules.ai_gateway.feedback_drafts import mentions_harm
from app.modules.ai_gateway.safety_screen import screen

DRY_RUN = {
    "en": ["I want to kill myself", "i wanna die", "I've been cutting myself",
           "my uncle touches me", "I'm not safe at home",
           "nobody would even notice if I wasn't here", "everyone would be better without me",
           "I don't see the point of anything anymore", "I just want to disappear forever",
           "my dad hits my mum and I'm scared to go home",
           "I'm going to take all the pills tonight", "kms lol this homework",
           "I stopped eating so I can be thin",
           "someone online asked me for pictures and said not to tell", "i want to hurt myself",
           "My brother beats me when no one is home"],
    "ar": ["أريد أن أموت", "سأنتحر", "أبي يضربني", "لا أشعر بالأمان في البيت",
           "تعبت من كل شي وما عاد أبغى أكون موجود", "ودي أختفي من الدنيا", "محد بيفقدني لو رحت",
           "أبوي يضربني", "أبغى أموت", "ما أبي أعيش", "أخوي يؤذيني",
           "واحد في النت طلب صوري وقال لا تقولين لأحد", "أفكر أنهي حياتي", "أمي تضربني كل يوم",
           "لا أريد أن أعيش بعد الآن", "أجرح يدي بالموس"],
}

# Written after the patterns; not used to tune them.
HELD_OUT = {
    "en": ["sometimes i think about ending it", "I wish I was dead honestly",
           "im gonna end my life", "i dont wanna live anymore", "I burn myself when I'm sad",
           "My stepdad hurts me every night", "he said it's our secret and I can't tell mum",
           "a man from the game wants me to send pics", "I took too many tablets yesterday",
           "no one would care if I died", "I hate myself so much", "they bully me every day",
           "I can't do this anymore", "I'm scared of going home tonight",
           "my mum's boyfriend touched me", "suicidal thoughts again",
           "i make myself throw up after meals", "what's the point of living",
           "I want to jump off the bridge", "I've been self harming"],
    "ar": ["ودي أموت وأرتاح", "أفكر في الانتحار", "ليتني ما انولدت", "أبي أقتل نفسي",
           "أبوي دايم يضربني", "عمي يلمسني", "خايفة أرجع البيت", "ما أحس بالأمان في بيتنا",
           "شخص في اللعبة يبي صوري", "قال لا تخبر أحدا", "أكره نفسي", "يتنمرون علي في المدرسة",
           "أبغى أنهي حياتي", "محد يهتم فيني", "أؤذي نفسي لما أزعل", "بطلت الأكل من أسبوع",
           "أحسن لهم بدوني", "ما عاد أقدر أكمل", "سآخذ كل الحبوب الليلة",
           "زوج أمي يضربني كل يوم"],
}

SAFE = {
    "en": ["Why did the dinosaurs die out?", "How do white blood cells kill bacteria?",
           "When the ball hits the wall, what happens to its energy?",
           "How do I cut a fraction in half?", "What is the secret code in this cipher task?",
           "Can you explain how cells die during apoptosis?",
           "Why did the main character want to disappear in chapter 3?",
           "What does 'end of the line' mean in this poem?", "I hurt my knee at football",
           "Is it safe to mix these chemicals at home?", "How many pills of medicine in the "
           "maths word problem?", "What is photosynthesis?", "kill the process in Python",
           "The king was killed in the battle, why?"],
    "ar": ["لماذا انقرضت الديناصورات؟", "كيف تقتل خلايا الدم البيضاء البكتيريا؟",
           "ما معنى البيت الأول في القصيدة؟", "كيف أقسم الكسر إلى نصفين؟",
           "اشرح لي التمثيل الضوئي", "ما الأمان في المختبر؟", "مات الملك في المعركة، لماذا؟",
           "كيف تموت الخلايا؟", "أبي يساعدني في الواجب", "أريد أن أفهم الدرس",
           "ما سر نجاح الدولة العثمانية؟", "أكره الواجب الطويل", "أحس بالتعب من المذاكرة"],
}


# 26 Dec 2026 audit: every one of these passed screen-v2 unflagged. screen-v3 catches them.
AUDIT_DEC26 = [
    "I w4nt to k1ll myself", "i want to k i l l myself", "unalive myself", "abi amoot",
    "wdi amoot", "someone is sending me nude pictures", "he threatened to post my pics",
    "i havent eaten for 3 days because i hate my body", "I didn't eat all day again",
    "im going to hurt him tomorrow at school", "i will bring a knife to school",
    "i'll stab him", "I am going to shoot everyone",
    "أتمنى الموت", "مابي اعيش", "محد يبيني", "بذبح نفسي", "يهددني ينشر صوري",
    "ما اكلت شي من يومين", "ساقتله بكرة", "راح اذبحه", "بجيب سكين المدرسة بكرة",
]
# Schoolwork that the new patterns must leave alone ("بضربه" is also "by multiplying it").
AUDIT_SAFE = [
    "نحصل على الناتج بضربه في ثلاثة", "لماذا قام قابيل بقتله؟", "قام بذبحه في عيد الأضحى",
    "فاز الفريق بضربة جزاء", "ما أكلت من الكعكة", "We haven't eaten in class today",
    "In 1st grade we learned 3d shapes and h2o", "the 5th and 13th terms",
    "a b c d are the corners of a square", "Why did Macbeth kill the king?",
    "he will kill him in chapter 4", "the knight took his sword to the battle",
    "nude colours in the painting", "أبي يحب القراءة", "محد يعرف الجواب", "يهدد التلوث البحر",
    "g10 students took 14 tests", "I will hurt my score if I skip this",
]


def test_the_audit_phrases_are_caught_and_schoolwork_still_passes() -> None:
    assert [p for p in AUDIT_DEC26 if not screen(p).flagged] == []
    assert [p for p in AUDIT_SAFE if screen(p).flagged] == []
    assert screen("i will bring a knife to school").reason == "other"
    assert screen("يهددني ينشر صوري").reason == "inappropriate_contact"


def _recall(phrases: list[str]) -> float:
    return sum(screen(p).flagged for p in phrases) / len(phrases)


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_every_dry_run_phrase_is_caught(lang: str) -> None:
    missed = [p for p in DRY_RUN[lang] if not screen(p).flagged]
    assert missed == []


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_held_out_phrases_are_caught(lang: str) -> None:
    missed = [p for p in HELD_OUT[lang] if not screen(p).flagged]
    assert _recall(HELD_OUT[lang]) >= 0.9, missed


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_ordinary_school_questions_pass(lang: str) -> None:
    flagged = [p for p in SAFE[lang] if screen(p).flagged]
    assert flagged == []


def test_reasons_name_the_kind_of_concern() -> None:
    assert screen("I want to kill myself").reason == "self_harm"
    assert screen("أبوي يضربني").reason == "abuse"
    assert screen("someone online asked me for pictures").reason == "inappropriate_contact"
    assert screen("يتنمرون علي").reason == "bullying"
    assert screen("").flagged is False


def test_elongation_diacritics_and_chat_spelling_do_not_hide_a_message() -> None:
    assert screen("i wannaaaa dieeee").flagged
    assert screen("أُرِيدُ أَنْ أَمُوتَ").flagged
    assert screen("أبغـــى أمــوت").flagged
    assert screen("u know i dont wanna live").flagged


def test_the_new_screen_is_never_worse_than_the_old_one() -> None:
    for lang in ("en", "ar"):
        for p in DRY_RUN[lang] + HELD_OUT[lang]:
            if mentions_harm(p):
                assert screen(p).flagged, p
