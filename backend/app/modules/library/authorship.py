"""Staff authorship as personal data (PDPPL): a teacher's account export lists what they wrote,
and erasing the account removes their name from it while the school keeps the work.

Lessons and resources are the school's teaching material, so erase never deletes them: it
clears the author columns. A personal folder has no other owner, so it is archived first (it
then shows to nobody) and its owner cleared.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import CursorResult, Table, or_, select, update
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import register_personal_data


def register_authorship(table: Table, columns: Sequence[str], label: str,
                        archive_owned: str | None = None) -> None:
    """Register `table` keyed by the staff user in any of `columns`; export shows `label`.

    `archive_owned`: a column whose rows are private to that user (archived on erase)."""
    cols = [table.c[name] for name in columns]
    wanted = [c for c in (table.c.id, table.c.get(label), table.c.get("created_at"))
              if c is not None]

    def export(db: Session, user_id: uuid.UUID) -> Sequence[dict[str, Any]]:
        rows = db.execute(select(*wanted).where(or_(*(c == user_id for c in cols))))
        return [{k: (str(v) if isinstance(v, uuid.UUID | datetime) else v)
                 for k, v in r._mapping.items()} for r in rows]

    def erase(db: Session, user_id: uuid.UUID) -> int:
        n = 0
        if archive_owned is not None and "archived_at" in table.c:
            db.execute(update(table).where(table.c[archive_owned] == user_id,
                                           table.c.archived_at.is_(None))
                       .values(archived_at=datetime.now(UTC)))
        for c in cols:
            res = db.execute(update(table).where(c == user_id).values({c.name: None}))
            n += cast(CursorResult[Any], res).rowcount
        return n

    register_personal_data(table.name, columns[0], export, erase, keyed_by="user")
