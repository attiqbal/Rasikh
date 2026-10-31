"""Service interface of question_bank: other modules read questions only through here."""

import random
import re
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.question_bank.models import Question, QuestionVersion

SERVABLE = ("approved", "published")
# Fields a student may see before answering. The key, accepted answers, explanation, rationales
# and validation notes stay on the server until the answer is in (invariant 1).
HIDDEN_FIELDS = {"correct_answer", "accepted_answers", "explanation", "distractor_rationales",
                 "validation_results", "author", "provenance", "copyright_declaration"}


@dataclass(frozen=True)
class Selection:
    section: str | None = None
    domain: str | None = None
    skill_id: str | None = None


def is_unreviewed(qv: QuestionVersion) -> bool:
    return qv.status not in SERVABLE


def _eligible_rows(db: Session, settings: Settings, sel: Selection) -> list[tuple[UUID, str]]:
    """(version id, question id) of the latest servable version of each matching question."""
    stmt = (
        select(QuestionVersion.id, QuestionVersion.question_id, QuestionVersion.version,
               QuestionVersion.status, QuestionVersion.difficulty_basis)
        .join(Question, Question.id == QuestionVersion.question_id)
        .order_by(QuestionVersion.question_id, QuestionVersion.version.desc())
    )
    if sel.section:
        stmt = stmt.where(Question.section == sel.section)
    if sel.domain:
        stmt = stmt.where(Question.domain == sel.domain)
    if sel.skill_id:
        stmt = stmt.where(Question.skill_id == sel.skill_id)
    seen: set[str] = set()
    out: list[tuple[UUID, str]] = []
    for vid, qid, _version, status, basis in db.execute(stmt):
        if qid in seen:
            continue
        seen.add(qid)  # only the newest version of a question is ever served
        if status in SERVABLE or (settings.serve_unreviewed_items and status == "draft"
                                  and basis == "reviewed"):
            out.append((vid, qid))
    return out


def _signature(qv: QuestionVersion) -> str:
    """Stem plus passage with numbers masked: generated clones differ only by their numbers."""
    text = f'{qv.content.get("stimulus", "")} {qv.content.get("stem", "")}'
    return re.sub(r"\d+", "#", text)[:160]


def pick_for_practice(db: Session, settings: Settings, sel: Selection, count: int,
                      already_seen: set[UUID], rng: random.Random) -> list[QuestionVersion]:
    """Random questions, unseen ones first, never two near-clones (same stem apart from numbers)."""
    rows = _eligible_rows(db, settings, sel)
    unseen = [r for r in rows if r[0] not in already_seen]
    seen = [r for r in rows if r[0] in already_seen]
    rng.shuffle(unseen)
    rng.shuffle(seen)
    chosen: list[QuestionVersion] = []
    signatures: set[str] = set()
    for vid, _qid in unseen + seen:
        if len(chosen) == count:
            break
        qv = db.get(QuestionVersion, vid)
        if qv is None:
            continue
        sig = _signature(qv)
        if sig in signatures:
            continue
        signatures.add(sig)
        chosen.append(qv)
    return chosen


def get_version(db: Session, version_id: UUID) -> QuestionVersion | None:
    return db.get(QuestionVersion, version_id)


def public_view(qv: QuestionVersion) -> dict[str, Any]:
    """What the student sees while answering."""
    shown = {k: v for k, v in qv.content.items() if k not in HIDDEN_FIELDS}
    return {"question_id": qv.question_id, "answer_type": qv.answer_type,
            "unreviewed": is_unreviewed(qv), **shown}


def answer_key(qv: QuestionVersion) -> str:
    return str(qv.content["correct_answer"])


def accepted_answers(qv: QuestionVersion) -> list[str]:
    return [str(a) for a in qv.content.get("accepted_answers") or [qv.content["correct_answer"]]]


def feedback_view(qv: QuestionVersion) -> dict[str, Any]:
    """Shown only after the answer is saved."""
    return {"correct_answer": answer_key(qv), "explanation": qv.content.get("explanation"),
            "distractor_rationales": qv.content.get("distractor_rationales")}
