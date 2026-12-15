"""B8 meeting-provider adapters against recorded-shape fake provider APIs (httpx.MockTransport).
No network. Checks: the calls each adapter makes, that providers receive no pupil data, that the
lobby and recording choices reach the provider, that pages are followed, and that errors never
carry a token."""

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.modules.contracts.meetings import JoinRole, MeetingError, SessionSpec
from app.modules.meetings.credentials import Credential, EnvCredentials, MissingCredential
from app.modules.meetings.google_meet import GoogleMeetProvider
from app.modules.meetings.provider import ParticipantRecord, ProviderError
from app.modules.meetings.teams import TeamsProvider
from app.modules.meetings.zoom import ZoomProvider

T0 = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
TEACHER = uuid.uuid4()
SECRET = "s3cr3t-value-never-logged"  # noqa: S105 (a test value)


def spec(**kw: Any) -> SessionSpec:
    base: dict[str, Any] = dict(title="Grade 5A · Arabic", starts_at=T0,
                                ends_at=T0 + timedelta(minutes=40),
                                organisation_id=uuid.uuid4(), class_id=uuid.uuid4(),
                                host_user_id=TEACHER)
    base.update(kw)
    return SessionSpec(**base)


class Recorder:
    def __init__(self, routes: dict[tuple[str, str], Callable[[httpx.Request], httpx.Response]]
                 ) -> None:
        self.routes = routes
        self.calls: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        key = (request.method, request.url.path)
        for (method, prefix), fn in self.routes.items():
            if method == request.method and request.url.path.endswith(prefix):
                return fn(request)
        raise AssertionError(f"unexpected call {key}")

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self))

    def bodies(self) -> list[Any]:
        return [json.loads(c.content) for c in self.calls if c.content and
                c.headers.get("content-type", "").startswith("application/json")]


def ok(body: Any = None, status: int = 200) -> Callable[[httpx.Request], httpx.Response]:
    return lambda r: httpx.Response(status, json=body) if body is not None else \
        httpx.Response(status)


TOKEN = ok({"access_token": "tok-123", "expires_in": 3600})


def hosts(person: uuid.UUID | None) -> str:
    assert person == TEACHER
    return "teacher@school.example.com"


def _no_pupil_data(rec: Recorder) -> None:
    text = json.dumps(rec.bodies())
    for word in ("pupil", "student", "email", "roster", "attendee"):
        assert word not in text.lower()


# ---- Zoom ---------------------------------------------------------------------------------

def zoom(rec: Recorder) -> ZoomProvider:
    cred = Credential("ZOOM_A", {"account_id": "acc", "client_id": "cid",
                                 "client_secret": SECRET})
    return ZoomProvider(cred, hosts, rec.client())


def test_zoom_creates_a_meeting_with_the_lobby_and_no_recording() -> None:
    rec = Recorder({("POST", "/oauth/token"): TOKEN,
                    ("POST", "/meetings"): ok({"id": 8123, "join_url": "https://zoom.us/j/8123",
                                               "start_url": "https://zoom.us/s/8123"}, 201)})
    s = zoom(rec).create_session(spec())
    assert (s.provider, s.external_id, s.join_url) == ("zoom", "8123", "https://zoom.us/j/8123")
    create = rec.calls[1]
    assert create.url.path == "/v2/users/teacher@school.example.com/meetings"
    assert create.headers["authorization"] == "Bearer tok-123"
    body = json.loads(create.content)
    assert body["settings"]["waiting_room"] is True
    assert body["settings"]["join_before_host"] is False
    assert body["settings"]["auto_recording"] == "none"
    assert body["duration"] == 40 and body["start_time"] == "2026-12-20T06:00:00Z"
    _no_pupil_data(rec)
    token = rec.calls[0]
    assert token.url.params["grant_type"] == "account_credentials"


