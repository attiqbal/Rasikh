"""Study decks: original flashcards per exam, read from `content/<exam>/flashcards/*.json`.

Each deck has a kind (vocab, formula, rule, trap, strategy), a status and a version. Every card
has a stable id and its own version `v`: a reviewed card is never changed in place, an edit bumps
`v` (invariant 4). Drafts are only served when `show_draft_decks` is on (a private review), and
are always labelled as drafts. Quizzes are built here by deterministic code from the deck itself:
the right option is the card's own answer, the others are answers of nearby cards, so every
option can be explained ("that is the meaning of ...").
"""

import json
import random
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.modules.curriculum import exams

KINDS = ("vocab", "formula", "rule", "trap", "strategy")
KIND_LABELS = {"vocab": "Words", "formula": "Formulas and facts", "rule": "Rules",
               "trap": "Traps", "strategy": "Strategy"}
LEVELS = ("easy", "medium", "hard")
STATUSES = ("draft", "approved")
QUIZ_VERSION = "deck-quiz-v1"
OPTION_LETTERS = "ABCD"


class DeckError(ValueError):
    """A deck file breaks the format."""


@dataclass(frozen=True)
class DeckCard:
    id: str
    v: int
    level: str
    skill: str
    front: str
    back: str
    example: str | None = None

    def view(self) -> dict[str, Any]:
        out: dict[str, Any] = {"id": self.id, "v": self.v, "level": self.level,
                               "skill": self.skill, "front": self.front, "back": self.back}
        if self.example:
            out["example"] = self.example
        return out


@dataclass(frozen=True)
class Deck:
    id: str
    exam: str
    kind: str
    title: str
    blurb: str
    skills: tuple[str, ...]
    version: int
    status: str
    cards: tuple[DeckCard, ...] = field(default_factory=tuple)

    def card(self, card_id: str) -> DeckCard | None:
        return next((c for c in self.cards if c.id == card_id), None)

    def summary(self) -> dict[str, Any]:
        return {"id": self.id, "exam": self.exam, "kind": self.kind,
                "kind_label": KIND_LABELS[self.kind], "title": self.title, "blurb": self.blurb,
                "skills": list(self.skills), "version": self.version,
                "draft": self.status != "approved", "count": len(self.cards)}


def _skill_ids(exam: str) -> set[str]:
    path = exams.content_dir(exam) / "blueprint" / "skills.json"
    if not path.exists():
        return set()
    return {s.get("id") or s["skill_id"]
            for s in json.loads(path.read_text(encoding="utf-8"))["skills"]}


def parse(raw: dict[str, Any], exam: str, skills: set[str]) -> Deck:
    """Check one deck file and turn it into a Deck. Raises DeckError naming the problem."""
    did = raw.get("id", "?")
    if raw.get("exam") != exam:
        raise DeckError(f"{did}: exam must be {exam!r}")
    if raw.get("kind") not in KINDS:
        raise DeckError(f"{did}: unknown kind {raw.get('kind')!r}")
    if raw.get("status") not in STATUSES:
        raise DeckError(f"{did}: unknown status {raw.get('status')!r}")
    if raw.get("source") != "original":
        raise DeckError(f"{did}: decks must be original writing (source: original)")
    if raw["status"] == "approved" and not (raw.get("review") or {}).get("reviewed_by"):
        raise DeckError(f"{did}: an approved deck needs review.reviewed_by")
    cards = []
    seen: set[str] = set()
    for c in raw.get("cards", []):
        cid = c.get("id", "?")
        if cid in seen:
            raise DeckError(f"{did}: duplicate card id {cid}")
        seen.add(cid)
        if c.get("level") not in LEVELS:
            raise DeckError(f"{cid}: level must be one of {LEVELS}")
        if skills and c.get("skill") not in skills:
            raise DeckError(f"{cid}: unknown skill {c.get('skill')!r}")
        if not str(c.get("front", "")).strip() or not str(c.get("back", "")).strip():
            raise DeckError(f"{cid}: front and back are required")
        if not isinstance(c.get("v"), int) or c["v"] < 1:
            raise DeckError(f"{cid}: v must be a whole number from 1")
        cards.append(DeckCard(cid, c["v"], c["level"], c["skill"], c["front"].strip(),
                              c["back"].strip(), (c.get("example") or "").strip() or None))
    if len(cards) < len(OPTION_LETTERS):
        raise DeckError(f"{did}: a deck needs at least {len(OPTION_LETTERS)} cards for quizzes")
    if len({c.back for c in cards}) != len(cards):
        raise DeckError(f"{did}: two cards share the same answer, so a quiz cannot tell them apart")
    return Deck(did, exam, raw["kind"], raw["title"], raw["blurb"], tuple(raw.get("skills", [])),
                int(raw["version"]), raw["status"], tuple(cards))


