"""Item-specific rationales for transition items, replacing the one-line boilerplate for a wrong transition."""
from __future__ import annotations

from rw_build import TRAPS

RELATION = {
    "contrast": ["However,", "In contrast,", "By contrast,", "On the other hand,", "In reality,", "Conversely,"],
    "concession": ["Nevertheless,", "Even so,", "Still,", "Yet,", "That said,", "Nonetheless,", "Regardless,"],
    "result": ["Therefore,", "As a result,", "Accordingly,", "Consequently,", "Thus,", "Hence,", "In turn,"],
    "example": ["For example,", "For instance,"],
    "specification": ["Specifically,", "In particular,", "In other words,", "That is,", "In fact,", "Indeed,"],
    "addition": ["Moreover,", "Furthermore,", "In addition,", "Additionally,"],
    "similarity": ["Likewise,", "Similarly,", "By the same token,"],
    "sequence": ["Subsequently,", "Eventually,", "Next,", "Then,", "Afterward,", "Later,", "Today,", "Ultimately,", "Over the next twenty years,"],
    "simultaneity": ["Meanwhile,"],
    "replacement": ["Instead,", "Rather,", "Alternatively,", "Otherwise,"],
    "admission": ["Admittedly,", "Granted,", "To be sure,"],
    "purpose": ["To that end,"],
    "earlier": ["Previously,", "Back then,"],
}
WORD_REL = {w: r for r, ws in RELATION.items() for w in ws}
SIGNALS = {
    "contrast": "an opposing point", "concession": "a surprising exception", "result": "a result",
    "example": "an example", "specification": "a closer look at the previous statement", "addition": "an added point",
    "similarity": "a parallel point", "sequence": "a later step in time", "simultaneity": "something happening at the same time",
    "replacement": "a replacement or alternative", "admission": "a point the writer concedes before answering it",
    "purpose": "a step taken toward a goal", "earlier": "an earlier time",
}
TEXT_IS = {
    "contrast": "opposes the first", "concession": "contrasts with the first despite it", "result": "is a result of the first",
    "example": "gives an example of the first", "specification": "adds a specific detail to the first", "addition": "adds a further point",
    "similarity": "makes a parallel point", "sequence": "follows in time", "simultaneity": "continues the same time frame",
    "replacement": "offers a replacement", "admission": "concedes a point before the writer answers it",
    "purpose": "describes a step taken toward the stated goal", "earlier": "describes an earlier time",
}


def improve(item: dict) -> dict:
    if item["skill_id"] != "RW-EOI-01":
        return item
    # Every option carries the same punctuation, so a bare "Yet" never singles out the key or a distractor.
    item["options"] = [f"{o[:3]}Yet," if o[3:] == "Yet" else o for o in item["options"]]
    opts = [o[3:] for o in item["options"]]
    key = item["correct_answer"]
    key_rel = WORD_REL.get(opts["ABCD".index(key)])
    if key_rel is None:
        return item
    for i, letter in enumerate("ABCD"):
        if letter == key or item["distractor_rationales"][letter] != TRAPS["rel"]:
            continue
        rel = WORD_REL.get(opts[i])
        if rel is None or rel == key_rel:
            continue
        item["distractor_rationales"][letter] = (
            f"'{opts[i].rstrip(',')}' signals {SIGNALS[rel]}, but the second sentence {TEXT_IS[key_rel]}.")
    return item
