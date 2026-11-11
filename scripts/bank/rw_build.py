"""Builder for hand-written Reading and Writing items.

Data modules call `Entries(skill_id, tag)` and add items with the helpers below. Each wrong option
carries a short trap code that expands to a distractor rationale.
"""
from __future__ import annotations

import random

from common import DECL, LETTERS, NOW, SKILLS

TRAPS = {
    "opp": "Means the opposite of what the context requires.",
    "tone": "Wrong tone or degree for the context.",
    "ovr": "Overstates what the text supports.",
    "und": "Understates or hedges more than the text does.",
    "irr": "Not connected to the text or the question.",
    "det": "A true detail from the text, but not what the question asks for.",
    "scope": "Too broad or too narrow for the text.",
    "rev": "Reverses a relationship stated in the text.",
    "unsup": "Not supported by anything stated in the text.",
    "rel": "Signals a different logical relationship than the one in the text.",
    "agr": "Subject and verb (or pronoun and antecedent) do not agree.",
    "tense": "Inconsistent or incorrect verb tense or form.",
    "punct": "Incorrect punctuation for the boundary between these parts.",
    "par": "Breaks parallel structure.",
    "mod": "The modifier does not logically attach to the right noun.",
    "word": "Wrong word choice for the meaning needed.",
    "goal": "Accurate but does not accomplish the stated goal.",
    "data": "True according to the data, but does not address the claim.",
    "misread": "Misreads the table: the figures do not support this statement.",
    "part": "Describes only part of the text.",
    "fig": "Takes a figurative expression literally or vice versa.",
}


class Entries:
    def __init__(self, skill_id: str, tag: str, seed: int, start: int = 0):
        self.skill_id, self.tag, self.start = skill_id, tag, start
        self.skill = SKILLS[skill_id]
        self.rng = random.Random(seed)
        self.items: list[dict] = []

    def add(self, diff: int, stem: str, correct: str, wrongs: list[tuple[str, str]], expl: str,
            stimulus: str | None = None) -> None:
        assert len(wrongs) == 3, (self.tag, stem[:40], wrongs)
        texts = [correct] + [w[0] for w in wrongs]
        assert len(set(texts)) == 4, f"duplicate options in {self.tag}: {texts}"
        for _, code in wrongs:
            assert code in TRAPS, code
        pos = self.rng.randrange(4)
        opts = [w[0] for w in wrongs]
        opts.insert(pos, correct)
        rats, wi = {}, 0
        for i in range(4):
            if i != pos:
                rats[LETTERS[i]] = TRAPS[wrongs[wi][1]]
                wi += 1
        d = dict(
            question_id=f"EX-{self.tag}-{self.start + len(self.items) + 1:04d}", version=1, status="draft", tier="exam_grade_candidate",
            section=self.skill["section"], domain=self.skill["domain"], skill_id=self.skill_id, difficulty_initial=diff,
            answer_type="multiple_choice", stem=stem, correct_answer=LETTERS[pos], explanation=expl,
            options=[f"{LETTERS[i]}) {o}" for i, o in enumerate(opts)], distractor_rationales=rats,
            provenance="original_ai_assisted", copyright_declaration=DECL.replace("generated from a parametric template", "written for Examutor"),
            author="Claude (AI-assisted)", estimated_time_seconds=45 + 15 * (diff // 2), created_at=NOW, updated_at=NOW,
            validation_results={"key_verified_by": "author-check; needs independent blind solve"},
        )
        if stimulus:
            d["stimulus"] = stimulus
        self.items.append(d)


WIC = "Which choice completes the text with the most logical and precise word or phrase?"
TRN = "Which choice completes the text with the most logical transition?"
CONV = "Which choice completes the text so that it conforms to the conventions of Standard English?"


# ---- transition rationales that name the relationship (instead of the generic "rel") ----------
_CATS = {
    "contrast": ("however", "nevertheless", "nonetheless", "by contrast", "in contrast", "on the other hand", "instead", "still",
                 "even so", "in reality", "in practice", "conversely", "yet", "rather"),
    "result": ("therefore", "thus", "consequently", "unsurprisingly", "as a result", "for this reason", "hence", "accordingly"),
    "example": ("for example", "for instance", "in particular", "specifically"),
    "addition": ("in addition", "additionally", "moreover", "furthermore", "also", "besides"),
    "similarity": ("similarly", "likewise", "in comparison", "equally"),
    "sequence": ("then", "next", "finally", "afterward", "afterwards", "later", "first", "previously", "subsequently", "in the end", "ultimately"),
    "simultaneity": ("meanwhile", "at the same time", "simultaneously"),
    "restatement": ("in other words", "that is", "put differently", "in short", "in fact", "indeed"),
}
_NAME = {"contrast": "a contrast", "result": "a result or consequence", "example": "an example", "addition": "an added point",
         "similarity": "a similarity", "sequence": "a sequence in time or steps", "restatement": "a restatement", "simultaneity": "something happening at the same time"}


def _cat(word: str) -> str | None:
    w = word.strip().rstrip(",").lower()
    return next((c for c, ws in _CATS.items() if w in ws), None)


def trn_trap(wrong: str, correct: str) -> str:
    """A trap code whose rationale says which relationship the wrong connector signals and which one
    the text needs. Falls back to the generic "rel" when a connector is not in the table."""
    a, b = _cat(wrong), _cat(correct)
    if not a or not b or a == b:
        return "rel"
    code = f"rel:{a}>{b}"
    TRAPS[code] = (f"'{wrong.strip().rstrip(',').capitalize()}' signals {_NAME[a]}, but the second part of the text "
                   f"relates to the first as {_NAME[b]}.")
    return code
