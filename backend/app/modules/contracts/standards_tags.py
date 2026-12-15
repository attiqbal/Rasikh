"""contracts.standards_tags: tag any teaching object to curriculum standards.

Every lesson, resource, assignment, item and mark carries tags, so a teacher (and the learner
profile) can see everything about one standard in one place. Tags live in one shared table,
`standards_object_tags` (B0, r0013), keyed by (kind, object id); the owning module keeps its own
object and calls `tag_object` in the same transaction.

`kind` is "<stream>.<object>", e.g. "b2.lesson", "b2.resource", "b3.assignment", "b3.mark".
`standard_code` is `standards_standards.code` within that framework (e.g. "AR.G03.09.02"); an
unknown code is refused (UnknownStandard), so typos never create silent orphan tags.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

MAX_TAGS_PER_OBJECT = 40


@dataclass(frozen=True, order=True)
class StandardTag:
    framework_id: uuid.UUID
    standard_code: str


class UnknownStandard(ValueError):
    """A tag names a framework or standard code that does not exist."""


class TagStore(Protocol):
    def tag_object(self, kind: str, object_id: uuid.UUID, tags: Sequence[StandardTag], *,
                   organisation_id: uuid.UUID | None = None) -> None:
        """Replace the object's tags with `tags` (idempotent; an empty list clears them)."""
        ...

    def tags_for(self, kind: str, object_id: uuid.UUID) -> list[StandardTag]: ...

    def objects_tagged(self, kind: str, tag: StandardTag, *,
                       organisation_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        """Ids of objects of `kind` carrying `tag`, within one organisation when given."""
        ...


class TagStoreFactory(Protocol):
    def __call__(self, db: "Session") -> TagStore: ...


STORE: Slot[TagStoreFactory] = Slot(
    "standards_tags", default="app.modules.standards.object_tags:DbTagStore")


def tag_store(db: "Session") -> TagStore:
    return STORE.get()(db)


def tag_object(db: "Session", kind: str, object_id: uuid.UUID, tags: Sequence[StandardTag], *,
               organisation_id: uuid.UUID | None = None) -> None:
    tag_store(db).tag_object(kind, object_id, tags, organisation_id=organisation_id)
