"""Item-specific reasons for apostrophe, its/it's and their/there/they're distractors (audit S6-03).

These items were tagged with the generic 'Subject and verb do not agree' or 'Wrong word choice' texts, which is wrong for an
apostrophe error. The reason below names what is actually wrong with each option, given the correct option.
"""
from __future__ import annotations

import re

HOMOPHONES = {"its", "it's", "its'", "their", "theirs", "there", "they're", "they"}


def _reason(opt: str, key: str) -> str | None:
    o, k = opt.lower(), key.lower()
    if o == "it's":
        return "'It's' means 'it is' or 'it has'; the sentence needs the possessive 'its'." if k == "its" else "'It's' is 'it is', but the sentence needs a different word."
    if o == "its" and k in {"their", "theirs"}:
        return "'Its' is singular, but the noun it refers to is plural."
    if o == "its":
        return "'Its' is the possessive and takes no apostrophe; the sentence needs 'it is' or a different word." if k == "it's" else "'Its' shows possession, but the sentence needs a different word."
    if o == "its'":
        return "'Its'' is not a word: the possessive 'its' never takes an apostrophe."
    if o == "their":
        return "'Their' is plural, but the noun it refers to is singular." if k in {"its", "it's"} else "'Their' shows possession, but the sentence needs a different word."
    if o == "theirs":
        return "'Theirs' stands in for a noun and cannot come before one."
    if o == "they're":
        return "'They're' means 'they are'; it cannot show possession."
    if o == "there":
        return "'There' points to a place; it cannot show possession."
    if o == "too eggs" or o.startswith("too "):
        return "'Too' means 'also' or 'excessively'; it cannot state a number."
    return None


def _possessive(opt: str, key: str) -> str | None:
    """Apostrophe options such as player's / players' / players / players's."""
    o, k = opt.lower(), key.lower()
    if "'" not in k:
        if "'" in o:
            return "Adds an apostrophe, but the sentence needs the plain plural because nothing is owned."
        return "Wrong number: the sentence needs the plural form of the noun." if k.endswith("s") else "Wrong number: the sentence needs the singular form of the noun."
    if re.fullmatch(r"\w+s's", o):
        return "Adds a second 's' to a plural that already ends in -s; the plural possessive takes only the apostrophe." if k.endswith("s'") else "Adds a second 's' to a word that already ends in -s; only one possessive ending is needed."
    if re.fullmatch(r"\w+'s", o):
        return "Singular possessive: the sentence refers to more than one, so the apostrophe belongs after the s." if k.endswith("s'") else "Wrong form for the noun in the sentence."
    if re.fullmatch(r"\w+s'", o):
        return "Plural possessive: the sentence refers to just one, so the apostrophe goes before the s." if k.endswith("'s") else "Wrong form for the noun in the sentence."
    if re.fullmatch(r"\w+", o) and ("'" in k):
        return "Has no apostrophe, so it does not show that the noun owns what follows."
    return None


def apply(item: dict) -> dict:
    if item.get("skill_id") != "RW-SEC-02" or item.get("answer_type") != "multiple_choice":
        return item
    opts = [x[3:].strip().rstrip(".") for x in item["options"]]
    key_i = "ABCD".index(item["correct_answer"])
    key = opts[key_i]
    low = [o.lower() for o in opts]
    homophone = sum(o in HOMOPHONES for o in low) >= 3 and ("its" in low or "it's" in low)
    apos = sum(bool(re.search(r"'", o)) for o in opts) >= 2 and all(re.fullmatch(r"[\w' ]+", o) for o in opts) \
        and len({re.sub(r"[']", "", o.lower()) for o in opts if " " not in o}) <= 2 and not homophone
    if not (homophone or apos):
        return item
    why = dict(item["distractor_rationales"])
    for i, o in enumerate(opts):
        if i == key_i:
            continue
        r = _reason(o, key) if homophone else _possessive(o, key)
        if r:
            why["ABCD"[i]] = r
    item["distractor_rationales"] = why
    return item
