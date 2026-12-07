"""Service interface of question_bank: other modules read questions only through here."""

import random
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.question_bank.models import Question, QuestionVersion

SERVABLE = ("approved", "published")
# Fields a student may see before answering. This is an allowlist: any field added to an item
# later (hints, steps, evidence spans, trap types, notes) stays on the server until a view is
# written that releases it on purpose. The key, accepted answers, explanation and rationales are
# released only after the answer is in (invariant 1).
SHOWN_FIELDS = ("stimulus", "stem", "options", "figure", "section", "domain", "skill_id",
                "calculator_allowed", "estimated_time_seconds", "passage_id",
                # Display fields of other exams' formats (never the key).
                "table", "statements", "statement_options", "columns", "select_count", "tabs",
                # The language the item is written in, "en" or "ar" (Rasikh WS1); the web app sets
                # the item's lang and direction from it. Absent means English.
                "lang")


@dataclass(frozen=True)
class Selection:
    section: str | None = None
    domain: str | None = None
    skill_id: str | None = None
    # Preferred difficulty band (1-7). Questions in the band come first; if the band runs short
    # the set is topped up from the rest of the selection, so a set is never empty for it.
    difficulty_min: int | None = None
    difficulty_max: int | None = None
    exam: str = "sat"  # questions are served per exam; the SAT unless a course says otherwise


def is_unreviewed(qv: QuestionVersion) -> bool:
    return qv.status not in SERVABLE


def _eligible_rows(db: Session, settings: Settings, sel: Selection) -> list[tuple[UUID, str]]:
    """(version id, question id) of the latest servable version of each matching question."""
    return [(vid, qid) for vid, qid, _d, _s in _eligible(db, settings, sel)]


def _eligible(db: Session, settings: Settings,
              sel: Selection) -> list[tuple[UUID, str, int, str]]:
    """(version id, question id, difficulty, skill id) of each matching servable question."""
    stmt = (
        select(QuestionVersion.id, QuestionVersion.question_id, QuestionVersion.version,
               QuestionVersion.status, QuestionVersion.difficulty_basis,
               QuestionVersion.difficulty, Question.skill_id)
        .join(Question, Question.id == QuestionVersion.question_id)
        .order_by(QuestionVersion.question_id, QuestionVersion.version.desc())
    )
    stmt = stmt.where(Question.exam_code == sel.exam)
    if sel.section:
        stmt = stmt.where(Question.section == sel.section)
    if sel.domain:
        stmt = stmt.where(Question.domain == sel.domain)
    if sel.skill_id:
        stmt = stmt.where(Question.skill_id == sel.skill_id)
    seen: set[str] = set()
    out: list[tuple[UUID, str, int, str]] = []
    for vid, qid, _version, status, basis, difficulty, skill in db.execute(stmt):
        if qid in seen:
            continue
        seen.add(qid)  # only the newest version of a question is ever served
        if status in SERVABLE or (settings.serve_unreviewed_items and status == "draft"
                                  and basis == "reviewed"):
            out.append((vid, qid, difficulty, skill))
    return out


def count_by_skill(db: Session, settings: Settings, exam: str = "sat") -> dict[str, int]:
    """How many questions a student could be served for each skill of an exam."""
    counts: dict[str, int] = {}
    for _vid, _qid, _d, skill in _eligible(db, settings, Selection(exam=exam)):
        counts[skill] = counts.get(skill, 0) + 1
    return counts