def test_zoom_records_only_when_allowed_and_gives_the_host_link_only_to_hosts() -> None:
    rec = Recorder({("POST", "/oauth/token"): TOKEN,
                    ("POST", "/meetings"): ok({"id": 1, "join_url": "https://zoom.us/j/1"}),
                    ("GET", "/meetings/1"): ok({
                        "join_url": "https://zoom.us/j/1", "start_url": "https://zoom.us/s/1",
                        "password": "abc", "settings": {"global_dial_in_numbers": [
                            {"number": "+974 4000 0000"}]}})})
    z = zoom(rec)
    z.create_session(spec(allow_recording=True))
    assert json.loads(rec.calls[1].content)["settings"]["auto_recording"] == "cloud"
    host = z.get_join_info("1", JoinRole.HOST)
    pupil = z.get_join_info("1", JoinRole.PARTICIPANT)
    assert host.url == "https://zoom.us/s/1"
    assert pupil.url == "https://zoom.us/j/1" and pupil.dial_in == "+974 4000 0000"
    assert sum(1 for c in rec.calls if c.url.path == "/oauth/token") == 1  # token cached


def test_zoom_cancel_is_idempotent_and_attendance_follows_pages() -> None:
    pages = iter([
        {"participants": [{"id": "p1", "name": "Fatima Ahmed", "user_email": None,
                           "duration": 1800, "join_time": "2026-12-20T06:01:00Z",
                           "leave_time": "2026-12-20T06:31:00Z"}],
         "next_page_token": "n2"},
        {"participants": [{"id": "p2", "name": "Omar K", "duration": 60,
                           "join_time": "2026-12-20T06:02:00Z"}], "next_page_token": ""},
    ])
    rec = Recorder({("POST", "/oauth/token"): TOKEN,
                    ("DELETE", "/meetings/9"): ok(status=404),
                    ("GET", "/participants"): lambda r: httpx.Response(200, json=next(pages))})
    z = zoom(rec)
    z.cancel_session("9")  # already gone: no error
    people = z.get_attendance("9")
    assert [p.seconds for p in people] == [1800, 60]
    assert isinstance(people[0], ParticipantRecord) and people[0].display_name == "Fatima Ahmed"
    assert rec.calls[-1].url.params["next_page_token"] == "n2"  # noqa: S105


def test_provider_errors_carry_no_token_or_secret() -> None:
    rec = Recorder({("POST", "/oauth/token"): TOKEN,
                    ("POST", "/meetings"): ok({"message": f"bad {SECRET}"}, 500)})
    with pytest.raises(MeetingError) as e:
        zoom(rec).create_session(spec())
    assert isinstance(e.value, ProviderError) and e.value.status == 500
    assert SECRET not in str(e.value) and "tok-123" not in str(e.value)


def test_a_refused_token_is_a_provider_error() -> None:
    rec = Recorder({("POST", "/oauth/token"): ok({"error": "invalid_client"}, 401)})
    with pytest.raises(ProviderError) as e:
        zoom(rec).create_session(spec())
    assert e.value.operation == "token" and SECRET not in str(e.value)


# ---- Teams --------------------------------------------------------------------------------

def teams(rec: Recorder) -> TeamsProvider:
    cred = Credential("TEAMS_A", {"tenant_id": "ten", "client_id": "cid",
                                  "client_secret": SECRET})
    return TeamsProvider(cred, hosts, rec.client())


def test_teams_creates_an_online_meeting_with_a_lobby() -> None:
    rec = Recorder({("POST", "/oauth2/v2.0/token"): TOKEN,
                    ("POST", "/onlineMeetings"): ok({"id": "MSo1", "joinWebUrl":
                                                     "https://teams.microsoft.com/l/x"}, 201)})
    s = teams(rec).create_session(spec())
    assert s.external_id == "teacher@school.example.com|MSo1"
    body = json.loads(rec.calls[1].content)
    assert body["lobbyBypassSettings"]["scope"] == "organizer"
    assert body["recordAutomatically"] is False and body["allowedPresenters"] == "organizer"
    assert rec.calls[0].url.path == "/ten/oauth2/v2.0/token"
    _no_pupil_data(rec)


