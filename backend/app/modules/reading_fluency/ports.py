"""What the fluency module needs from other modules, as interfaces.

`Directory` is the learning loop's (WS3 schools implements it). `Guardians` and `PupilConsent`
come from WS3's parent links and under-13 consent records (PR 18): a pupil's readings are kept
only once the school has real pupils switched on and a parent has consented, and only a linked
parent may consent to recordings. `AudioStore` is the school's file storage.
"""

from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.contracts.files import FileScope, file_store
from app.modules.learning_loop.ports import Directory, SchoolsDirectory
from app.modules.schools import models as schools_models
from app.modules.schools.service import Schools

__all__ = ["AudioStore", "Directory", "FileAudio", "Guardians", "PupilConsent", "SchoolsDirectory",
           "SchoolsGuardians", "SchoolsPupilConsent"]


class Guardians(Protocol):
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...

    def classes_of(self, pupil_id: UUID) -> list[UUID]: ...


class PupilConsent(Protocol):
    def data_allowed(self, pupil_id: UUID) -> bool:
        """True once the school may hold this pupil's data (WS3: real pupils enabled and
        parental consent recorded, not withdrawn)."""
        ...


class AudioStore(Protocol):
    def save(self, *, organisation_id: UUID, teacher_id: UUID, pupil_id: UUID,
             content_type: str, data: bytes, days: int) -> str: ...

    def delete(self, storage_ref: str) -> None: ...


class SchoolsGuardians:
    """`Guardians` over WS3's parent links (active links only, pupils who have not left)."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(p.id == pupil_id for p in self.schools.children_of(parent_id))

    def classes_of(self, pupil_id: UUID) -> list[UUID]:
        return [c.id for c in self.schools.classes_of_pupil(pupil_id)]


class SchoolsPupilConsent:
    """`PupilConsent` over WS3's pupil rows: generated (demo) pupils, and real pupils whose
    parent's consent is recorded and not withdrawn. Never a pupil who has left."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def data_allowed(self, pupil_id: UUID) -> bool:
        p = self.db.get(schools_models.Pupil, pupil_id)
        return p is not None and p.left_at is None and (
            p.generated or p.consent_status == "given")


class FileAudio:
    """`AudioStore` over the school file store. A reference is "<school>/<file>"."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, *, organisation_id: UUID, teacher_id: UUID, pupil_id: UUID,
             content_type: str, data: bytes, days: int) -> str:
        f = file_store(self.db).put(
            organisation_id=organisation_id, owner_id=teacher_id, filename="reading",
            content_type=content_type, data=data, scope=FileScope.PRIVATE,
            purpose="p5.reading", pupil_id=pupil_id, retention_days=days)
        return f"{organisation_id}/{f.id}"

    def link(self, storage_ref: str) -> str:
        org, file_id = storage_ref.split("/")
        return file_store(self.db).get_signed_url(UUID(file_id), organisation_id=UUID(org))

    def delete(self, storage_ref: str) -> None:
        org, file_id = storage_ref.split("/")
        file_store(self.db).delete(UUID(file_id), organisation_id=UUID(org), actor_id=None)
