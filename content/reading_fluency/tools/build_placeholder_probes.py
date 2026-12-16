"""Builds content/reading_fluency/probes-placeholder-v1.json, Rasikh's placeholder probe bank.

Everything here is written by Rasikh for practice and demos: no partner or test-publisher
content is copied. Arabic wording needs review by an Arabic early-reading specialist before
any classroom use (`needs_review`). Forms A and B are built with fixed seeds, so the file is
reproducible: run `python content/reading_fluency/tools/build_placeholder_probes.py`.
"""

import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "probes-placeholder-v1.json"
FATHA, DAMMA, KASRA, SUKUN = "َ", "ُ", "ِ", "ْ"
LETTERS = list("أبتثجحخدذرزسشصضطظعغفقكلمنهوي")  # hamza seat: a bare alif takes no vowel
CONSONANTS = list("بتثجحخدذرزسشصضطظعغفقكلمن")  # no long-vowel letters
WORDS = """بَابٌ قَلَمٌ بَيْتٌ شَمْسٌ قَمَرٌ وَلَدٌ بِنْتٌ كِتَابٌ مَاءٌ سَمَكٌ جَمَلٌ بَحْرٌ أُمٌّ أَبٌ
يَدٌ رَأْسٌ عَيْنٌ نَارٌ وَرْدٌ خُبْزٌ تَمْرٌ حَلِيبٌ مَدْرَسَةٌ شَجَرَةٌ سَيَّارَةٌ كُرَةٌ قِطٌّ أَسَدٌ
فِيلٌ طَائِرٌ نَجْمٌ سَمَاءٌ أَرْضٌ زَهْرَةٌ لَبَنٌ عَسَلٌ مِفْتَاحٌ دَفْتَرٌ صَفٌّ مُعَلِّمٌ صَدِيقٌ
حَدِيقَةٌ مَسْجِدٌ سُوقٌ طَرِيقٌ بَطَّةٌ دِيكٌ حِصَانٌ غَيْمَةٌ مَطَرٌ""".split()

PASSAGES = {
    "A": {
        "sentences": [
            "ذَهَبَ سَالِمٌ إِلَى الْحَدِيقَةِ مَعَ أُخْتِهِ مَرْيَمَ.",
            "رَأَى سَالِمٌ شَجَرَةً كَبِيرَةً، وَتَحْتَهَا قِطٌّ صَغِيرٌ.",
            "كَانَ الْقِطُّ جَائِعًا.",
            "أَخْرَجَتْ مَرْيَمُ قِطْعَةَ خُبْزٍ مِنْ حَقِيبَتِهَا، وَأَعْطَتْهَا لِلْقِطِّ.",
            "أَكَلَ الْقِطُّ الْخُبْزَ وَمَشَى خَلْفَهُمَا.",
            "قَالَ سَالِمٌ: نُسَمِّيهِ نَجْمًا.",
            "ضَحِكَتْ مَرْيَمُ وَقَالَتْ: اسْمٌ جَمِيلٌ.",
            "عَادَ الثَّلَاثَةُ إِلَى الْبَيْتِ قَبْلَ الْمَغْرِبِ.",
        ],
        # (answerable after sentence n, counted from 1; Arabic; English for the teacher)
        "questions": [
            (1, "إِلَى أَيْنَ ذَهَبَ سَالِمٌ؟", "Where did Salim go?"),
            (2, "مَاذَا رَأَى سَالِمٌ تَحْتَ الشَّجَرَةِ؟", "What did Salim see under the tree?"),
            (4, "مَاذَا أَعْطَتْ مَرْيَمُ الْقِطَّ؟", "What did Maryam give the cat?"),
            (6, "مَا الِاسْمُ الَّذِي اخْتَارَهُ سَالِمٌ؟", "What name did Salim choose?"),
            (5, "لِمَاذَا مَشَى الْقِطُّ خَلْفَهُمَا فِي رَأْيِكَ؟",
             "Why do you think the cat followed them?"),
        ],
    },
    "B": {
        "sentences": [
            "خَرَجَتْ فَاطِمَةُ مَعَ جَدِّهَا إِلَى الْبَحْرِ.",
            "كَانَ الْجَوُّ حَارًّا، وَالْمَاءُ أَزْرَقَ صَافِيًا.",
            "جَلَسَ الْجَدُّ تَحْتَ مِظَلَّةٍ، وَبَنَتْ فَاطِمَةُ بَيْتًا مِنَ الرَّمْلِ.",
            "جَاءَتْ مَوْجَةٌ كَبِيرَةٌ فَهَدَمَتِ الْبَيْتَ.",
            "حَزِنَتْ فَاطِمَةُ قَلِيلًا، ثُمَّ قَالَ جَدُّهَا: نَبْنِيهِ مَعًا بَعِيدًا عَنِ الْمَاءِ.",
            "بَنَيَا بَيْتًا أَكْبَرَ، وَزَيَّنَتْهُ فَاطِمَةُ بِالصَّدَفِ.",
            "فِي الْمَسَاءِ رَجَعَا إِلَى الْبَيْتِ سَعِيدَيْنِ.",
        ],
        "questions": [
            (1, "مَعَ مَنْ خَرَجَتْ فَاطِمَةُ؟", "Who did Fatima go out with?"),
            (3, "مَاذَا بَنَتْ فَاطِمَةُ؟", "What did Fatima build?"),
            (4, "مَاذَا هَدَمَ الْبَيْتَ؟", "What knocked the house down?"),
            (6, "بِمَاذَا زَيَّنَتْ فَاطِمَةُ الْبَيْتَ؟", "What did Fatima decorate it with?"),
            (5, "لِمَاذَا بَنَيَاهُ بَعِيدًا عَنِ الْمَاءِ؟",
             "Why did they build it far from the water?"),
        ],
    },
}