def pick_for_form(db: Session, settings: Settings, section: str, bands: dict[str, int],
                  taken: set[str], rng: random.Random,
                  exam: str = "sat", balance_domains: bool = False,
                  domain_shares: dict[str, float] | None = None) -> list[QuestionVersion]:
    """Questions for one exam module: `bands` maps "easy"/"medium"/"hard" to how many are wanted.

    With `balance_domains` (GMAT pools) the domain with the fewest questions chosen so far goes
    first, so small domains (e.g. Table Analysis next to Data Sufficiency) get an equal share.

    With `domain_shares` (SAT, GRE: the blueprint's share per domain) the module gets each domain's
    share of its questions, spread across the bands: the domain with the most of its quota still
    open goes first, and a domain whose band is empty is skipped (its quota is made up elsewhere).

    Easy is difficulty 1-3, medium 4-5, hard 6-7. Without shares, the domain with most questions
    left goes first within a band, so every domain is represented, and near-clones are skipped.
    `taken` holds question ids already used by the form and is updated. A short band is topped
    up from the nearest bands.
    """
    ranges = {"easy": (1, 3), "medium": (4, 5), "hard": (6, 7)}
    order = ["easy", "medium", "hard"]
    pool: dict[str, dict[str, list[QuestionVersion]]] = {b: {} for b in order}
    for vid, qid in _eligible_rows(db, settings, Selection(section=section, exam=exam)):
        if qid in taken:
            continue
        qv = db.get(QuestionVersion, vid)
        q = db.get(Question, qid)
        if qv is None or q is None:
            continue
        band = next(b for b in order if ranges[b][0] <= qv.difficulty <= ranges[b][1])
        pool[band].setdefault(q.domain, []).append(qv)
    for domains in pool.values():
        for items in domains.values():
            rng.shuffle(items)
    chosen: list[QuestionVersion] = []
    signatures: set[str] = set()
    used: Counter[str] = Counter()
    quota = domain_quotas(domain_shares, sum(bands.values()), rng) if domain_shares else {}

    def take(band: str) -> bool:
        domains = pool[band]

        def order_key(d: str) -> tuple[int, int, int, float]:
            share = used[d] if balance_domains else 0
            return -(quota.get(d, 0) - used[d]), share, -len(domains[d]), rng.random()

        for domain in sorted(domains, key=order_key):
            while domains[domain]:
                qv = domains[domain].pop()
                sig = _signature(qv)
                if sig not in signatures:
                    signatures.add(sig)
                    taken.add(qv.question_id)
                    chosen.append(qv)
                    used[domain] += 1
                    return True
        return False

    shortfall = 0
    for band in order:
        got = 0
        for _ in range(bands.get(band, 0)):
            if take(band):
                got += 1
        shortfall += bands.get(band, 0) - got
    for band in ("medium", "easy", "hard"):  # top up
        while shortfall > 0 and take(band):
            shortfall -= 1
    rng.shuffle(chosen)
    return chosen


def domain_quotas(shares: dict[str, float], total: int, rng: random.Random) -> dict[str, int]:
    """Whole questions per domain for a module of `total`: the largest remainder method.

    Ties between equal remainders are broken at random, so the odd question rotates between
    domains from one form to the next.
    """
    weight = sum(shares.values())
    raw = {d: total * w / weight for d, w in shares.items()}
    quota = {d: int(v) for d, v in raw.items()}
    spare = total - sum(quota.values())
    order = sorted(raw, key=lambda d: (-(raw[d] - quota[d]), rng.random()))
    for d in order[:spare]:
        quota[d] += 1
    return quota


def pick_sets_for_form(db: Session, settings: Settings, section: str, count: int,
                       taken: set[str], rng: random.Random,
                       exam: str = "sat") -> list[list[QuestionVersion]]:
    """Whole item sets for one topic: a set is questions sharing a `set_id` (and one vignette).

    Questions of a set stay together, in `set_position` order. A set is used only when every one
    of its questions is servable, and two sets that differ only in their numbers (the same
    template) are not both used in one form. `taken` holds question ids already in the form.
    """
    groups: dict[str, list[QuestionVersion]] = {}
    for vid, qid in _eligible_rows(db, settings, Selection(section=section, exam=exam)):
        if qid in taken:
            continue
        qv = db.get(QuestionVersion, vid)
        if qv is not None and qv.content.get("set_id"):
            groups.setdefault(str(qv.content["set_id"]), []).append(qv)
    complete = [sorted(g, key=lambda v: int(v.content.get("set_position", 0)))
                for g in groups.values()
                if len(g) == int(g[0].content.get("set_size", len(g))) == len(g)]
    rng.shuffle(complete)
    chosen: list[list[QuestionVersion]] = []
    templates: set[str] = set()
    for group in complete:
        if len(chosen) == count:
            break
        template = _signature(group[0])
        if template in templates:
            continue
        templates.add(template)
        chosen.append(group)
        taken.update(v.question_id for v in group)
    return chosen


def _signature(qv: QuestionVersion) -> str:
    """Stem plus passage with numbers masked: generated clones differ only by their numbers."""
    text = f'{qv.content.get("stimulus", "")} {qv.content.get("stem", "")}'
    return re.sub(r"\d+", "#", text)[:160]


def pick_for_practice(db: Session, settings: Settings, sel: Selection, count: int,
                      already_seen: set[UUID], rng: random.Random) -> list[QuestionVersion]:
    """Random questions, never two near-clones (same stem apart from numbers).

    Order of preference: in the difficulty band and unseen, in the band and seen, then outside
    the band (unseen first). With no band, unseen first.
    """
    lo, hi = sel.difficulty_min or 1, sel.difficulty_max or 7
    groups: list[list[UUID]] = [[], [], [], []]
    for vid, _qid, difficulty, _skill in _eligible(db, settings, sel):
        outside = not lo <= difficulty <= hi
        groups[2 * outside + (vid in already_seen)].append(vid)
    ordered: list[UUID] = []
    for group in groups:
        rng.shuffle(group)
        ordered += group
    chosen: list[QuestionVersion] = []
    signatures: set[str] = set()
    for vid in ordered:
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


