"""What the fluency module needs from other modules, as interfaces.

`Directory` is the learning loop's (WS3 schools implements it). `Guardians` and `PupilConsent`
come from WS3's parent links and under-13 consent records (PR 18): a pupil's readings are kept
only once the school has real pupils switched on and a parent has consented, and only a linked
parent may consent to recordings. `AudioStore` is the school's file storage; this module only
ever deletes from it.
"""

from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.learning_loop.ports import Directory, SchoolsDirectory
from app.modules.schools import models as schools_models
from app.modules.schools.service import Schools

__all__ = ["AudioStore", "Directory", "Guardians", "PupilConsent", "SchoolsDirectory",
           "SchoolsGuardians", "SchoolsPupilConsent"]


class Guardians(Protocol):
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class PupilConsent(Protocol):
    def data_allowed(self, pupil_id: UUID) -> bool:
        """True once the school may hold this pupil's data (WS3: real pupils enabled and
        parental consent recorded, not withdrawn)."""
        ...


class AudioStore(Protocol):
    def delete(self, storage_ref: str) -> None: ...


class SchoolsGuardians:
    """`Guardians` over WS3's parent links (active links only, pupils who have not left)."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(p.id == pupil_id for p in self.schools.children_of(parent_id))


class SchoolsPupilConsent:
    """`PupilConsent` over WS3's pupil rows, as safe as possible until WS3's consent records
    land on this branch: generated (demo) pupils only, never a pupil who has left. When WS3's
    under-13 consent table arrives, real pupils pass once the school has real pupils enabled
    and a parent's consent is recorded and not withdrawn."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def data_allowed(self, pupil_id: UUID) -> bool:
        p = self.db.get(schools_models.Pupil, pupil_id)
        return p is not None and p.left_at is None and p.generated
