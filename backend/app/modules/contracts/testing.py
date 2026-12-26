"""Fakes for tests, so a stream can test against a contract before its implementer merges.

    from app.modules.contracts import testing
    with testing.fake_notifier() as sent, testing.fake_safeguarding() as flags:
        ...  # code under test
    assert sent[0].template_key == "b3.assignment_set"

The fakes keep what they were given in plain lists and check the same rules as the real
implementations where the rule is part of the contract (score range, dedupe, no empty subjects).
"""

import hashlib
import uuid
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from app.modules.contracts import (
    ai_access,
    evidence,
    files,
    notify,
    privacy,
    safeguarding,
    standards_tags,
)

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


@dataclass(frozen=True)
class SentNotification:
    recipient: uuid.UUID
    template_key: str
    data: Mapping[str, notify.DataValue]
    urgency: notify.Urgency
    dedupe_key: str | None


class _FakeNotifier:
    def __init__(self, sent: list[SentNotification]) -> None:
        self.sent = sent

    def __call__(self, db: "Session") -> "_FakeNotifier":
        return self

    def send(self, recipient: uuid.UUID, template_key: str,
             data: Mapping[str, notify.DataValue],
             urgency: notify.Urgency = notify.Urgency.ROUTINE, *,
             dedupe_key: str | None = None,
             organisation_id: uuid.UUID | None = None) -> notify.NotificationReceipt:
        if dedupe_key and any(s.recipient == recipient and s.dedupe_key == dedupe_key
                              for s in self.sent):
            return notify.NotificationReceipt(None, None, duplicate=True)
        self.sent.append(SentNotification(recipient, template_key, dict(data),
                                          notify.Urgency(urgency), dedupe_key))
        return notify.NotificationReceipt(uuid.uuid4(), None)


@contextmanager
def fake_notifier() -> Iterator[list[SentNotification]]:
    sent: list[SentNotification] = []
    with notify.NOTIFIER.override(_FakeNotifier(sent)):
        yield sent


@dataclass(frozen=True)
class RaisedFlag:
    source: safeguarding.FlagSource
    subject_ids: tuple[uuid.UUID, ...]
    reason: safeguarding.FlagReason
    excerpt_ref: safeguarding.ExcerptRef | None
    organisation_id: uuid.UUID
    flag_id: uuid.UUID


class _FakeQueue:
    def __init__(self, raised: list[RaisedFlag]) -> None:
        self.raised = raised

    def __call__(self, db: "Session") -> "_FakeQueue":
        return self

    def raise_flag(self, source: safeguarding.FlagSource, subject_ids: Sequence[uuid.UUID],
                   reason: safeguarding.FlagReason,
                   excerpt_ref: safeguarding.ExcerptRef | None, *,
                   organisation_id: uuid.UUID, raised_by: uuid.UUID | None = None,
                   note: str | None = None) -> safeguarding.FlagReceipt:
        if not subject_ids:
            raise ValueError("a flag needs at least one pupil")
        for f in self.raised:
            if excerpt_ref and f.excerpt_ref == excerpt_ref and f.source == source:
                return safeguarding.FlagReceipt(f.flag_id, duplicate=True)
        flag = RaisedFlag(safeguarding.FlagSource(source), tuple(subject_ids),
                          safeguarding.FlagReason(reason), excerpt_ref, organisation_id,
                          uuid.uuid4())
        self.raised.append(flag)
        return safeguarding.FlagReceipt(flag.flag_id)


@contextmanager
def fake_safeguarding() -> Iterator[list[RaisedFlag]]:
    raised: list[RaisedFlag] = []
    with safeguarding.QUEUE.override(_FakeQueue(raised)):
        yield raised


class _FakeAccess:
    def __init__(self, rules: Mapping[ai_access.AiFeature, ai_access.AiDecision],
                 default: ai_access.AiDecision) -> None:
        self.rules = rules
        self.default = default
        self.asked: list[tuple[uuid.UUID | None, uuid.UUID | None, ai_access.AiFeature]] = []

    def ai_allowed(self, db: "Session", class_id: uuid.UUID | None, pupil_id: uuid.UUID | None,
                   feature: ai_access.AiFeature) -> ai_access.AiDecision:
        self.asked.append((class_id, pupil_id, feature))
        return self.rules.get(feature, self.default)


@contextmanager
def fake_ai_access(allow: bool = True,
                   rules: Mapping[ai_access.AiFeature, ai_access.AiDecision] | None = None
                   ) -> Iterator[_FakeAccess]:
    default = (ai_access.AiDecision(True) if allow
               else ai_access.AiDecision(False, ai_access.AiRefusal.CLASS_RESTRICTED))
    fake = _FakeAccess(rules or {}, default)
    with ai_access.ACCESS.override(fake):
        yield fake


class _FakeSink:
    def __init__(self, events: list[evidence.EvidenceEvent]) -> None:
        self.events = events

    def record(self, db: "Session", events: Sequence[evidence.EvidenceEvent]) -> None:
        self.events.extend(events)


@contextmanager
def fake_evidence_sink() -> Iterator[list[evidence.EvidenceEvent]]:
    events: list[evidence.EvidenceEvent] = []
    with evidence.SINK.override(_FakeSink(events)):
        yield events


