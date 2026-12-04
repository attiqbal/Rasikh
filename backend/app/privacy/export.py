"""A copy of everything Examutor holds about a student or an account, as plain JSON.

Privacy policy section 10 promises "a copy in a portable format". The copy is built from the
database schema, not from a hand-written list: it starts at the student's row and follows every
foreign key that points at it, then every key that points at those rows, and so on. A table
added later is therefore part of the export without anyone remembering to add it (a test checks
that every table holding a `student_profile_id` is reached).

Left out on purpose: password and token hashes (secrets, not the person's data), and anything
that is not theirs (question content and answer keys live in tables this walk never enters,
because they do not point at the student).
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Table, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers every module's tables)
from app.db import Base

FORMAT = "examutor-data-export-v1"
STUDENTS = "identity_student_profiles"
USERS = "identity_users"
# Never exported: secrets, and bookkeeping that is about the request, not the person.
SECRET_COLUMNS = ("password_hash", "token_hash", "csrf_hash", "request_hash", "state_hash",
                  "code_verifier", "nonce")
SKIP_TABLES = {"core_idempotency_keys", "identity_sessions", "identity_email_tokens",
               "identity_login_states"}
# Rows of an account that are about its students are exported with the student, not twice.
ACCOUNT_TABLES = ("identity_consent_records", "identity_external_logins", "billing_orders",
                  "billing_redemptions")
MAX_ROWS = 200_000


def _plain(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (UUID, Decimal)):
        return str(value)
    if isinstance(value, bytes):
        return value.hex()
    return value


def _row(table: Table, row: Any) -> dict[str, Any]:
    return {c.name: _plain(row._mapping[c]) for c in table.columns
            if c.name not in SECRET_COLUMNS}


def _tables() -> dict[str, Table]:
    return dict(Base.metadata.tables)


def _children(parent: Table) -> list[tuple[Table, str, str]]:
    """(child table, child column, parent column) for every foreign key that points at
    `parent`, in a stable order."""
    out = []
    for table in _tables().values():
        if table.name in SKIP_TABLES or table.name == parent.name:
            continue
        for col in table.columns:
            for fk in col.foreign_keys:
                if fk.column.table.name == parent.name:
                    out.append((table, col.name, fk.column.name))
    return sorted(out, key=lambda x: (x[0].name, x[1]))


def student_data(db: Session, profile_id: UUID) -> dict[str, list[dict[str, Any]]]:
    """Every row that belongs to one student, by table name."""
    tables = _tables()
    found: dict[str, dict[Any, dict[str, Any]]] = {}
    total = 0

    def add(table: Table, rows: list[Any]) -> list[Any]:
        nonlocal total
        bucket = found.setdefault(table.name, {})
        fresh = []
        for r in rows:
            key = tuple(r._mapping[c] for c in table.primary_key.columns)
            if key not in bucket:
                bucket[key] = _row(table, r)
                fresh.append(r)
                total += 1
        if total > MAX_ROWS:
            raise RuntimeError("export too large")
        return fresh

    def walk(table: Table, rows: list[Any]) -> None:
        for child, col, parent_col in _children(table):
            if child.name in (STUDENTS, USERS):
                continue
            keys = list({r._mapping[table.c[parent_col]] for r in rows})
            for i in range(0, len(keys), 500):
                got = db.execute(select(child).where(child.c[col].in_(keys[i:i + 500]))).all()
                fresh = add(child, list(got))
                if fresh:
                    walk(child, fresh)

    students = tables[STUDENTS]
    start = db.execute(select(students).where(students.c.id == profile_id)).all()
    walk(students, add(students, list(start)))
    # History tables keep the student's id without a foreign key (they outlive the profile).
    for table in tables.values():
        col = table.c.get("student_profile_id")
        if col is not None and not col.foreign_keys and table.name not in SKIP_TABLES:
            add(table, list(db.execute(select(table).where(col == profile_id)).all()))
    data = {name: list(rows.values()) for name, rows in sorted(found.items())}
    hide_open_work(data)
    return data


def hide_open_work(data: dict[str, list[dict[str, Any]]]) -> None:
    """Answer keys and marks stay on the server until a piece of work is finished (invariant 1),
    so a copy asked for in the middle of a mock or a quiz shows the answers given but not what
    was right. Once the work is finished the same export shows everything."""
    live = {a["id"] for a in data.get("assessment_exam_attempts", []) if not a["submitted_at"]}
    live_modules = set()
    for m in data.get("assessment_module_attempts", []):
        if m["exam_attempt_id"] in live:
            live_modules.add(m["id"])
            m["routing_inputs"] = None
    for r in data.get("assessment_responses", []):
        if r["module_attempt_id"] in live_modules:
            r["is_correct"] = None
    for q in data.get("learn_deck_quizzes", []):
        if not q["finished_at"]:
            q["questions"] = None
    for t in data.get("learn_trap_rounds", []):
        if not t["guessed_at"]:
            t["menus"] = None


def summary(data: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """A short, plain-English reading of one student's data, put at the top of the file so that
    a person does not have to understand table names. The full tables follow it."""
    profile = (data.get(STUDENTS) or [{}])[0]
    consents: dict[str, dict[str, Any]] = {}
    for c in sorted(data.get("identity_consent_records", []), key=lambda r: r["seq"]):
        consents[c["kind"]] = {"on": c["granted"], "since": c["recorded_at"],
                               "document_version": c["document_version"], "how": c["method"]}
    mocks = data.get("assessment_exam_attempts", [])
    return {
        "who": {"nickname": profile.get("nickname"), "age_group": profile.get("age_band"),
                "practice_timing": profile.get("timing_profile"),
                "profile_created": profile.get("created_at")},
        "courses": sorted(e["exam_code"] for e in data.get("identity_enrolments", [])),
        "consents_now": consents,
        "counts": {
            "answers_given": len(data.get("assessment_responses", [])),
            "mock_exams_started": len(mocks),
            "mock_exams_finished": sum(1 for m in mocks if m.get("submitted_at")),
            "tutor_conversations": len(data.get("ai_gateway_interactions", [])),
            "packages": len(data.get("billing_grants", [])),
        },
        "note": "These are counts and the latest consent choices. Everything behind them is in "
                "the tables below.",
    }


def student_export(db: Session, profile_id: UUID) -> dict[str, Any]:
    data = student_data(db, profile_id)
    return {"format": FORMAT, "exported_at": datetime.now(UTC).isoformat(),
            "about": ABOUT, "summary": summary(data), "tables": data}


def account_export(db: Session, user_id: UUID, profile_ids: list[UUID]) -> dict[str, Any]:
    """The account holder's own record, plus every student they look after."""
    tables = _tables()
    users = tables[USERS]
    account: dict[str, list[dict[str, Any]]] = {
        USERS: [_row(users, r) for r in db.execute(select(users).where(users.c.id == user_id))]}
    for name in ACCOUNT_TABLES:
        table = tables[name]
        col = table.c.get("user_id")
        if col is None:
            col = table.c["guardian_user_id"]
        account[name] = [_row(table, r) for r in db.execute(select(table).where(col == user_id))]
    people = [student_data(db, pid) for pid in profile_ids]
    mine = account.get(USERS, [{}])[0] if account.get(USERS) else {}
    return {"format": FORMAT, "exported_at": datetime.now(UTC).isoformat(), "about": ABOUT,
            "summary": {"account": {"email": mine.get("email"), "role": mine.get("role"),
                                    "created": mine.get("created_at")},
                        "students": [summary(d) for d in people]},
            "account": account,
            "students": [{"tables": d} for d in people]}


ABOUT = ("This file is a copy of the personal data Examutor holds. Each list is one kind of "
         "record, named after where it is stored: for example identity_student_profiles is the "
         "student's profile, assessment_* are practice sets, mock exams and answers, learn_* are "
         "lesson, video and flashcard progress, study_planner_* is the study plan, billing_* are "
         "packages and payments, ai_gateway_interactions are tutor conversations and "
         "identity_consent_records is the consent history. Passwords and sign-in tokens are not "
         "included. Questions about this file: see the privacy policy on the Examutor website.")
