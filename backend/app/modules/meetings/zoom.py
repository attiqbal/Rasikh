"""Zoom adapter: Meetings API v2 with a Server-to-Server OAuth app owned by the school.

Credential fields: `account_id`, `client_id`, `client_secret`. Host accounts are the teachers'
Zoom users (id or email). Pupils never need a Zoom account, and Zoom receives no pupil data:
only the lesson title, its times and the host (acceptance line DATA-4/DATA-12).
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

API = "https://api.zoom.us/v2"
TOKEN_URL = "https://zoom.us/oauth/token"  # noqa: S105 (a URL, not a secret)


def _minutes(start: datetime, end: datetime) -> int:
    return max(1, round((end - start).total_seconds() / 60))


class ZoomProvider:
    key = "zoom"
    capabilities = API_CAPABILITIES

    def __init__(self, credential: Credential, hosts: HostLookup,
                 client: httpx.Client | None = None) -> None:
        self.client = client or default_client()
        self.hosts = hosts
        cred = credential

        def fetch() -> tuple[str, int]:
            return token_request(self.key, self.client, TOKEN_URL,
                                 params={"grant_type": "account_credentials",
                                         "account_id": cred.get("account_id")},
                                 auth=(cred.get("client_id"), cred.get("client_secret")))

        self.api = Api(self.key, API, self.client, TokenCache(fetch))

    @staticmethod
    def _body(spec: SessionSpec) -> dict[str, Any]:
        return {
            "topic": spec.title[:200],
            "type": 2,  # scheduled
            "start_time": iso_z(spec.starts_at),
            "timezone": "UTC",
            "duration": _minutes(spec.starts_at, spec.ends_at),
            "settings": {
                "waiting_room": spec.lobby,
                "join_before_host": False,
                "mute_upon_entry": True,
                "auto_recording": "cloud" if spec.allow_recording else "none",
                "host_video": True,
                "participant_video": False,
            },
        }

    def _session(self, body: Any, spec: SessionSpec, operation: str) -> MeetingSession:
        if not body or "id" not in body or "join_url" not in body:
            raise ProviderError(self.key, operation)
        return MeetingSession(self.key, str(body["id"]), body["join_url"], spec.starts_at,
                              spec.ends_at)

    def create_session(self, spec: SessionSpec) -> MeetingSession:
        host = self.hosts(spec.host_user_id)
        body = self.api.call("create", "POST", f"users/{host}/meetings", json=self._body(spec))
        return self._session(body, spec, "create")

    def update_session(self, external_id: str, spec: SessionSpec) -> MeetingSession:
        body = self._body(spec)
        body.pop("type")
        self.api.call("update", "PATCH", f"meetings/{external_id}", json=body)
        return self._session(self.api.call("update", "GET", f"meetings/{external_id}"), spec,
                             "update")

    def cancel_session(self, external_id: str) -> None:
        # Already gone counts as cancelled (cancelling is idempotent, invariant 6).
        self.api.call("cancel", "DELETE", f"meetings/{external_id}", ok_missing=True)

    def get_join_info(self, external_id: str, role: JoinRole) -> JoinInfo:
        body = self.api.call("join_info", "GET", f"meetings/{external_id}")
        if not body or "join_url" not in body:
            raise ProviderError(self.key, "join_info")
        url = body.get("start_url") if role is JoinRole.HOST else None
        numbers = (body.get("settings") or {}).get("global_dial_in_numbers") or []
        dial = numbers[0].get("number") if numbers else None
        return JoinInfo(url or body["join_url"], body.get("password"), dial)

    def list_artifacts(self, external_id: str) -> Sequence[MeetingArtifact]:
        body = self.api.call("artifacts", "GET", f"meetings/{external_id}/recordings",
                             ok_missing=True)
        out: list[MeetingArtifact] = []
        for f in (body or {}).get("recording_files") or []:
            kind = {"TRANSCRIPT": "transcript", "CHAT": "chat"}.get(f.get("file_type"),
                                                                    "recording")
            if f.get("id"):
                out.append(MeetingArtifact(kind, str(f["id"])))
        return out

    def get_attendance(self, external_id: str) -> Sequence[AttendanceRecord]:
        out: list[AttendanceRecord] = []
        token = ""
        for _ in range(50):  # at most 50 pages of 300
            params = {"page_size": "300"}
            if token:
                params["next_page_token"] = token
            body = self.api.call("attendance", "GET", f"past_meetings/{external_id}/participants",
                                 params=params, ok_missing=True) or {}
            for p in body.get("participants") or []:
                joined = parse_time(p.get("join_time"))
                if joined is None:
                    continue
                out.append(ParticipantRecord(
                    external_participant_id=str(p.get("id") or p.get("user_id") or ""),
                    joined_at=joined, left_at=parse_time(p.get("leave_time")),
                    seconds=int(p.get("duration") or 0),
                    display_name=str(p.get("name") or ""), email=p.get("user_email") or None))
            token = body.get("next_page_token") or ""
            if not token:
                break
        return out
