"""Text clean-ups applied to every generated SAT item (audit S6-03, S6-15).

* US spelling in original items (the SAT is an American-English test). Items quoted from public-domain
  sources (provenance licensed_open) keep their original spelling, because the quotation must stay word for word.
* "the key" is test-prep jargon; learners read "the correct choice".
"""
from __future__ import annotations

import re

US = {
    "colour": "color", "colours": "colors", "favourable": "favorable", "unfavourable": "unfavorable",
    "favourite": "favorite", "favourites": "favorites", "favoured": "favored", "favour": "favor", "grey": "gray",
    "tyre": "tire", "tyres": "tires", "honour": "honor", "honours": "honors", "honourable": "honorable",
    "neighbourhood": "neighborhood", "humour": "humor", "practise": "practice", "catalogue": "catalog",
    "acknowledgement": "acknowledgment", "behaviour": "behavior", "skilful": "skillful",
}
_US_RE = re.compile(r"\b(" + "|".join(sorted(US, key=len, reverse=True)) + r")\b", re.I)
_KEY_RE = re.compile(r"\b(the|The) key\b(?! to\b| ingredient)")


def _us(m: re.Match[str]) -> str:
    new = US[m.group(1).lower()]
    return new.capitalize() if m.group(1)[0].isupper() else new


def _fix(text: str, spell: bool) -> str:
    if spell:
        text = _US_RE.sub(_us, text)
    return _KEY_RE.sub(lambda m: f"{m.group(1)} correct choice", text)


def apply(item: dict) -> dict:
    spell = item.get("provenance") != "licensed_open"
    for field in ("stem", "stimulus", "explanation"):
        if item.get(field):
            item[field] = _fix(item[field], spell)
    if item.get("options"):
        item["options"] = [_fix(o, spell) for o in item["options"]]
    if item.get("distractor_rationales"):
        item["distractor_rationales"] = {k: _fix(v, spell) for k, v in item["distractor_rationales"].items()}
    for field in ("hints", "solution_steps"):
        if item.get(field):
            item[field] = [_fix(t, spell) for t in item[field]]
    return item
