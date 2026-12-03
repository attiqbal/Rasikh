"""Practice sets: short, untimed sets with instant feedback. Marking is server-side (inv. 1).

Rules: a student can only practise after guardian consent (nothing is saved before it); the first
answer to an item is final; a retry of the same answer returns the same result (inv. 6); a set
belongs to one student and is reachable only by that student's owners (inv. 7).
"""

import random
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.assessment import pace
from app.modules.assessment.models import PracticeItem, PracticeSet
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, NotFound
from app.modules.question_bank import service as qb
from app.modules.scoring import marking

MAX_SET_SIZE = 20
MAX_TIME_MS = 60 * 60 * 1000
CONFIDENCE = ("sure", "think", "guess")
# Set builder levels: the difficulty bands (1-7) each one asks for. The same split the mock
# engine uses (easy 1-3, medium 4-5, hard 6-7). Bands are estimates until real answers calibrate
# them, so the app words these as "easier" and "harder", never as a score level.
LEVELS: dict[str, tuple[int, int]] = {"easy": (1, 3), "medium": (4, 5), "hard": (6, 7)}
LEVEL_VERSION = "practice-level-v1"


class ConsentRequired(Exception):
    pass


class NoQuestions(Exception):
    pass


class AlreadyAnswered(Exception):
    pass


class BadAnswer(ValueError):
    pass


