"""Load content/sat/items/*.json into question_bank tables.

Usage (from backend/): uv run python -m app.modules.question_bank.importer [items_dir]

Idempotent. A version that is still draft is refreshed if its content changed; a version that is
approved, published or retired is never touched (invariant 4): if the file now differs, the import
fails and the author must bump `version`.
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import make_engine, session_scope
from app.modules.curriculum import exams
from app.modules.question_bank.models import Question, QuestionVersion

DEFAULT_DIR = exams.content_dir("sat") / "items"
FROZEN = ("approved", "published", "retired")
# Columns kept outside `content` so they can be queried and constrained.
ROW_KEYS = {
    "question_id", "version", "status", "tier", "provenance", "answer_type",
    "section", "domain", "skill_id", "difficulty_initial", "created_at", "updated_at",
}


# The language an item is written in (Rasikh WS1). It lives in the version's content, so it is
# hashed and frozen with the version like the rest of the item (invariant 4).
ITEM_LANGS = ("en", "ar")


class ImmutableVersionError(RuntimeError):
    pass


def content_of(item: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in sorted(item.items()) if k not in ROW_KEYS}


def hash_of(content: dict[str, Any]) -> str:
    blob = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def import_items(session: Session, items: list[dict[str, Any]],
                 exam: str = exams.DEFAULT_EXAM) -> dict[str, int]:
    stats = {"new": 0, "updated": 0, "unchanged": 0}
    for item in items:
        qid, version = item["question_id"], int(item["version"])
        session.execute(
            insert(Question)
            .values(
                id=qid, exam_code=exam, section=item["section"], domain=item["domain"],
                skill_id=item["skill_id"]
            )
            .on_conflict_do_update(  # a new version may re-file the question under another skill
                index_elements=[Question.id],
                set_={"section": item["section"], "domain": item["domain"],
                      "skill_id": item["skill_id"]},
            )
        )
        if item.get("lang", "en") not in ITEM_LANGS:
            raise ValueError(f"{qid} v{version}: lang must be one of {ITEM_LANGS}")
        content = content_of(item)
        digest = hash_of(content)
        basis = item.get("validation_results", {}).get("difficulty_basis") or "author"
        existing = session.scalar(
            select(QuestionVersion).where(
                QuestionVersion.question_id == qid, QuestionVersion.version == version
            )
        )
        if existing is None:
            session.add(
                QuestionVersion(
                    question_id=qid, version=version, status=item.get("status", "draft"),
                    tier=item.get("tier", "sample"), provenance=item["provenance"],
                    answer_type=item["answer_type"],
                    difficulty=item["difficulty_initial"], difficulty_basis=basis,
                    content=content, content_hash=digest,
                )
            )
            stats["new"] += 1
        elif existing.content_hash == digest:
            stats["unchanged"] += 1
        elif existing.status in FROZEN:
            raise ImmutableVersionError(f"{qid} v{version} is {existing.status}; bump its version")
        else:
            existing.content, existing.content_hash = content, digest
            existing.difficulty, existing.difficulty_basis = item["difficulty_initial"], basis
            stats["updated"] += 1
    session.flush()
    return stats


def load_dir(items_dir: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for path in sorted(items_dir.glob("*.json")):
        items.extend(json.loads(path.read_text())["items"])
    return items


def main(argv: list[str]) -> None:
    """Usage: importer.py [exam_id | items_dir]. An exam id (sat, gre, gmat) loads its folder."""
    arg = argv[1] if len(argv) > 1 else exams.DEFAULT_EXAM
    try:
        exam, items_dir = exams.get(arg).id, exams.content_dir(arg) / "items"
    except exams.UnknownExam:
        exam, items_dir = exams.DEFAULT_EXAM, Path(arg)
    with session_scope(make_engine()) as session:
        print(import_items(session, load_dir(items_dir), exam))  # noqa: T201


if __name__ == "__main__":
    main(sys.argv)
