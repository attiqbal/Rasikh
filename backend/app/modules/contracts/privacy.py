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

Every table also needs a data classification (NCSA levels C0-C3) and a retention rule, given
once next to its model (DATA-6):

    classify("b3_submissions", Classification.C3, "pupil: erased with the pupil; else 2 years")

A test (tests/test_privacy_registry.py) fails if any table is unclassified, and if a table has
a pupil column and is neither registered nor listed in `EXEMPT` with a reason, so a new stream
cannot forget.
Erase runs before the pupil row is deleted, in the same transaction, in registration order
reversed (children before parents when a module registers parents first).
"""

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Literal, Protocol

from app.modules.contracts._binding import Slot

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


class Classification(StrEnum):
    """NCSA data classification (National Data Classification and Labelling Guidelines v1.0;
    NIA Policy v2). C4 (national secrets) never applies to Rasikh."""

    C0 = "C0"  # public: may be freely disclosed (published standards, public content)
    C1 = "C1"  # internal use (configuration, reference data, aggregated counts)
    C2 = "C2"  # sensitive: defined roles only (staff personal data, school operations)
    C3 = "C3"  # highly sensitive: a small defined set of users (children's data, special
    #            nature under PDPPL Art. 16, welfare and health notes, credentials)


@dataclass(frozen=True)
class TableClass:
    table: str
    level: Classification
    retention: str  # plain words: who erases it and when


_CLASSES: dict[str, TableClass] = {}


def classify(table: str, level: Classification, retention: str) -> TableClass:
    """Idempotent for the same arguments; a different classification of the same table raises."""
    if not retention.strip():
        raise ValueError("a retention rule is required")
    entry = TableClass(table, Classification(level), retention)
    old = _CLASSES.get(table)
    if old is not None and old != entry:
        raise ValueError(f"{table} is already classified differently")
    _CLASSES[table] = entry
    return entry


def classification_of(table: str) -> TableClass | None:
    return _CLASSES.get(table)


def classified() -> list[TableClass]:
    return list(_CLASSES.values())


# ---- who saw this child's data (the parent and pupil privacy view, B0 signature feature) ----
# Any screen or export that shows a member of staff (or anyone but the pupil and their linked
# parents) a pupil's personal data logs it once per view, with the pupils shown:
#
#     log_access(db, viewer_id=teacher, pupil_ids=[p.id for p in shown], what="b3.gradebook",
#                organisation_id=org)
#
# `what` is "<stream>.<screen or export>" in plain words the privacy view can translate. A list
# view of a whole class logs the class's pupils once. Repeated views of the same thing by the
# same person within an hour are folded into one entry by the implementation. Never pass names.


class AccessLog(Protocol):
    def log_access(self, db: "Session", *, viewer_id: uuid.UUID,
                   pupil_ids: Sequence[uuid.UUID], what: str,
                   organisation_id: uuid.UUID | None = None,
                   object_id: uuid.UUID | None = None) -> None: ...


ACCESS_LOG: Slot[AccessLog] = Slot("privacy_access_log",
                                   default="app.modules.privacy.access:DB_ACCESS_LOG")


def log_access(db: "Session", *, viewer_id: uuid.UUID, pupil_ids: Sequence[uuid.UUID],
               what: str, organisation_id: uuid.UUID | None = None,
               object_id: uuid.UUID | None = None) -> None:
    if pupil_ids:
        ACCESS_LOG.get().log_access(db, viewer_id=viewer_id, pupil_ids=pupil_ids, what=what,
                                    organisation_id=organisation_id, object_id=object_id)