def test_teams_attendance_reads_every_report_and_record() -> None:
    rec = Recorder({
        ("POST", "/oauth2/v2.0/token"): TOKEN,
        ("GET", "/attendanceReports"): ok({"value": [{"id": "r1"}]}),
        ("GET", "/attendanceRecords"): ok({"value": [{
            "id": "a1", "emailAddress": "teacher@school.example.com",
            "totalAttendanceInSeconds": 2400, "identity": {"displayName": "Ms Noor"},
            "attendanceIntervals": [{"joinDateTime": "2026-12-20T06:00:00Z",
                                     "leaveDateTime": "2026-12-20T06:40:00Z"}]}]}),
        ("GET", "/recordings"): ok({"value": [{"id": "rec1"}]}),
        ("GET", "/transcripts"): ok({"value": []}),
    })
    t = teams(rec)
    people = t.get_attendance("host@x|M1")
    assert people[0].seconds == 2400 and people[0].left_at is not None
    assert [a.kind for a in t.list_artifacts("host@x|M1")] == ["recording"]


def test_teams_rejects_a_malformed_external_id() -> None:
    with pytest.raises(ProviderError):
        teams(Recorder({})).cancel_session("no-host")


# ---- Google Meet --------------------------------------------------------------------------

def meet(rec: Recorder) -> GoogleMeetProvider:
    cred = Credential("MEET_A", {"client_id": "cid", "client_secret": SECRET,
                                 "refresh_token": "rt"})
    return GoogleMeetProvider(cred, hosts, rec.client())


def test_meet_creates_a_restricted_space_and_cancel_locks_it() -> None:
    rec = Recorder({("POST", "/token"): TOKEN,
                    ("POST", "/v2/spaces"): ok({"name": "spaces/abc",
                                                "meetingUri": "https://meet.google.com/abc"}),
                    ("POST", ":endActiveConference"): ok({"error": "none"}, 400),
                    ("PATCH", "/spaces/abc"): ok({"name": "spaces/abc",
                                                  "meetingUri": "https://meet.google.com/abc"})})
    m = meet(rec)
    s = m.create_session(spec())
    assert (s.provider, s.external_id) == ("meet", "spaces/abc")
    cfg = json.loads(rec.calls[1].content)["config"]
    assert cfg["accessType"] == "RESTRICTED"
    assert cfg["artifactConfig"]["recordingConfig"]["autoRecordingGeneration"] == "OFF"
    m.cancel_session("spaces/abc")
    last = rec.calls[-1]
    assert last.method == "PATCH" and json.loads(last.content)["config"]["accessType"] == \
        "RESTRICTED"
    _no_pupil_data(rec)


def test_meet_attendance_reads_conference_records() -> None:
    rec = Recorder({
        ("POST", "/token"): TOKEN,
        ("GET", "/conferenceRecords"): ok({"conferenceRecords": [
            {"name": "conferenceRecords/c1"}]}),
        ("GET", "/participants"): ok({"participants": [{
            "name": "conferenceRecords/c1/participants/p1",
            "anonymousUser": {"displayName": "Omar K"},
            "earliestStartTime": "2026-12-20T06:00:00Z",
            "latestEndTime": "2026-12-20T06:25:00Z"}]}),
    })
    people = meet(rec).get_attendance("spaces/abc")
    assert people[0].seconds == 25 * 60
    assert rec.calls[1].url.params["filter"] == 'space.name="spaces/abc"'


# ---- credentials --------------------------------------------------------------------------

def test_credentials_come_from_the_secret_store_by_reference_and_never_print() -> None:
    env = {"RASIKH_MEETINGS_ZOOM_A_CLIENT_SECRET": SECRET,
           "RASIKH_MEETINGS_ZOOM_A_CLIENT_ID": "cid"}
    cred = EnvCredentials(env).resolve("ZOOM_A")
    assert cred.get("client_secret") == SECRET
    assert SECRET not in repr(cred)
    with pytest.raises(MissingCredential):
        EnvCredentials(env).resolve("ZOOM_B")
    with pytest.raises(MissingCredential):
        EnvCredentials(env).resolve("../etc")
    with pytest.raises(MissingCredential) as e:
        cred.get("account_id")
    assert SECRET not in str(e.value)
