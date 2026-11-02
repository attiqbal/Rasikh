"""Spot the trap: a two-step game on real bank items, marked by the server (invariant 1).

Step 1: the student answers the question. Before this only the public question fields are sent
(`question_bank.service.public_view`). Afterwards they learn whether they were right and the
correct letter, plus, for each wrong option, a menu of four trap names (the true one and three
decoys, shuffled when the round started).

Step 2: the student names the trap behind each wrong option. Only now are the true trap codes,
the trap pages, the explanation and the distractor rationales released.

Both steps are final; repeating the same step with the same input returns the same result
(invariant 6). Rounds belong to one student and are reachable only by its owners (invariant 7).
No rounds while a mock is open. Scoring method: `spot-trap-v1` (one point per wrong option
named correctly, out of three); it is a study game and feeds no score, routing or mastery.
"""

import random
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.assessment.service import has_active_mock
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import traps
from app.modules.learn.models import TrapRound
from app.modules.question_bank import service as qb

METHOD = "spot-trap-v1"
MENU_SIZE = 4
NOT_SPOTTABLE = {"m-slip"}


class ConsentRequired(Exception):
    pass


class MockOpen(Exception):
    pass


class NoRounds(Exception):
    pass


class AlreadyDone(Exception):
    pass


class BadInput(ValueError):
    pass


def build_menus(codes: dict[str, str], library: list[traps.Trap],
                rng: random.Random) -> dict[str, list[str]]:
    """For each wrong letter: its true code plus decoys from the same section (Reading and Writing
    or Math), same family first, shuffled."""
    section = {t.code: t.section for t in library if t.kind == "trap"}
    menus: dict[str, list[str]] = {}
    for letter, true in sorted(codes.items()):
        pool = [t for t in library if t.kind == "trap" and t.section == section.get(true)]
        family = {t.code: t.family for t in pool}
        same = [t.code for t in pool if t.family == family.get(true) and t.code != true]
        other = [t.code for t in pool if t.family != family.get(true)]
        rng.shuffle(same)
        rng.shuffle(other)
        menu = [true, *(same + other)[:MENU_SIZE - 1]]
        rng.shuffle(menu)
        menus[letter] = menu
    return menus


def mark(true_codes: dict[str, str], guesses: dict[str, str]) -> int:
    """spot-trap-v1: one point per wrong option whose trap was named correctly."""
    return sum(1 for letter, code in true_codes.items() if guesses.get(letter) == code)


@dataclass
class SpotTrapService:
    db: Session
    identity: IdentityService
    settings: Settings
    rng: random.Random

    def start(self, user: User, student_id: UUID) -> TrapRound:
        profile = self.identity.owned_profile(user, student_id)
        if not self.identity.has_consent(profile.id, "guardian_consent"):
            raise ConsentRequired
        if has_active_mock(self.db, profile.id):
            raise MockOpen
        library = [t for t in traps.visible(self.settings) if t.kind == "trap"]
        if not library:
            raise NoRounds
        seen = set(self.db.scalars(select(TrapRound.question_version_id).where(
            TrapRound.student_profile_id == profile.id)))
        # A careless slip is not something you can spot by reasoning about the options, so items
        # with a slip option (mostly generic numeric distractors) are left out of the game.
        allowed = {t.code for t in library} - NOT_SPOTTABLE
        qv = qb.pick_trap_item(self.db, self.settings, allowed, seen, self.rng)
        if qv is None:
            raise NoRounds
        rnd = TrapRound(student_profile_id=profile.id, question_version_id=qv.id,
                        menus=build_menus(qb.trap_codes(qv), library, self.rng),
                        method_version=METHOD)
        self.db.add(rnd)
        self.db.flush()
        return rnd

    def owned(self, user: User, round_id: UUID) -> TrapRound:
        rnd = self.db.get(TrapRound, round_id)
        if rnd is None:
            raise NotFound
        self.identity.owned_profile(user, rnd.student_profile_id)
        return rnd

    def answer(self, user: User, round_id: UUID, raw: str) -> TrapRound:
        rnd = self.owned(user, round_id)
        letter = raw.strip().upper()
        if letter not in qb.LETTERS:
            raise BadInput("Choose A, B, C or D.")
        if rnd.answered_at is not None:
            if rnd.answer != letter:
                raise AlreadyDone
            return rnd
        qv = self._version(rnd)
        rnd.answer, rnd.is_correct = letter, letter == qb.answer_key(qv)
        rnd.answered_at = datetime.now(UTC)
        self.db.flush()
        return rnd

    def name_traps(self, user: User, round_id: UUID, raw: dict[str, str]) -> TrapRound:
        rnd = self.owned(user, round_id)
        if rnd.answered_at is None:
            raise BadInput("Answer the question first.")
        guesses = {k.strip().upper(): v for k, v in raw.items()}
        if set(guesses) != set(rnd.menus):
            raise BadInput("Name a trap for each wrong option.")
        if any(code not in rnd.menus[letter] for letter, code in guesses.items()):
            raise BadInput("Pick a trap from the list for each option.")
        if rnd.guessed_at is not None:
            if rnd.guesses != guesses:
                raise AlreadyDone
            return rnd
        rnd.guesses = guesses
        rnd.spotted = mark(qb.trap_codes(self._version(rnd)), guesses)
        rnd.guessed_at = datetime.now(UTC)
        self.db.flush()
        return rnd

    def view(self, rnd: TrapRound) -> dict[str, Any]:
        qv = self._version(rnd)
        out: dict[str, Any] = {"id": str(rnd.id), "method_version": rnd.method_version,
                               "question": qb.public_view(qv), "answered": False,
                               "named": False}
        if rnd.answered_at is None:
            return out
        names = {t.code: t for t in traps.load_all()}
        out.update({
            "answered": True, "your_answer": rnd.answer, "correct": rnd.is_correct,
            "correct_answer": qb.answer_key(qv),
            "menus": {letter: [{"code": c, "name": names[c].name if c in names else c}
                               for c in menu] for letter, menu in sorted(rnd.menus.items())}})
        if rnd.guessed_at is None:
            return out
        true = qb.trap_codes(qv)
        out.update({
            "named": True, "spotted": rnd.spotted, "out_of": len(true),
            "results": {letter: {"guess": (rnd.guesses or {}).get(letter), "code": code,
                                 "right": (rnd.guesses or {}).get(letter) == code,
                                 **({"trap": traps.card(names[code])} if code in names else {})}
                        for letter, code in sorted(true.items())},
            "feedback": qb.feedback_view(qv)})
        return out

    def stats(self, profile_id: UUID) -> dict[str, dict[str, int]]:
        """Per trap code: how often the student was asked to name it and got it right."""
        out: dict[str, dict[str, int]] = {}
        rounds = self.db.scalars(select(TrapRound).where(
            TrapRound.student_profile_id == profile_id, TrapRound.guessed_at.is_not(None)))
        for rnd in rounds:
            true = qb.trap_codes(self._version(rnd))
            for letter, code in true.items():
                row = out.setdefault(code, {"asked": 0, "named": 0})
                row["asked"] += 1
                row["named"] += 1 if (rnd.guesses or {}).get(letter) == code else 0
        return out

    def _version(self, rnd: TrapRound) -> Any:
        qv = qb.get_version(self.db, rnd.question_version_id)
        if qv is None:  # cannot happen: the foreign key forbids it
            raise RuntimeError("question version missing")
        return qv
