"""Study decks for every exam: deck lists with progress, study sessions on the `spaced-v1`
schedule, and quizzes marked by `deck-quiz-v1`.

Ownership is checked on every call (invariant 7), and a student sees only the decks of the exams
they are enrolled in. Ratings and quiz answers are a study aid: nothing here reaches scoring.
"""

import random
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.curriculum import exams
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import decks, spaced
from app.modules.learn.decks import Deck, DeckCard
from app.modules.learn.models import DeckCardState, DeckQuiz

NEW_PER_SESSION = 10
# Cards in their short "again" wait count as due, so a miss can be studied straight away.
LEARN_AHEAD = spaced.AGAIN_WAIT


class NotEnrolled(Exception):
    """The student does not study this exam."""


class ConsentRequired(Exception):
    """Study history is only kept once a guardian has confirmed consent (as for practice)."""


def _schedule(row: DeckCardState | None) -> spaced.CardSchedule | None:
    return None if row is None else spaced.CardSchedule(row.interval_days, row.ease)


@dataclass
class DeckService:
    db: Session
    identity: IdentityService
    show_drafts: bool = False

    # -- helpers -------------------------------------------------------------------------------

    def _exams(self, profile: StudentProfile) -> list[str]:
        return self.identity.enrolments(profile.id) or [exams.DEFAULT_EXAM]

    def _profile_for(self, user: User, student_id: UUID, exam: str | None) -> tuple[
            StudentProfile, str]:
        profile = self.identity.owned_profile(user, student_id)
        open_exams = self._exams(profile)
        exam = exam or open_exams[0]
        if exam not in open_exams:
            raise NotEnrolled(exam)
        return profile, exam

    def _consented(self, profile: StudentProfile) -> None:
        if not self.identity.has_consent(profile.id, "guardian_consent"):
            raise ConsentRequired

    def _deck(self, exam: str, deck_id: str) -> Deck:
        deck = decks.find(exam, deck_id, self.show_drafts)
        if deck is None:
            raise NotFound
        return deck

    def _states(self, profile_id: UUID, deck_ids: list[str]) -> dict[str, DeckCardState]:
        if not deck_ids:
            return {}
        rows = self.db.scalars(select(DeckCardState).where(
            DeckCardState.student_profile_id == profile_id,
            DeckCardState.deck_id.in_(deck_ids)))
        return {r.card_id: r for r in rows}

    @staticmethod
    def _counts(deck: Deck, states: dict[str, DeckCardState], now: datetime) -> dict[str, int]:
        out = {"new": 0, "learning": 0, "mastered": 0, "due": 0}
        for c in deck.cards:
            row = states.get(c.id)
            out[spaced.stage(_schedule(row))] += 1
            if row is not None and row.due_at <= now + LEARN_AHEAD:
                out["due"] += 1
        return out

    def _card_out(self, card: DeckCard, row: DeckCardState | None, deck: Deck,
                  now: datetime) -> dict[str, Any]:
        sched = _schedule(row) or spaced.NEW
        return {**card.view(), "deck_id": deck.id, "deck_title": deck.title, "kind": deck.kind,
                "stage": spaced.stage(_schedule(row)),
                "changed": row is not None and row.card_version != card.v,
                "lesson_id": card.skill if deck.exam == "sat" else None,
                "next": spaced.preview(sched, now)}

    # -- reads ---------------------------------------------------------------------------------

    def overview(self, user: User, student_id: UUID, exam: str | None) -> dict[str, Any]:
        profile, exam = self._profile_for(user, student_id, exam)
        now = datetime.now(UTC)
        shown = decks.visible(exam, self.show_drafts)
        states = self._states(profile.id, [d.id for d in shown])
        rows = [{**d.summary(), **self._counts(d, states, now)} for d in shown]
        keys = ("count", "new", "learning", "mastered", "due")
        total = {k: sum(r[k] for r in rows) for k in keys}
        return {"exam": exam, "exams": [{"id": e, "short": exams.get(e).short}
                                        for e in self._exams(profile)],
                "decks": rows, "totals": total, "schedule_version": spaced.SCHEDULE_VERSION}

    def deck(self, user: User, student_id: UUID, exam: str | None, deck_id: str) -> dict[str, Any]:
        """The whole deck as a list (the "read it all" view), with each card's stage."""
        profile, exam = self._profile_for(user, student_id, exam)
        deck = self._deck(exam, deck_id)
        now = datetime.now(UTC)
        states = self._states(profile.id, [deck.id])
        return {**deck.summary(), **self._counts(deck, states, now),
                "cards": [self._card_out(c, states.get(c.id), deck, now) for c in deck.cards]}

    def study(self, user: User, student_id: UUID, exam: str | None, deck_id: str | None,
              limit: int = 20, level: str | None = None, mode: str = "due") -> dict[str, Any]:
        """A study session: cards due now first, then up to NEW_PER_SESSION new cards.
        `deck_id` None mixes every deck of the exam. `mode` "all" goes through the whole deck in
        order (cramming before a test) without waiting for due dates."""
        profile, exam = self._profile_for(user, student_id, exam)
        pool = ([self._deck(exam, deck_id)] if deck_id
                else list(decks.visible(exam, self.show_drafts)))
        now = datetime.now(UTC)
        states = self._states(profile.id, [d.id for d in pool])
        due: list[tuple[datetime, DeckCard, Deck]] = []
        new: list[tuple[DeckCard, Deck]] = []
        rest: list[tuple[DeckCard, Deck]] = []
        for d in pool:
            for c in d.cards:
                if level and c.level != level:
                    continue
                row = states.get(c.id)
                if row is None:
                    new.append((c, d))
                elif row.due_at <= now + LEARN_AHEAD:
                    due.append((row.due_at, c, d))
                else:
                    rest.append((c, d))
        due.sort(key=lambda x: x[0])
        queue = [(c, d) for _, c, d in due] + new[:NEW_PER_SESSION]
        if mode == "all":
            queue = [(c, d) for _, c, d in due] + new + rest
        queue = queue[:limit]
        return {"exam": exam, "deck_id": deck_id, "mode": mode, "due": len(due),
                "new_available": len(new), "schedule_version": spaced.SCHEDULE_VERSION,
                "cards": [self._card_out(c, states.get(c.id), d, now) for c, d in queue]}

    # -- writes --------------------------------------------------------------------------------

    def _apply(self, profile: StudentProfile, deck: Deck, card: DeckCard, rating: str,
               now: datetime) -> DeckCardState:
        row = self.db.scalar(select(DeckCardState).where(
            DeckCardState.student_profile_id == profile.id, DeckCardState.card_id == card.id)
            .with_for_update())
        sched, due_at = spaced.next_state(_schedule(row) or spaced.NEW, rating, now)
        if row is None:
            row = DeckCardState(student_profile_id=profile.id, exam_code=deck.exam,
                                deck_id=deck.id, card_id=card.id, reviews=0, lapses=0)
            self.db.add(row)
        row.card_version = card.v
        row.interval_days, row.ease, row.due_at = sched.interval_days, sched.ease, due_at
        row.reviews = (row.reviews or 0) + 1
        row.lapses = (row.lapses or 0) + (1 if rating == "again" else 0)
        row.last_rating, row.last_reviewed_at = rating, now
        row.schedule_version = spaced.SCHEDULE_VERSION
        self.db.flush()
        return row

    def review(self, user: User, student_id: UUID, exam: str | None, deck_id: str,
               card_id: str, rating: str) -> dict[str, Any]:
        profile, exam = self._profile_for(user, student_id, exam)
        self._consented(profile)
        deck = self._deck(exam, deck_id)
        card = deck.card(card_id)
        if card is None:
            raise NotFound
        now = datetime.now(UTC)
        row = self._apply(profile, deck, card, rating, now)
        return {"card_id": card.id, "rating": rating, "due_at": row.due_at.isoformat(),
                "interval_days": row.interval_days, "stage": spaced.stage(_schedule(row)),
                "schedule_version": spaced.SCHEDULE_VERSION}

    def start_quiz(self, user: User, student_id: UUID, exam: str | None, deck_id: str,
                   size: int) -> dict[str, Any]:
        profile, exam = self._profile_for(user, student_id, exam)
        self._consented(profile)
        deck = self._deck(exam, deck_id)
        states = self._states(profile.id, [deck.id])
        now = datetime.now(UTC)
        # Cards that need it most first: due, then ones studied but not mastered, then new.
        def need(c: DeckCard) -> tuple[int, str]:
            row = states.get(c.id)
            if row is not None and row.due_at <= now + LEARN_AHEAD:
                return (0, c.id)
            if row is not None and spaced.stage(_schedule(row)) == "learning":
                return (1, c.id)
            return (2 if row is None else 3, c.id)
        quiz = DeckQuiz(student_profile_id=profile.id, exam_code=exam, deck_id=deck.id,
                        deck_version=deck.version, questions=[], answers={}, correct=0,
                        method_version=decks.QUIZ_VERSION)
        self.db.add(quiz)
        self.db.flush()
        ranked = sorted(deck.cards, key=need)[: min(size, len(deck.cards))]
        random.Random(str(quiz.id)).shuffle(ranked)  # noqa: S311 - order only, not security
        quiz.questions = decks.build_quiz(deck, ranked, str(quiz.id))
        self.db.flush()
        return self._quiz_out(quiz, deck)

    def _quiz(self, user: User, quiz_id: UUID) -> tuple[DeckQuiz, StudentProfile]:
        quiz = self.db.get(DeckQuiz, quiz_id)
        if quiz is None:
            raise NotFound
        return quiz, self.identity.owned_profile(user, quiz.student_profile_id)

    def get_quiz(self, user: User, quiz_id: UUID) -> dict[str, Any]:
        quiz, _ = self._quiz(user, quiz_id)
        return self._quiz_out(quiz, decks.find(quiz.exam_code, quiz.deck_id, True))

    def answer(self, user: User, quiz_id: UUID, position: int, choice: str) -> dict[str, Any]:
        """Mark one answer. The first answer stands; asking again returns the same result. A
        right answer counts as "good" on the card's schedule and a wrong one as "again"."""
        quiz, profile = self._quiz(user, quiz_id)
        self.db.refresh(quiz, with_for_update=True)
        q = next((x for x in quiz.questions if x["position"] == position), None)
        if q is None or choice not in decks.OPTION_LETTERS:
            raise NotFound
        deck = decks.find(quiz.exam_code, quiz.deck_id, True)
        if str(position) not in quiz.answers:
            now = datetime.now(UTC)
            ok = choice == q["answer"]
            quiz.answers = {**quiz.answers, str(position): choice}
            quiz.correct += 1 if ok else 0
            if len(quiz.answers) == len(quiz.questions):
                quiz.finished_at = now
            card = deck.card(q["card_id"]) if deck else None
            if deck and card:
                self._apply(profile, deck, card, "good" if ok else "again", now)
            self.db.flush()
        return self._answer_out(quiz, q, deck)

    def _answer_out(self, quiz: DeckQuiz, q: dict[str, Any], deck: Deck | None) -> dict[str, Any]:
        chosen = quiz.answers[str(q["position"])]
        card = deck.card(q["card_id"]) if deck else None
        return {"position": q["position"], "choice": chosen, "answer": q["answer"],
                "correct": chosen == q["answer"],
                "explanations": decks.explain(deck, q) if deck else [],
                "card": card.view() if card else None,
                "score": {"correct": quiz.correct, "answered": len(quiz.answers),
                          "total": len(quiz.questions)},
                "finished": quiz.finished_at is not None}

    def _quiz_out(self, quiz: DeckQuiz, deck: Deck | None) -> dict[str, Any]:
        return {"id": str(quiz.id), "exam": quiz.exam_code, "deck_id": quiz.deck_id,
                "deck_title": deck.title if deck else quiz.deck_id,
                "method_version": quiz.method_version,
                "questions": [decks.public_question(q) for q in quiz.questions],
                "answered": [self._answer_out(quiz, q, deck) for q in quiz.questions
                             if str(q["position"]) in quiz.answers],
                "score": {"correct": quiz.correct, "answered": len(quiz.answers),
                          "total": len(quiz.questions)},
                "finished": quiz.finished_at is not None}
