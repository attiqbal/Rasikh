"""contracts.privacy: making every table that holds a pupil's personal data part of PDPPL
export (right of access) and erase (consent withdrawn, pupil left, retention ended).

Each module registers its tables once, at import of its models module:

    register_personal_data("b3_submissions", "pupil_id")              # plain rows
    register_personal_data("b2_notes", "pupil_id", export_fn=..., erase_fn=...)  # custom

With no functions given, export selects the table's rows where `pupil_column` equals the pupil
(secret-looking columns left out) and erase deletes them. Give `erase_fn` when erasing must do
more than delete rows (files in the bucket, an anonymised aggregate to keep) and `export_fn`
when a row needs explaining or hiding (an answer key while a check is open).

`pupil_column` holds `schools_pupils.id`. Tables keyed by the pupil's sign-in account instead
(identity_users.id) say so with `keyed_by="user"`.

A test (tests/test_privacy_registry.py) fails if a table has a pupil column and is neither
registered nor listed in `EXEMPT` with a reason, so a new stream cannot forget.
Erase runs before the pupil row is deleted, in the same transaction, in registration order
reversed (children before parents when a module registers parents first).
"""

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

ExportFn = Callable[["Session", uuid.UUID], Sequence[dict[str, Any]]]
EraseFn = Callable[["Session", uuid.UUID], int]
Keyed = Literal["pupil", "user"]


@dataclass(frozen=True)
class PersonalData:
    table: str
    pupil_column: str
    export_fn: ExportFn | None
    erase_fn: EraseFn | None
    keyed_by: Keyed
    keep_on_erase: str | None  # why rows are kept (e.g. consent evidence); None = erased


_REGISTRY: dict[str, PersonalData] = {}


def register_personal_data(table: str, pupil_column: str, export_fn: ExportFn | None = None,
                           erase_fn: EraseFn | None = None, *, keyed_by: Keyed = "pupil",
                           keep_on_erase: str | None = None) -> PersonalData:
    """Idempotent for the same arguments; a different registration of the same table raises."""
    entry = PersonalData(table, pupil_column, export_fn, erase_fn, keyed_by, keep_on_erase)
    old = _REGISTRY.get(table)
    if old is not None and old != entry:
        raise ValueError(f"{table} is already registered differently")
    _REGISTRY[table] = entry
    return entry


def registered() -> list[PersonalData]:
    return list(_REGISTRY.values())


def entry_for(table: str) -> PersonalData | None:
    return _REGISTRY.get(table)