def load_dir(folder: Path, exam: str) -> tuple[Deck, ...]:
    if not folder.is_dir():
        return ()
    skills = _skill_ids(exam)
    decks = tuple(parse(json.loads(p.read_text(encoding="utf-8")), exam, skills)
                  for p in sorted(folder.glob("*.json")))
    ids = [c.id for d in decks for c in d.cards]
    if len(ids) != len(set(ids)):
        raise DeckError(f"{exam}: a card id is used in two decks")
    return decks


@lru_cache(maxsize=16)
def all_decks(exam: str) -> tuple[Deck, ...]:
    """Every deck of an exam, approved or draft. An exam without decks has none."""
    try:
        folder = exams.content_dir(exam) / "flashcards"
    except exams.UnknownExam:
        return ()
    return load_dir(folder, exam)


def visible(exam: str, show_drafts: bool) -> tuple[Deck, ...]:
    return tuple(d for d in all_decks(exam) if show_drafts or d.status == "approved")


def find(exam: str, deck_id: str, show_drafts: bool) -> Deck | None:
    return next((d for d in visible(exam, show_drafts) if d.id == deck_id), None)


def build_quiz(deck: Deck, picks: list[DeckCard], seed: str) -> list[dict[str, Any]]:
    """Questions with four options each. Stored with the quiz; the key never leaves the server
    until the student answers. Vocab decks also ask the other way round (meaning -> word)."""
    rng = random.Random(seed)  # noqa: S311 - option order only, not security
    questions = []
    for pos, card in enumerate(picks, start=1):
        reverse = deck.kind == "vocab" and pos % 2 == 0
        others = [c for c in deck.cards if c.id != card.id]
        # Nearest first: same skill, then same level, then the rest; shuffled inside each group.
        rng.shuffle(others)
        others.sort(key=lambda c: (c.skill != card.skill, c.level != card.level))
        distract = others[: len(OPTION_LETTERS) - 1]
        option_cards = [card, *distract]
        rng.shuffle(option_cards)
        questions.append({
            "position": pos,
            "card_id": card.id,
            "card_v": card.v,
            "direction": "reverse" if reverse else "forward",
            "prompt": card.back if reverse else card.front,
            "options": [{"key": OPTION_LETTERS[i], "card_id": oc.id,
                         "text": oc.front if reverse else oc.back}
                        for i, oc in enumerate(option_cards)],
            "answer": OPTION_LETTERS[option_cards.index(card)],
        })
    return questions


def public_question(q: dict[str, Any]) -> dict[str, Any]:
    """A quiz question without its key or which card each option came from."""
    return {"position": q["position"], "direction": q["direction"], "prompt": q["prompt"],
            "options": [{"key": o["key"], "text": o["text"]} for o in q["options"]]}


def explain(deck: Deck, q: dict[str, Any]) -> list[dict[str, Any]]:
    """Why each option is right or wrong: every option is some card's answer (or word)."""
    out = []
    for o in q["options"]:
        c = deck.card(o["card_id"])
        if c is None:
            why = ""
        elif q["direction"] == "reverse":
            why = f"{'Right. ' if o['key'] == q['answer'] else ''}{c.front}: {c.back}"
        elif o["key"] == q["answer"]:
            why = "Right. This is the answer on the card."
        else:
            why = f"This belongs to another card: {c.front}."
        out.append({"key": o["key"], "why": why})
    return out
