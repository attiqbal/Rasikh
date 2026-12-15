"""Microsoft Teams adapter: Microsoft Graph v1.0 online meetings, with an app registration in the
school's own Entra tenant (client credentials, plus an application access policy that lets the
app create meetings for the teachers' accounts).

Credential fields: `tenant_id`, `client_id`, `client_secret`. Host accounts are the teachers'
Entra object ids or user principal names. Lobby = everyone but the organiser waits. Teams receives
only the lesson title, its times and the host (DATA-4/DATA-12).
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

import httpx

from app.modules.meetings.credentials import Credential
from app.modules.meetings.http import (
    Api,
    TokenCache,
    default_client,
    iso_z,
    parse_time,
    token_request,
)
from app.modules.meetings.provider import (
    API_CAPABILITIES,
    AttendanceRecord,
    HostLookup,
    JoinInfo,
    JoinRole,
    MeetingArtifact,
    MeetingSession,
    ParticipantRecord,
    ProviderError,
    SessionSpec,
)

API = "https://graph.microsoft.com/v1.0"


def _split(external_id: str) -> tuple[str, str]:
    """Graph needs the organiser and the meeting id; the external id is `<host>|<meeting id>`."""
    host, _, mid = external_id.partition("|")
    if not host or not mid:
        raise ProviderError("teams", "id")
    return host, mid


class TeamsProvider:
    key = "teams"
    capabilities = API_CAPABILITIES

    def __init__(self, credential: Credential, hosts: HostLookup,
                 client: httpx.Client | None = None) -> None:
        self.client = client or default_client()
        self.hosts = hosts
        cred = credential

        def fetch() -> tuple[str, int]:
            return token_request(
                self.key, self.client,
                f"https://login.microsoftonline.com/{cred.get('tenant_id')}/oauth2/v2.0/token",
                data={"client_id": cred.get("client_id"),
                      "client_secret": cred.get("client_secret"),
                      "scope": "https://graph.microsoft.com/.default",
                      "grant_type": "client_credentials"})

        self.api = Api(self.key, API, self.client, TokenCache(fetch))

    @staticmethod
    def _body(spec: SessionSpec) -> dict[str, Any]:
        return {
            "subject": spec.title[:200],
            "startDateTime": iso_z(spec.starts_at),
            "endDateTime": iso_z(spec.ends_at),
            "lobbyBypassSettings": {"scope": "organizer" if spec.lobby else "organization",
                                    "isDialInBypassEnabled": False},
            "allowedPresenters": "organizer",
            "recordAutomatically": spec.allow_recording,
        }

    def _path(self, external_id: str, tail: str = "") -> str:
        host, mid = _split(external_id)
        return f"users/{host}/onlineMeetings/{mid}{tail}"

    def _session(self, host: str, body: Any, spec: SessionSpec,
                 operation: str) -> MeetingSession:
        if not body or "id" not in body or "joinWebUrl" not in body:
            raise ProviderError(self.key, operation)
        return MeetingSession(self.key, f"{host}|{body['id']}", body["joinWebUrl"],
                              spec.starts_at, spec.ends_at)

    def create_session(self, spec: SessionSpec) -> MeetingSession:
        host = self.hosts(spec.host_user_id)
        body = self.api.call("create", "POST", f"users/{host}/onlineMeetings",
                             json=self._body(spec))
        return self._session(host, body, spec, "create")

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession:
        host, _ = _split(external_id)
        body = self.api.call("update", "PATCH", self._path(external_id), json=self._body(spec))
        if body is None:
            body = self.api.call("update", "GET", self._path(external_id))
        return self._session(host, body, spec, "update")

    def cancel_session(self, external_id: str) -> None:
        self.api.call("cancel", "DELETE", self._path(external_id), ok_missing=True)

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo:
        body = self.api.call("join_info", "GET", self._path(external_id))
        if not body or "joinWebUrl" not in body:
            raise ProviderError(self.key, "join_info")
        audio = body.get("audioConferencing") or {}
        pin = (body.get("joinMeetingIdSettings") or {}).get("passcode")
        return JoinInfo(body["joinWebUrl"], pin, audio.get("tollNumber"))

    def _pages(self, operation: str, path: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        url: str | None = path
        for _ in range(50):
            if url is None:
                break
            body = self.api.call(operation, "GET", url, ok_missing=True) or {}
            out.extend(body.get("value") or [])
            url = body.get("@odata.nextLink")
        return out

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]:
        out = [MeetingArtifact("recording", str(r["id"]))
               for r in self._pages("artifacts", self._path(external_id, "/recordings"))
               if r.get("id")]
        out += [MeetingArtifact("transcript", str(r["id"]))
                for r in self._pages("artifacts", self._path(external_id, "/transcripts"))
                if r.get("id")]
        return out

    def get_attendance(self, external_id: str) -> Sequence[AttendanceRecord]:
        out: list[AttendanceRecord] = []
        for report in self._pages("attendance", self._path(external_id, "/attendanceReports")):
            rid = report.get("id")
            if not rid:
                continue
            tail = f"/attendanceReports/{rid}/attendanceRecords"
            for a in self._pages("attendance", self._path(external_id, tail)):
                intervals = a.get("attendanceIntervals") or []
                joined: datetime | None = parse_time(intervals[0].get("joinDateTime")) \
                    if intervals else None
                if joined is None:
                    continue
                ident = a.get("identity") or {}
                out.append(ParticipantRecord(
                    external_participant_id=str(a.get("id") or ident.get("id") or ""),
                    joined_at=joined, left_at=parse_time(intervals[-1].get("leaveDateTime")),
                    seconds=int(a.get("totalAttendanceInSeconds") or 0),
                    display_name=str(ident.get("displayName") or ""),
                    email=a.get("emailAddress") or None))
        return out
