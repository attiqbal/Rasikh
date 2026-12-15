"""A pupil's personal data: export (PDPPL Art. 17 copy on request) and erase (consent
withdrawn, pupil left, retention ended), across every table registered with
`contracts.privacy.register_personal_data`.

Export: the pupil's row, each registered table's rows (its `export_fn`, else every row where
its column holds the pupil), then every row that points at those rows by foreign key (answers
under a sitting, events under a plan), so a child table never needs registering on its own.
Secret-looking columns are left out.

Erase: registered tables in reverse registration order (`keep_on_erase` ones are kept), each by
its `erase_fn`, else by deleting its rows after first deleting the rows that point at them
(foreign keys without ON DELETE). The caller then deletes the pupil's sign-in account, which
cascades to the pupil row. Every run is logged in `privacy_jobs` with counts only.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Table, delete, select
from sqlalchemy.orm import Session

from app.db import Base
from app.modules.contracts.privacy import PersonalData, registered
from app.modules.privacy.models import PrivacyJob

PUPILS = "schools_pupils"
SECRET_HINTS = ("password", "secret", "token", "hash", "nonce", "code_verifier")
MAX_ROWS = 100_000


class EraseError(RuntimeError):
    pass


def _tables() -> dict[str, Table]:
    import app.models  # noqa: F401  (every table registered)

    return dict(Base.metadata.tables)


def _plain(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (uuid.UUID, Decimal)):
        return str(value)
    if isinstance(value, bytes):
        return value.hex()
    return value


def _row(table: Table, row: Any) -> dict[str, Any]:
    return {c.name: _plain(row._mapping[c]) for c in table.columns
            if not any(h in c.name for h in SECRET_HINTS)}


def _subject(db: Session, pupil_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID, Any]:
    pupils = _tables()[PUPILS]
    row = db.execute(select(pupils).where(pupils.c.id == pupil_id)).first()
    if row is None:
        raise EraseError("no such pupil")
    return row._mapping[pupils.c.user_id], row._mapping[pupils.c.organisation_id], row


def _key(entry: PersonalData, pupil_id: uuid.UUID, user_id: uuid.UUID) -> uuid.UUID:
    return user_id if entry.keyed_by == "user" else pupil_id


def _children(parent: Table, tables: dict[str, Table]) -> list[tuple[Table, str, str, str]]:
    """(child, child column, parent column, ondelete) for every FK pointing at `parent`."""
    out = []
    for t in tables.values():
        for col in t.columns:
            for fk in col.foreign_keys:
                if fk.column.table.name == parent.name and t.name != parent.name:
                    out.append((t, col.name, fk.column.name, (fk.ondelete or "").upper()))
    return sorted(out, key=lambda x: (x[0].name, x[1]))


def export_pupil(db: Session, pupil_id: uuid.UUID) -> dict[str, list[dict[str, Any]]]:
    tables = _tables()
    user_id, _, pupil_row = _subject(db, pupil_id)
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
            raise EraseError("export too large")
        return fresh

    def walk(table: Table, rows: list[Any]) -> None:
        for child, col, parent_col, _ in _children(table, tables):
            if child.name in (PUPILS, "identity_users"):
                continue
            keys = list({r._mapping[table.c[parent_col]] for r in rows})
            for i in range(0, len(keys), 500):
                got = db.execute(select(child).where(child.c[col].in_(keys[i:i + 500]))).all()
                fresh = add(child, list(got))
                if fresh:
                    walk(child, fresh)

    add(tables[PUPILS], [pupil_row])
    custom: dict[str, list[dict[str, Any]]] = {}
    for entry in registered():
        key = _key(entry, pupil_id, user_id)
        if entry.export_fn is not None:
            custom[entry.table] = [{k: _plain(v) for k, v in r.items()}
                                   for r in entry.export_fn(db, key)]
            continue
        table = tables.get(entry.table)
        if table is None:
            continue
        rows = list(db.execute(select(table).where(table.c[entry.pupil_column] == key)).all())
        walk(table, add(table, rows))
    out = {name: list(rows.values()) for name, rows in found.items()}
    out.update(custom)
    return dict(sorted(out.items()))


def _delete_tree(db: Session, table: Table, column: str, values: list[Any],
                 tables: dict[str, Table], counts: dict[str, int], depth: int = 0) -> None:
    if not values or depth > 12:
        return
    for child, col, parent_col, ondelete in _children(table, tables):
        if ondelete in ("CASCADE", "SET NULL") or child.name in (PUPILS, "identity_users"):
            continue
        keys = [r[0] for r in db.execute(select(table.c[parent_col]).where(
            table.c[column].in_(values))).all()]
        if keys:
            _delete_tree(db, child, col, keys, tables, counts, depth + 1)
    r = db.execute(delete(table).where(table.c[column].in_(values)))
    n = int(getattr(r, "rowcount", 0) or 0)
    if n:
        counts[table.name] = counts.get(table.name, 0) + n


def erase_pupil_data(db: Session, pupil_id: uuid.UUID, *, reason: str,
                     requested_by: uuid.UUID | None = None) -> dict[str, int]:
    """Erase everything registered about the pupil, ready for the account to be deleted.
    Runs in the caller's transaction; logs the job with counts only."""
    tables = _tables()
    user_id, org_id, _ = _subject(db, pupil_id)
    counts: dict[str, int] = {}
    for entry in reversed(registered()):
        if entry.keep_on_erase:
            continue
        key = _key(entry, pupil_id, user_id)
        if entry.erase_fn is not None:
            n = entry.erase_fn(db, key)
            if n:
                counts[entry.table] = counts.get(entry.table, 0) + n
            continue
        table = tables.get(entry.table)
        if table is not None:
            _delete_tree(db, table, entry.pupil_column, [key], tables, counts)
    db.add(PrivacyJob(kind="erase", subject_kind="pupil", subject_id=pupil_id,
                      organisation_id=org_id, requested_by=requested_by, reason=reason[:40],
                      status="done", counts=counts))
    db.flush()
    return counts


def log_export(db: Session, pupil_id: uuid.UUID, organisation_id: uuid.UUID | None,
               requested_by: uuid.UUID, reason: str, data: dict[str, list[Any]]) -> None:
    db.add(PrivacyJob(kind="export", subject_kind="pupil", subject_id=pupil_id,
                      organisation_id=organisation_id, requested_by=requested_by,
                      reason=reason[:40], status="done",
                      counts={k: len(v) for k, v in data.items()}))
    db.flush()