@dataclass
class PracticeService:
    db: Session
    identity: IdentityService
    settings: Settings
    rng: random.Random

    def create_set(self, user: User, student_id: UUID, selection: qb.Selection,
                   count: int, daily: date | None = None,
                   exercise_id: str | None = None,
                   mix: list[tuple[qb.Selection, int]] | None = None,
                   unit: dict[str, str] | None = None, timed: bool = False,
                   level: str | None = None) -> PracticeSet:
        """A new set. With `mix`, questions are drawn per (selection, count) and interleaved,
        which is how a unit check covers every skill of a learning-path unit."""
        profile = self.identity.owned_profile(user, student_id)
        if not self.identity.has_consent(profile.id, "guardian_consent"):
            raise ConsentRequired
        if not 1 <= count <= MAX_SET_SIZE:
            raise BadAnswer(f"Choose between 1 and {MAX_SET_SIZE} questions.")
        if level is not None:
            if level not in LEVELS:
                raise BadAnswer("Choose easier, medium or harder questions.")
            low, high = LEVELS[level]
            selection = replace(selection, difficulty_min=low, difficulty_max=high)
        seen = set(self.db.scalars(
            select(PracticeItem.question_version_id)
            .join(PracticeSet, PracticeSet.id == PracticeItem.practice_set_id)
            .where(PracticeSet.student_profile_id == profile.id)
        ))
        if mix:
            versions: list[Any] = []
            for sel, n in mix:
                taken = seen | {v.id for v in versions}
                versions += qb.pick_for_practice(self.db, self.settings, sel, n, taken, self.rng)
            self.rng.shuffle(versions)
        else:
            versions = qb.pick_for_practice(self.db, self.settings, selection, count, seen,
                                            self.rng)
        if not versions:
            raise NoQuestions
        pset = PracticeSet(student_profile_id=profile.id, selection={
            "section": selection.section, "domain": selection.domain,
            "skill_id": selection.skill_id, "count": count,
            **({"exam": selection.exam} if selection.exam != "sat" else {}),
            **({"difficulty": [selection.difficulty_min, selection.difficulty_max]}
               if selection.difficulty_min or selection.difficulty_max else {}),
            **({"exercise_id": exercise_id} if exercise_id else {}),
            # How many of the questions are at the level asked for: when that level runs short
            # the set is topped up from the others, and the app says so.
            **({"level": level, "level_version": LEVEL_VERSION,
                "in_level": sum(1 for v in versions
                                if LEVELS[level][0] <= v.difficulty <= LEVELS[level][1])}
               if level else {}),
            **(unit or {}),
            **({"timed": True, "pace_version": pace.PACE_VERSION} if timed else {}),
            **({"daily": daily.isoformat()} if daily else {})})
        self.db.add(pset)
        self.db.flush()
        for pos, qv in enumerate(versions, start=1):
            self.db.add(PracticeItem(practice_set_id=pset.id, position=pos,
                                     question_version_id=qv.id))
        self.db.flush()
        return pset

    def daily_set(self, user: User, student_id: UUID, today: date, count: int,
                  exam: str = "sat") -> PracticeSet:
        """Today's "Daily" set of one course: the same one is returned however often it is asked
        for. A student on two courses gets one set a day in each."""
        profile = self.identity.owned_profile(user, student_id)
        of_exam = PracticeSet.selection["exam"].astext  # only stored for courses other than SAT
        existing = self.db.scalar(select(PracticeSet).where(
            PracticeSet.student_profile_id == profile.id,
            PracticeSet.selection["daily"].astext == today.isoformat(),
            of_exam.is_(None) if exam == "sat" else of_exam == exam))
        if existing is not None:
            return existing
        return self.create_set(user, student_id, qb.Selection(exam=exam), count, daily=today)

    def owned_set(self, user: User, set_id: UUID) -> PracticeSet:
        pset = self.db.get(PracticeSet, set_id)
        if pset is None:
            raise NotFound
        self.identity.owned_profile(user, pset.student_profile_id)  # raises NotFound if not theirs
        return pset

    def item_for_help(self, user: User, set_id: UUID,
                      position: int) -> tuple[PracticeSet, Any, str | None]:
        """The set, the question version and the student's answer, None if not answered yet."""
        pset = self.owned_set(user, set_id)
        item = self.db.scalar(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id, PracticeItem.position == position))
        if item is None:
            raise NotFound
        return pset, self._version(item), item.answer if item.answered_at else None

    def confidence_of(self, user: User, set_id: UUID, position: int) -> str | None:
        """What the student said about how sure they were (sure, think, guess), if anything."""
        pset = self.owned_set(user, set_id)
        item = self.db.scalar(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id, PracticeItem.position == position))
        if item is None:
            raise NotFound
        return item.confidence

    def answered_item(self, user: User, set_id: UUID,
                      position: int) -> tuple[Any, str, bool] | None:
        """(question version, the student's answer, correct?) once answered, else None."""
        pset = self.owned_set(user, set_id)
        item = self.db.scalar(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id, PracticeItem.position == position))
        if item is None:
            raise NotFound
        if item.answered_at is None or item.answer is None or item.is_correct is None:
            return None
        return self._version(item), item.answer, item.is_correct

    def view(self, pset: PracticeSet) -> dict[str, Any]:
        items = self._items(pset)
        out: list[dict[str, Any]] = []
        for item in items:
            qv = self._version(item)
            entry: dict[str, Any] = {"position": item.position, "question": qb.public_view(qv),
                                     "answered": item.answered_at is not None}
            if item.answered_at is not None:
                entry.update({"your_answer": item.answer, "correct": item.is_correct,
                              "confidence": item.confidence,
                              "feedback": qb.feedback_view(qv)})
            entry["hint_level_used"] = item.hint_level_used
            out.append(entry)
        return {"id": str(pset.id), "status": pset.status, "selection": pset.selection,
                "items": out}

    def record_help(self, user: User, set_id: UUID, position: int, *, hint_level: int = 0,
                    tutor: bool = False) -> None:
        """Note that help was used on a question (PERSONALIZED_LEARNING 5). Keeps the highest hint
        level seen before the answer, so repeating a request changes nothing (inv. 6). Never
        changes correctness."""
        pset = self.owned_set(user, set_id)
        item = self.db.scalar(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id, PracticeItem.position == position))
        if item is None:
            raise NotFound
        if hint_level and item.answered_at is None:
            item.hint_level_used = max(item.hint_level_used or 0, min(hint_level, 3))
        if tutor:
            item.tutor_used = True
        self.db.flush()

    def answer(self, user: User, set_id: UUID, position: int, raw: str | None,
               time_ms: int | None, confidence: str | None = None) -> dict[str, Any]:
        pset = self.owned_set(user, set_id)
        item = self.db.scalar(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id, PracticeItem.position == position))
        if item is None:
            raise NotFound
        qv = self._version(item)
        answer = marking.normalise_answer(qv.answer_type, raw)
        if answer is None or not answer:
            raise BadAnswer("Enter an answer.")
        if confidence is not None and confidence not in CONFIDENCE:
            raise BadAnswer("Confidence must be sure, think or guess.")
        if item.answered_at is not None:
            if item.answer != answer:
                raise AlreadyAnswered
            return self._result(item, qv)
        if pset.status == "finished":
            raise AlreadyAnswered
        options, parts = qb.answer_shape(qv)
        if problem := marking.entry_problem(qv.answer_type, answer, options, parts):
            raise BadAnswer(problem)
        correct = marking.mark_typed(qv.answer_type, answer, qb.answer_key(qv),
                                     qb.accepted_answers(qv))
        item.answer, item.is_correct = answer, correct
        item.answered_at = datetime.now(UTC)
        item.time_ms = min(max(time_ms or 0, 0), MAX_TIME_MS) if time_ms is not None else None
        item.spr_normaliser_version = marking.SPR_NORMALISER_VERSION
        item.confidence = confidence
        self.db.flush()
        return self._result(item, qv)

    def finish(self, user: User, set_id: UUID) -> dict[str, Any]:
        pset = self.owned_set(user, set_id)
        if pset.status != "finished":
            pset.status, pset.finished_at = "finished", datetime.now(UTC)
            self.db.flush()
        items = self._items(pset)
        by_skill: dict[str, dict[str, int]] = {}
        times: list[int] = []
        allowed: list[int] = []
        targets = pace.targets(str(pset.selection.get("exam") or "sat"))
        for item in items:
            qv = self._version(item)
            if item.answered_at is not None and item.time_ms is not None:
                times.append(item.time_ms)
                section = getattr(getattr(qv, "question", None), "section", None)
                allowed.append(targets.get(str(section), 0))
            skill = qv.content.get("skill_id") or self._skill(qv)
            row = by_skill.setdefault(str(skill), {"answered": 0, "correct": 0, "total": 0})
            row["total"] += 1
            if item.answered_at is not None:
                row["answered"] += 1
                row["correct"] += 1 if item.is_correct else 0
        return {"id": str(pset.id), "status": pset.status,
                "answered": sum(r["answered"] for r in by_skill.values()),
                "correct": sum(r["correct"] for r in by_skill.values()),
                "total": len(items), "by_skill": by_skill,
                # Median time per answered question against the test's pace (pace-v1).
                "pace": {"pace_version": pace.PACE_VERSION,
                         "median_seconds": pace.median_seconds(times),
                         "target_seconds": round(sum(allowed) / len(allowed)) if allowed else None,
                         "timed": bool(pset.selection.get("timed"))}}

    # ---- helpers ----
    def _items(self, pset: PracticeSet) -> list[PracticeItem]:
        return list(self.db.scalars(select(PracticeItem).where(
            PracticeItem.practice_set_id == pset.id).order_by(PracticeItem.position)))

    def _version(self, item: PracticeItem) -> Any:
        qv = qb.get_version(self.db, item.question_version_id)
        if qv is None:  # cannot happen: the foreign key forbids it
            raise RuntimeError("question version missing")
        return qv

    def _skill(self, qv: Any) -> str:
        from app.modules.question_bank.models import Question
        q = self.db.get(Question, qv.question_id)
        return q.skill_id if q else "unknown"

    @staticmethod
    def _result(item: PracticeItem, qv: Any) -> dict[str, Any]:
        return {"position": item.position, "your_answer": item.answer, "correct": item.is_correct,
                "confidence": item.confidence, "feedback": qb.feedback_view(qv)}
