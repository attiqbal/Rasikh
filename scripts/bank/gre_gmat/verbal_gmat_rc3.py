"""Third batch of hand-written GMAT Focus Reading Comprehension drafts (passages GM-P40 to GM-P63).
Original Examutor writing about invented places, firms, studies and scholars. Author keys: each
item needs an independent blind solve before approval. Everything here is a draft.
"""
from __future__ import annotations

from typing import Any

from common import LETTERS, Bank, lettered

# (passage_id, passage, [(skill, difficulty, stem, key, four wrong options, explanation), ...])
GM_RC3: list[tuple[str, str, list[tuple[str, int, str, str, list[str], str]]]] = []


def build() -> Bank:
    bank = Bank("gmat", seed=2026_11_22, written_tag="R")
    rng = bank.rng
    for pid, passage, questions in GM_RC3:
        for skill, diff, stem, key, wrong, expl in questions:
            assert len(wrong) == 4 and key not in wrong, (pid, stem)
            opts: list[Any] = [key, *wrong]
            rng.shuffle(opts)
            bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                         options=lettered(opts), stimulus=passage, passage_id=pid)
    return bank


