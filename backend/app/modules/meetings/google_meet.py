"""Google Meet adapter: Meet REST API v2 with an OAuth client the school's Workspace admin
authorised once (refresh-token grant).

Credential fields: `client_id`, `client_secret`, `refresh_token`. A Meet space has no start time:
Rasikh keeps the schedule and shows the time; the space only carries who may enter. Lobby =
RESTRICTED access (anyone not invited knocks and the teacher admits them). Cancelling ends any
live conference and locks the space. Google receives no pupil data (DATA-4/DATA-12).
"""

from collections.abc import Sequence
from typing import Any

import httpx

from app.modules.meetings.credentials import Credential
from app.modules.meetings.http import Api, TokenCache, default_client, parse_time, token_request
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

API = "https://meet.googleapis.com/v2"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 (a URL, not a secret)


def _space(external_id: str) -> str:
    if not external_id.startswith("spaces/"):
        raise ProviderError("meet", "id")
    return external_id


class GoogleMeetProvider:
    key = "meet"
    capabilities = API_CAPABILITIES

    def __init__(self, credential: Credential, hosts: HostLookup,
                 client: httpx.Client | None = None) -> None:
        # The space belongs to the authorising Workspace account; `hosts` is kept for the same
        # constructor as the other adapters (the teacher is made co-host in Meet itself).
        self.client = client or default_client()
        self.hosts = hosts
        cred = credential

        def fetch() -> tuple[str, int]:
            return token_request(self.key, self.client, TOKEN_URL,
                                 data={"client_id": cred.get("client_id"),
                                       "client_secret": cred.get("client_secret"),
                                       "refresh_token": cred.get("refresh_token"),
                                       "grant_type": "refresh_token"})

        self.api = Api(self.key, API, self.client, TokenCache(fetch))

    @staticmethod
    def _config(spec: SessionSpec) -> dict[str, Any]:
        return {
            "accessType": "RESTRICTED" if spec.lobby else "TRUSTED",
            "entryPointAccess": "ALL",
            "artifactConfig": {"recordingConfig": {
                "autoRecordingGeneration": "ON" if spec.allow_recording else "OFF"}},
        }

    def _session(self, body: Any, spec: SessionSpec, operation: str) -> MeetingSession:
        if not body or "name" not in body or "meetingUri" not in body:
            raise ProviderError(self.key, operation)
        return MeetingSession(self.key, body["name"], body["meetingUri"], spec.starts_at,
                              spec.ends_at)

    def create_session(self, spec: SessionSpec) -> MeetingSession:
        body = self.api.call("create", "POST", "spaces", json={"config": self._config(spec)})
        return self._session(body, spec, "create")

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession:
        body = self.api.call("update", "PATCH", _space(external_id),
                             params={"updateMask": "config.accessType,config.artifactConfig"},
                             json={"config": self._config(spec)})
        return self._session(body, spec, "update")

    def cancel_session(self, external_id: str) -> None:
        space = _space(external_id)
        try:
            self.api.call("cancel", "POST", f"{space}:endActiveConference", json={},
                          ok_missing=True)
        except ProviderError as exc:
            if exc.status not in (400, 412):  # no live conference: nothing to end
                raise
        self.api.call("cancel", "PATCH", space, params={"updateMask": "config.accessType"},
                      json={"config": {"accessType": "RESTRICTED"}}, ok_missing=True)

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo:
        body = self.api.call("join_info", "GET", _space(external_id))
        if not body or "meetingUri" not in body:
            raise ProviderError(self.key, "join_info")
        return JoinInfo(body["meetingUri"])

    def _list(self, operation: str, path: str, key: str,
              params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        token = ""
        for _ in range(50):
            p = dict(params or {})
            if token:
                p["pageToken"] = token
            body = self.api.call(operation, "GET", path, params=p, ok_missing=True) or {}
            out.extend(body.get(key) or [])
            token = body.get("nextPageToken") or ""
            if not token:
                break
        return out

    def _records(self, operation: str, external_id: str) -> list[str]:
        recs = self._list(operation, "conferenceRecords", "conferenceRecords",
                          {"filter": f'space.name="{_space(external_id)}"'})
        return [r["name"] for r in recs if r.get("name")]

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]:
        out = []
        for rec in self._records("artifacts", external_id):
            for kind, coll in (("recording", "recordings"), ("transcript", "transcripts")):
                out += [MeetingArtifact(kind, str(r["name"]))
                        for r in self._list("artifacts", f"{rec}/{coll}", coll) if r.get("name")]
        return out

    def get_attendance(self, external_id: str) -> Sequence[AttendanceRecord]:
        out: list[AttendanceRecord] = []
        for rec in self._records("attendance", external_id):
            for p in self._list("attendance", f"{rec}/participants", "participants"):
                start = parse_time(p.get("earliestStartTime"))
                if start is None:
                    continue
                end = parse_time(p.get("latestEndTime"))
                who = (p.get("signedinUser") or p.get("anonymousUser") or p.get("phoneUser")
                       or {})
                out.append(ParticipantRecord(
                    external_participant_id=str(p.get("name") or ""), joined_at=start,
                    left_at=end, seconds=int((end - start).total_seconds()) if end else 0,
                    display_name=str(who.get("displayName") or ""), email=None))
        return out
