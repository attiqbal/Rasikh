"""The adapter interface is B0's `contracts.meetings` (one definition for every stream). This
file adds what the B8 adapters need on top of it:

- `ProviderError`: a `MeetingError` that also carries the provider, the operation and the HTTP
  status; never a token, a body or a person's data
- `ParticipantRecord`: an `AttendanceRecord` that also carries the participant's display name
  and email as the provider reports them. They are used once, to match the class roster, and
  are not stored for matched pupils (reconcile.py)
- `HostLookup`: how an adapter learns the provider account a teacher hosts from
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass

from app.modules.contracts.meetings import (
    AttendanceRecord,
    Capability,
    JoinInfo,
    JoinRole,
    ManualLinkProvider,
    MeetingArtifact,
    MeetingError,
    MeetingProvider,
    MeetingSession,
    SessionSpec,
)

__all__ = [
    "AttendanceRecord", "Capability", "HostLookup", "JoinInfo", "JoinRole", "KEYS",
    "ManualLinkProvider", "MeetingArtifact", "MeetingError", "MeetingProvider", "MeetingSession",
    "ParticipantRecord", "ProviderError", "SessionSpec",
]

KEYS = ("zoom", "teams", "meet", "manual")
API_CAPABILITIES = frozenset({Capability.CREATE, Capability.UPDATE, Capability.CANCEL,
                              Capability.ARTIFACTS, Capability.ATTENDANCE})

# The hosting teacher's Rasikh id -> their account at the provider (an email or provider id).
HostLookup = Callable[[uuid.UUID | None], str]


class ProviderError(MeetingError):
    def __init__(self, provider: str, operation: str, status: int | None = None) -> None:
        self.provider = provider
        self.operation = operation
        self.status = status
        super().__init__(f"{provider} {operation} failed"
                         + (f" (HTTP {status})" if status is not None else ""))


@dataclass(frozen=True)
class ParticipantRecord(AttendanceRecord):
    display_name: str = ""
    email: str | None = None