def letter_items(seed: int) -> list[str]:
    rng = random.Random(seed)
    pool = [l + v for l in LETTERS for v in (FATHA, DAMMA, KASRA)]
    rng.shuffle(pool)
    return pool[:50]


def nonword_items(seed: int) -> list[str]:
    rng = random.Random(seed)
    real = {w.rstrip("ًٌٍ") for w in WORDS}
    out: list[str] = []
    while len(out) < 50:
        a, b, c = rng.sample(CONSONANTS, 3)
        w = a + rng.choice((FATHA, DAMMA, KASRA)) + b + rng.choice((FATHA, KASRA)) + c + SUKUN
        if w not in real and w not in out:
            out.append(w)
    return out


def word_items(seed: int) -> list[str]:
    rng = random.Random(seed)
    pool = list(WORDS)
    rng.shuffle(pool)
    return pool[:50]


def passage(form: str) -> dict:
    p = PASSAGES[form]
    tokens: list[str] = []
    ends: list[int] = []
    for s in p["sentences"]:
        tokens += s.split()
        ends.append(len(tokens))
    return {"items": tokens, "questions": [
        {"after_item": ends[n - 1], "text_ar": ar, "text_en": en} for n, ar, en in p["questions"]]}


def probe(key: str, kind: str, grades: list[int], form: str, items: list[str],
          codes: list[str], **extra: object) -> dict:
    return {"key": key, "kind": kind, "grades": grades, "form": form, "time_limit_s": 60,
            "items": items, "standard_codes": codes, "external_level": None,
            "questions": [], **extra}


def build() -> dict:
    probes = []
    for i, form in enumerate("AB"):
        probes.append(probe(f"ls-{form.lower()}", "letter_sounds", [0, 1, 2, 3], form,
                            letter_items(101 + i), []))
        probes.append(probe(f"wd-{form.lower()}", "words", [1, 2, 3], form,
                            word_items(201 + i), []))
        probes.append(probe(f"nw-{form.lower()}", "nonwords", [1, 2, 3], form,
                            nonword_items(301 + i), []))
        probes.append(probe(f"ps-{form.lower()}", "passage", [1, 2, 3], form, **passage(form),
                            codes=[]))
    return {
        "set_name": "placeholder-v1",
        "provenance": "placeholder",
        "text_status": "needs_review",
        "note": "Drafted by Rasikh for practice and demos. Not official; Arabic needs review "
                "by an early-reading specialist; one passage pair serves grades 1-3.",
        "probes": probes,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