class FakeFileStore:
    """In-memory store with the real store's rules (size, organisation, versions)."""

    def __init__(self) -> None:
        self.files: dict[uuid.UUID, files.StoredFile] = {}
        self.blobs: dict[uuid.UUID, bytes] = {}

    def __call__(self, db: "Session") -> "FakeFileStore":
        return self

    def put(self, *, organisation_id: uuid.UUID, owner_id: uuid.UUID | None, filename: str,
            content_type: str, data: bytes, scope: files.FileScope, purpose: str,
            pupil_id: uuid.UUID | None = None, replaces: uuid.UUID | None = None,
            retention_days: int | None = None) -> files.StoredFile:
        if not data:
            raise files.FileError("empty file")
        if len(data) > files.MAX_BYTES:
            raise files.FileError("file too large")
        content_type = files.allowed_type(content_type)
        files.check_content(content_type, data)
        version = 1
        if replaces is not None:
            version = self.get(replaces, organisation_id=organisation_id).version + 1
        now = datetime.now(UTC)
        f = files.StoredFile(
            id=uuid.uuid4(), organisation_id=organisation_id, owner_id=owner_id,
            pupil_id=pupil_id, purpose=purpose, filename=filename, content_type=content_type,
            size=len(data), sha256=hashlib.sha256(data).hexdigest(),
            scope=files.FileScope(scope), version=version, replaces=replaces, created_at=now,
            delete_after=now + timedelta(days=retention_days) if retention_days else None)
        self.files[f.id] = f
        self.blobs[f.id] = data
        return f

    def get(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> files.StoredFile:
        f = self.files.get(file_id)
        if f is None or f.organisation_id != organisation_id:
            raise files.FileNotFound(str(file_id))
        return f

    def read(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> bytes:
        self.get(file_id, organisation_id=organisation_id)
        return self.blobs[file_id]

    def get_signed_url(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
                       expires_in: int = files.SIGNED_URL_SECONDS,
                       download_name: str | None = None) -> str:
        self.get(file_id, organisation_id=organisation_id)
        return f"https://files.test/{file_id}?expires_in={expires_in}"

    def delete(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
               actor_id: uuid.UUID | None) -> bool:
        f = self.files.get(file_id)
        if f is None or f.organisation_id != organisation_id:
            return False
        del self.files[file_id]
        self.blobs.pop(file_id, None)
        return True


@contextmanager
def fake_file_store() -> Iterator[FakeFileStore]:
    store = FakeFileStore()
    with files.STORE.override(store):
        yield store




class FakeTagStore:
    """In-memory tags with the real store's rules: replace-the-set, sorted, capped, and only
    codes listed in `known` when given (else any code is accepted)."""

    def __init__(self, known: set[standards_tags.StandardTag] | None = None) -> None:
        self.known = known
        self.tags: dict[tuple[str, uuid.UUID], list[standards_tags.StandardTag]] = {}
        self.orgs: dict[tuple[str, uuid.UUID], uuid.UUID | None] = {}

    def __call__(self, db: "Session") -> "FakeTagStore":
        return self

    def tag_object(self, kind: str, object_id: uuid.UUID,
                   tags: Sequence[standards_tags.StandardTag], *,
                   organisation_id: uuid.UUID | None = None) -> None:
        unique = sorted(set(tags))
        if len(unique) > standards_tags.MAX_TAGS_PER_OBJECT:
            raise ValueError("too many tags")
        if self.known is not None:
            for t in unique:
                if t not in self.known:
                    raise standards_tags.UnknownStandard(t.standard_code)
        self.tags[(kind, object_id)] = unique
        self.orgs[(kind, object_id)] = organisation_id

    def tags_for(self, kind: str, object_id: uuid.UUID) -> list[standards_tags.StandardTag]:
        return list(self.tags.get((kind, object_id), []))

    def objects_tagged(self, kind: str, tag: standards_tags.StandardTag, *,
                       organisation_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        return sorted((oid for (k, oid), ts in self.tags.items()
                       if k == kind and tag in ts
                       and (organisation_id is None
                            or self.orgs[(k, oid)] == organisation_id)), key=str)


@contextmanager
def fake_tag_store(known: set[standards_tags.StandardTag] | None = None
                   ) -> Iterator[FakeTagStore]:
    store = FakeTagStore(known)
    with standards_tags.STORE.override(store):
        yield store


@dataclass(frozen=True)
class LoggedAccess:
    viewer_id: uuid.UUID
    pupil_ids: tuple[uuid.UUID, ...]
    what: str
    organisation_id: uuid.UUID | None


class _FakeAccessLog:
    def __init__(self, seen: list[LoggedAccess]) -> None:
        self.seen = seen

    def log_access(self, db: "Session", *, viewer_id: uuid.UUID,
                   pupil_ids: Sequence[uuid.UUID], what: str,
                   organisation_id: uuid.UUID | None = None,
                   object_id: uuid.UUID | None = None) -> None:
        self.seen.append(LoggedAccess(viewer_id, tuple(pupil_ids), what, organisation_id))


@contextmanager
def fake_access_log() -> Iterator[list[LoggedAccess]]:
    seen: list[LoggedAccess] = []
    with privacy.ACCESS_LOG.override(_FakeAccessLog(seen)):
        yield seen