def difficulties(db: Session, version_ids: Iterable[UUID]) -> dict[UUID, int]:
    """Difficulty (1-7) of each question version (Rasikh WS9 mastery weighting)."""
    ids = list(set(version_ids))
    if not ids:
        return {}
    rows = db.execute(select(QuestionVersion.id, QuestionVersion.difficulty)
                      .where(QuestionVersion.id.in_(ids))).all()
    return {vid: int(d) for vid, d in rows}


def public_view(qv: QuestionVersion) -> dict[str, Any]:
    """What the student sees while answering."""
    shown = {k: qv.content[k] for k in SHOWN_FIELDS if k in qv.content}
    if blanks := qv.content.get("blanks"):  # text completion: options per blank, never the key
        shown["blanks"] = [{"label": b.get("label"), "options": b.get("options", [])}
                           for b in blanks]
    out = {"question_id": qv.question_id, "answer_type": qv.answer_type,
           "unreviewed": is_unreviewed(qv), **shown}
    # The section lives on the question row; views built without it (tests, previews) omit it.
    section = getattr(getattr(qv, "question", None), "section", None)
    if section and "section" not in out:
        out["section"] = section
    return out


def answer_shape(qv: QuestionVersion) -> tuple[int, int]:
    """(number of options, number of parts) an entry for this question must fit."""
    content = qv.content
    options = len(content.get("options") or [])
    if blanks := content.get("blanks"):
        return max(len(b.get("options", [])) for b in blanks), len(blanks)
    if statements := content.get("statements"):
        return 2, len(statements)
    if columns := content.get("columns"):
        return options, len(columns)
    return options or 4, 1


def answer_key(qv: QuestionVersion) -> str:
    return str(qv.content["correct_answer"])


def accepted_answers(qv: QuestionVersion) -> list[str]:
    return [str(a) for a in qv.content.get("accepted_answers") or [qv.content["correct_answer"]]]


def feedback_view(qv: QuestionVersion) -> dict[str, Any]:
    """Shown only after the answer is saved."""
    out = {"correct_answer": answer_key(qv), "explanation": qv.content.get("explanation"),
           "distractor_rationales": qv.content.get("distractor_rationales")}
    if steps := stored_list(qv, "solution_steps", 12):
        out["solution_steps"] = list(steps)
    return out


def stored_list(qv: QuestionVersion, field: str, limit: int) -> tuple[str, ...]:
    """A list of short strings from an item (hints, solution steps); anything else is ignored."""
    raw = qv.content.get(field)
    if not isinstance(raw, list):
        return ()
    return tuple(x.strip() for x in raw[:limit] if isinstance(x, str) and x.strip())


def skill_and_domain(db: Session, qv: QuestionVersion) -> tuple[str, str]:
    q = db.get(Question, qv.question_id)
    return (q.skill_id, q.domain) if q else ("unknown", "unknown")


def skills_of(db: Session, version_ids: list[UUID]) -> dict[UUID, str]:
    """Skill id of each question version."""
    if not version_ids:
        return {}
    rows = db.execute(
        select(QuestionVersion.id, Question.skill_id)
        .join(Question, Question.id == QuestionVersion.question_id)
        .where(QuestionVersion.id.in_(version_ids))).all()
    return {vid: skill for vid, skill in rows}


LETTERS = ("A", "B", "C", "D")


def trap_codes(qv: QuestionVersion) -> dict[str, str]:
    """Wrong option letter -> trap code, from the item version (server side only).

    Empty unless the item is multiple choice and every wrong option carries a code, so a caller
    never has to handle a half-tagged item.
    """
    raw = qv.content.get("distractor_traps")
    key = qv.content.get("correct_answer")
    if qv.answer_type != "multiple_choice" or not isinstance(raw, dict) or key not in LETTERS:
        return {}
    wrong = [x for x in LETTERS if x != key]
    if not all(isinstance(raw.get(x), str) and raw[x] for x in wrong):
        return {}
    return {x: str(raw[x]) for x in wrong}


def pick_trap_item(db: Session, settings: Settings, allowed: set[str],
                   already_seen: set[UUID], rng: random.Random) -> QuestionVersion | None:
    """A servable item whose wrong options all carry trap codes from `allowed`; unseen first."""
    unseen: list[QuestionVersion] = []
    seen: list[QuestionVersion] = []
    for vid, _qid in _eligible_rows(db, settings, Selection()):
        qv = db.get(QuestionVersion, vid)
        if qv is None:
            continue
        codes = trap_codes(qv)
        if codes and set(codes.values()) <= allowed:
            (seen if vid in already_seen else unseen).append(qv)
    pool = unseen or seen
    return rng.choice(pool) if pool else None


def section_of(db: Session, qv: QuestionVersion) -> str:
    q = db.get(Question, qv.question_id)
    return q.section if q else "unknown"
