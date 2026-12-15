"""contracts.meetings: one adapter shape for any meeting provider (D6: Zoom, Microsoft Teams,
Google Meet via their APIs, plus a manual link). B8 implements the API adapters and stores the
connections; B0 ships the manual-link provider so live lessons work from day one.

Providers report what they can do (`capabilities`); callers check before asking for artifacts
or attendance. Attendance from a provider is a hint for the teacher to confirm, never a mark on
its own. Recordings are off unless the school's settings allow them (B8 owns those settings).
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class Capability(StrEnum):
    CREATE = "create"  # the provider creates the meeting (else the teacher pastes a link)
    UPDATE = "update"
    CANCEL = "cancel"
    ARTIFACTS = "artifacts"  # recordings, transcripts, chat
    ATTENDANCE = "attendance"


class JoinRole(StrEnum):
    HOST = "host"
    PARTICIPANT = "participant"


@dataclass(frozen=True)
class SessionSpec:
    title: str  # no pupil names
    starts_at: datetime
    ends_at: datetime
    organisation_id: uuid.UUID
    class_id: uuid.UUID | None = None
    host_user_id: uuid.UUID | None = None
    join_url: str | None = None  # the manual provider takes the teacher's link here
    lobby: bool = True  # participants wait until admitted
    allow_recording: bool = False


@dataclass(frozen=True)
class MeetingSession:
    provider: str  # "manual", "zoom", "teams", "meet"
    external_id: str
    join_url: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class JoinInfo:
    url: str
    passcode: str | None = None
    dial_in: str | None = None


@dataclass(frozen=True)
class MeetingArtifact:
    kind: str  # "recording", "transcript", "chat"
    external_id: str
    available_until: datetime | None = None


@dataclass(frozen=True)
class AttendanceRecord:
    external_participant_id: str  # the provider's id; B8 maps it to a person
    joined_at: datetime
    left_at: datetime | None
    seconds: int


class MeetingError(RuntimeError):
    """The provider refused or failed; the message is safe to log (no tokens, no names)."""


class MeetingProvider(Protocol):
    key: str
    capabilities: frozenset[Capability]

    def create_session(self, spec: SessionSpec) -> MeetingSession: ...

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession: ...

    def cancel_session(self, external_id: str) -> None: ...

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo: ...

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]: ...

    def get_attendance(self, external_id: str) -> Sequence[AttendanceRecord]: ...


ALLOWED_LINK_HOSTS = ("zoom.us", "teams.microsoft.com", "teams.live.com", "meet.google.com",
                      "webex.com")


def _check_link(url: str) -> str:
    from urllib.parse import urlsplit

    parts = urlsplit(url.strip())
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not any(host == h or host.endswith("." + h)
                                          for h in ALLOWED_LINK_HOSTS):
        raise MeetingError("a meeting link must be an https link from a known meeting provider")
    return url.strip()


@dataclass
class ManualLinkProvider:
    """The teacher pastes a link from any known provider. Nothing is created remotely; the link
    itself is the external id."""

    key: str = "manual"
    capabilities: frozenset[Capability] = field(
        default_factory=lambda: frozenset({Capability.UPDATE, Capability.CANCEL}))

    def create_session(self, spec: SessionSpec) -> MeetingSession:
        if not spec.join_url:
            raise MeetingError("a manual meeting needs a link")
        url = _check_link(spec.join_url)
        return MeetingSession("manual", url, url, spec.starts_at, spec.ends_at)

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession:
        return self.create_session(spec)

    def cancel_session(self, external_id: str) -> None:
        return None

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo:
        return JoinInfo(url=_check_link(external_id))

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]:
        return ()

    def get_attendance(self, external_id: str) -> Sequence[AttendanceRecord]:
        return ()


_PROVIDERS: dict[str, MeetingProvider] = {"manual": ManualLinkProvider()}


def register_provider(provider: MeetingProvider) -> None:
    """B8 registers its adapters (built with the school's connection) here or per request."""
    _PROVIDERS[provider.key] = provider


def provider(key: str) -> MeetingProvider:
    try:
        return _PROVIDERS[key]
    except KeyError:
        raise MeetingError(f"no meeting provider {key!r}") from None


def providers() -> list[str]:
    return sorted(_PROVIDERS)
