"""What the fluency module needs from other modules, as interfaces.

`Directory` is the learning loop's (WS3 schools implements it). `Guardians` and `PupilConsent`
come from WS3's parent links and under-13 consent records (PR 18): a pupil's readings are kept
only once the school has real pupils switched on and a parent has consented, and only a linked
parent may consent to recordings. `AudioStore` is the school's file storage; this module only
ever deletes from it.
"""

from typing import Protocol
from uuid import UUID

from app.modules.learning_loop.ports import Directory

__all__ = ["AudioStore", "Directory", "Guardians", "PupilConsent"]


class Guardians(Protocol):
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class PupilConsent(Protocol):
    def data_allowed(self, pupil_id: UUID) -> bool:
        """True once the school may hold this pupil's data (WS3: real pupils enabled and
        parental consent recorded, not withdrawn)."""
        ...


class AudioStore(Protocol):
    def delete(self, storage_ref: str) -> None: ...
