"""Families and messages service (B5): the only way other modules and the API use notices,
parent-teacher threads and the weekly family message.

Rules kept by code, each with a test:
- Parent-teacher messages are logged: append-only, never edited or deleted, held through the
  reader's quiet hours, and any message that may disclose harm goes to the welfare queue
  (contracts.safeguarding) by reference, never by text.
- Threads join one parent and one member of staff about one pupil. A parent writes only about
  their own child, to that child's teachers or the school's leaders. There is no staff-to-pupil
  private messaging.
- School leaders may open any thread of their school when `comms.leaders_see_threads` is on, and
  each opening is recorded.
- A weekly family message is never sent until a teacher approves it; it carries no marks, bands
  or comparisons.
- Notices: teachers post to their own classes; school-wide and urgent notices are for leaders.

Every call names the acting person and is authorised by memberships, rosters and parent links
(invariant 7); anything they may not see is NotFound. Creating calls carry client keys
(invariant 6). `now` is server time (invariant 5).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import one_at_a_time
from app.modules.ai_gateway.provider import AIProvider
from app.modules.comms import quiet, screen, translate, weekly
from app.modules.comms.models import (
    MESSAGE_MAX,
    NOTICE_BODY_MAX,
    NOTICE_TITLE_MAX,
    TOPIC_MAX,
    WEEKLY_FIELD_MAX,
    Message,
    Notice,
    NoticeReceipt,
    Thread,
    ThreadView,
    WeeklyMessage,
    WeeklyRead,
)
from app.modules.comms.notifier import Recipient, SqlNotifier
from app.modules.comms.ports import Directory, WeeklyFacts
from app.modules.contracts import files
from app.modules.contracts import safeguarding as sg
from app.modules.contracts.ai_access import AiFeature, ai_allowed
from app.modules.contracts.notify import Urgency
from app.modules.contracts.privacy import log_access
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.standards.subjects import LOOP_SUBJECTS
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
NOTICE_AUDIENCES = ("families", "parents", "pupils", "staff")
SKIP_REASONS = ("teacher_choice", "absent_week", "spoke_in_person", "no_family_linked")
VOICE_PURPOSE = "b5.voice_note"
VOICE_TYPES = ("audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/wav")
VOICE_MAX_BYTES = 5 * 1024 * 1024  # about five minutes of compressed speech
OTHER = {"ar": "en", "en": "ar"}
PARENT_REPORT = "The family asked the school to look at this message."


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _text(value: str | None, name: str, max_len: int, *, required: bool = True) -> str | None:
    v = (value or "").strip()
    if not v:
        if required:
            raise Refused(f"{name} is empty")
        return None
    if len(v) > max_len:
        raise Refused(f"{name} is longer than {max_len} characters")
    return v


@dataclass
class CommsService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    facts: WeeklyFacts | None = None
    provider: AIProvider | None = None  # None when no AI is configured for this deployment

    # ---- settings --------------------------------------------------------------------------

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        REGISTRY.get(key)
        return resolve(key, self.settings_store.records(key, chain)).value

    def _on(self, key: str, chain: ScopeChain) -> bool:
        return self.setting(key, chain) is True

    def _notifier(self, now: datetime) -> SqlNotifier:
        return SqlNotifier(self.db, settings_store=self.settings_store, clock=lambda: now)

    # ---- who is who (invariant 7) ----------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _roles(self, person_id: UUID, org: UUID) -> set[Role]:
        return {m.role for m in self.directory.memberships_for(person_id)
                if m.organisation_id == org and m.scope_level in (Level.SCHOOL, Level.CLASS)}

    def is_leader(self, person_id: UUID, org: UUID) -> bool:
        return any(m.organisation_id == org and m.role in LEADERS
                   and m.scope_level is Level.SCHOOL
                   for m in self.directory.memberships_for(person_id))

    def is_staff_of_class(self, person_id: UUID, class_id: UUID) -> bool:
        """WS3's rule: a teacher sees only classes assigned to them; leaders and admins see
        every class of their school."""
        c = self.directory.school_class(class_id)
        if c is None:
            return False
        for m in self.directory.memberships_for(person_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == class_id:
                    return True
            elif m.scope_level is Level.SCHOOL:
                return True
        return False

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if not self.is_staff_of_class(actor_id, class_id):
            raise Forbidden("not staff for this class")
        return c

    def _pupil_classes(self, pupil_id: UUID) -> Sequence[SchoolClass]:
        cs = self.directory.classes_of_pupil(pupil_id)
        if not cs:
            raise NotFound("pupil")
        return cs

    def _staff_of_pupil(self, person_id: UUID, pupil_id: UUID) -> bool:
        return any(self.is_staff_of_class(person_id, c.id) for c in self._pupil_classes(pupil_id))

    def _ai(self, actor_id: UUID, class_id: UUID | None) -> AIProvider:
        """Teacher-facing drafting help (contracts.ai_access, COPILOT): the teacher approves
        everything a family sees."""
        if self.provider is None:
            raise Refused("AI drafting is not available")
        decision = ai_allowed(self.db, class_id, None, AiFeature.COPILOT)
        if not decision:
            raise Refused(f"AI drafting is not allowed here ({decision.reason})")
        return self.provider

    def _translate(self, actor_id: UUID, class_id: UUID | None, text: str, target: str,
                   names: Sequence[str]) -> str:
        provider = self._ai(actor_id, class_id)
        try:
            return translate.draft(provider, text, translate.language_of(text), target, names)
        except translate.TranslateRefused as e:
            raise Refused(str(e)) from e

    # =========================================================================================
    # Notices
    # =========================================================================================

    def publish_notice(self, actor_id: UUID, organisation_id: UUID, *, class_id: UUID | None,
                       audience: str, title_ar: str | None, body_ar: str | None,
                       title_en: str | None, body_en: str | None, needs_ack: bool,
                       urgent: bool, client_key: str, now: datetime) -> Notice:
        if audience not in NOTICE_AUDIENCES:
            raise Refused(f"audience must be one of {NOTICE_AUDIENCES}")
        if class_id is not None:
            c = self._require_staff(actor_id, class_id)
            if c.organisation_id != organisation_id:
                raise NotFound("class")
            if audience == "staff":
                raise Refused("staff notices are school-wide")
        elif not self.is_leader(actor_id, organisation_id):
            raise Forbidden("school-wide notices are for school leaders")
        if urgent and not self.is_leader(actor_id, organisation_id):
            raise Forbidden("urgent notices are for school leaders")
        tar = _text(title_ar, "Arabic title", NOTICE_TITLE_MAX, required=False)
        bar = _text(body_ar, "Arabic text", NOTICE_BODY_MAX, required=False)
        ten = _text(title_en, "English title", NOTICE_TITLE_MAX, required=False)
        ben = _text(body_en, "English text", NOTICE_BODY_MAX, required=False)
        if (tar is None) != (bar is None) or (ten is None) != (ben is None):
            raise Refused("each language needs both a title and a text")
        if tar is None and ten is None:
            raise Refused("write the notice in Arabic, English or both")
        existing = self.db.scalar(select(Notice).where(
            Notice.organisation_id == organisation_id, Notice.client_key == client_key))
        if existing is not None:
            return existing
        n = Notice(organisation_id=organisation_id, class_id=class_id, audience=audience,
                   title_ar=tar, body_ar=bar, title_en=ten, body_en=ben, needs_ack=needs_ack,
                   urgent=urgent, author_id=actor_id, client_key=client_key, published_at=now)
        self.db.add(n)
        self.db.flush()
        self._notify_notice(n, now)
        return n

    def _notice_classes(self, n: Notice) -> list[UUID]:
        if n.class_id is not None:
            return [n.class_id]
        return [c.id for c in self.directory.classes(n.organisation_id)]

    def _notice_parents(self, n: Notice) -> list[UUID]:
        pupils: list[UUID] = []
        for cid in self._notice_classes(n):
            pupils.extend(self.directory.pupils_in(cid))
        out: list[UUID] = []
        for ps in self.directory.parents_of(pupils).values():
            out.extend(p for p in ps if p not in out)
        return out

    def _notify_notice(self, n: Notice, now: datetime) -> None:
        if n.audience not in ("families", "parents"):
            return  # pupils and staff see notices on their own screens
        notifier = self._notifier(now)
        template = "safety.urgent_notice" if n.urgent else "b5.notice"
        urgency = Urgency.URGENT if n.urgent else Urgency.ROUTINE
        for parent in self._notice_parents(n):
            notifier.queue(Recipient(parent, n.organisation_id, "parent"), template,
                           {"notice_id": str(n.id)}, urgency, dedupe_key=f"b5.notice:{n.id}")

    def withdraw_notice(self, actor_id: UUID, notice_id: UUID, now: datetime) -> Notice:
        n = self._notice_for_staff(actor_id, notice_id)
        if n.author_id != actor_id and not self.is_leader(actor_id, n.organisation_id):
            raise Forbidden("only the author or a leader withdraws a notice")
        if n.withdrawn_at is None:
            n.withdrawn_at = now
            self._notifier(now).cancel(f"b5.notice:{n.id}")
            self.db.flush()
        return n

    def _notice_for_staff(self, actor_id: UUID, notice_id: UUID) -> Notice:
        orgs = [m.organisation_id for m in self.directory.memberships_for(actor_id)
                if m.role in STAFF]
        n = self.db.scalar(scoped(select(Notice).where(Notice.id == notice_id),
                                  Notice.organisation_id, orgs))
        if n is None:
            raise NotFound("notice")
        if n.class_id is not None and not self.is_staff_of_class(actor_id, n.class_id):
            raise NotFound("notice")
        return n

    def _visible_notices(self, org: UUID, class_ids: Sequence[UUID], audiences: Sequence[str],
                         now: datetime) -> list[Notice]:
        stmt = scoped(select(Notice).where(
            Notice.audience.in_(list(audiences)), Notice.withdrawn_at.is_(None),
            Notice.published_at <= now,
            (Notice.class_id.is_(None)) | (Notice.class_id.in_(list(class_ids)))),
            Notice.organisation_id, {org})
        return list(self.db.scalars(stmt.order_by(Notice.published_at.desc()).limit(100)))

    def notices_for_parent(self, parent_id: UUID, pupil_id: UUID,
                           now: datetime) -> list[dict[str, Any]]:
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        cs = self._pupil_classes(pupil_id)
        rows = self._visible_notices(cs[0].organisation_id, [c.id for c in cs],
                                     ("families", "parents"), now)
        return self._with_receipts(rows, parent_id)

    def notices_for_pupil(self, pupil_id: UUID, pupil_user_id: UUID,
                          now: datetime) -> list[dict[str, Any]]:
        cs = self._pupil_classes(pupil_id)
        rows = self._visible_notices(cs[0].organisation_id, [c.id for c in cs],
                                     ("families", "pupils"), now)
        return self._with_receipts(rows, pupil_user_id)

    def notices_for_staff(self, actor_id: UUID, organisation_id: UUID,
                          now: datetime) -> list[dict[str, Any]]:
        if not self._roles(actor_id, organisation_id) & set(STAFF):
            raise NotFound("school")
        classes = [c.id for c in self.directory.classes(organisation_id)
                   if self.is_staff_of_class(actor_id, c.id)]
        rows = self._visible_notices(organisation_id, classes, NOTICE_AUDIENCES, now)
        leads = self.is_leader(actor_id, organisation_id)
        return [{**j, "can_manage": leads or n.author_id == actor_id}
                for n, j in zip(rows, self._with_receipts(rows, actor_id), strict=True)]

    def _with_receipts(self, rows: Sequence[Notice], user_id: UUID) -> list[dict[str, Any]]:
        got = {r.notice_id: r for r in self.db.scalars(select(NoticeReceipt).where(
            NoticeReceipt.user_id == user_id,
            NoticeReceipt.notice_id.in_([n.id for n in rows])))} if rows else {}
        return [notice_json(n, got.get(n.id)) for n in rows]

    def open_notice(self, user_id: UUID, notice_id: UUID, *, acknowledge: bool, now: datetime,
                    pupil_id: UUID | None = None) -> dict[str, Any]:
        """Record that `user_id` read (and maybe acknowledged) a notice they may see."""
        n = self.db.get(Notice, notice_id)
        if n is None or n.withdrawn_at is not None or not self._may_see(user_id, n, pupil_id):
            raise NotFound("notice")
        if acknowledge and not n.needs_ack:
            raise Refused("this notice does not ask for acknowledgement")
        r = self.db.scalar(select(NoticeReceipt).where(NoticeReceipt.notice_id == n.id,
                                                       NoticeReceipt.user_id == user_id))
        if r is None:
            r = NoticeReceipt(organisation_id=n.organisation_id, notice_id=n.id, user_id=user_id,
                              read_at=now)
            self.db.add(r)
        if acknowledge and r.acknowledged_at is None:
            r.acknowledged_at = now
        self.db.flush()
        return notice_json(n, r)

    def _may_see(self, user_id: UUID, n: Notice, pupil_id: UUID | None) -> bool:
        def in_scope(class_ids: Sequence[UUID]) -> bool:
            return n.class_id is None or n.class_id in class_ids

        if pupil_id is not None:  # a pupil, or a parent opening a notice about their child
            cs = self.directory.classes_of_pupil(pupil_id)
            if not cs or cs[0].organisation_id != n.organisation_id:
                return False
            ids = [c.id for c in cs]
            if self.directory.is_parent_of(user_id, pupil_id):
                return n.audience in ("families", "parents") and in_scope(ids)
            return n.audience in ("families", "pupils") and in_scope(ids)
        if not self._roles(user_id, n.organisation_id) & set(STAFF):
            return False
        return n.class_id is None or self.is_staff_of_class(user_id, n.class_id)

    def notice_reach(self, actor_id: UUID, notice_id: UUID) -> dict[str, Any]:
        """For the author or a leader: how many families opened and acknowledged it."""
        n = self._notice_for_staff(actor_id, notice_id)
        if n.author_id != actor_id and not self.is_leader(actor_id, n.organisation_id):
            raise Forbidden("only the author or a leader sees who read a notice")
        expected = len(self._notice_parents(n)) if n.audience in ("families", "parents") else None
        read, acked = self.db.execute(select(
            func.count(), func.count(NoticeReceipt.acknowledged_at)).where(
            NoticeReceipt.notice_id == n.id)).one()
        return {"notice_id": str(n.id), "parents_expected": expected, "read": int(read),
                "acknowledged": int(acked) if n.needs_ack else None}

    # =========================================================================================
    # Logged parent-teacher threads
    # =========================================================================================

    def contacts(self, parent_id: UUID, pupil_id: UUID) -> list[UUID]:
        """Staff a parent may write to about their child: the child's teachers, then leaders."""
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        out: list[UUID] = []
        for c in self._pupil_classes(pupil_id):
            out.extend(t for t in self.directory.teachers_of(c.id) if t not in out)
        return out

    def start_thread(self, actor_id: UUID, pupil_id: UUID, *, other_id: UUID, topic: str,
                     body: str, client_key: str, now: datetime) -> Thread:
        """A parent starts a thread with a member of staff (`other_id`), or staff start one with
        a linked parent (`other_id`)."""
        cs = self._pupil_classes(pupil_id)
        org = cs[0].organisation_id
        chain = self.directory.school_chain(org)
        if not self._on("comms.parent_messaging", chain):
            raise Refused("messaging is switched off by the school")
        if self.directory.is_parent_of(actor_id, pupil_id):
            parent_id, staff_id = actor_id, other_id
            if not (other_id in self.contacts(actor_id, pupil_id) or self.is_leader(other_id, org)):
                raise NotFound("staff member")
        elif self._staff_of_pupil(actor_id, pupil_id):
            parent_id, staff_id = other_id, actor_id
            if not self.directory.is_parent_of(other_id, pupil_id):
                raise NotFound("parent")
        else:
            raise NotFound("pupil")
        t = self.db.scalar(select(Thread).where(Thread.started_by == actor_id,
                                                Thread.client_key == client_key))
        if t is None:
            t = Thread(organisation_id=org, pupil_id=pupil_id, parent_id=parent_id,
                       staff_id=staff_id, topic=_text(topic, "topic", TOPIC_MAX),
                       started_by=actor_id, client_key=client_key, created_at=now)
            self.db.add(t)
            self.db.flush()
            self.send_message(actor_id, t.id, body, client_key=f"{client_key}:1", now=now)
        return t

    def _thread(self, thread_id: UUID) -> Thread:
        t = self.db.get(Thread, thread_id)
        if t is None:
            raise NotFound("thread")
        return t

    def _participant(self, actor_id: UUID, thread_id: UUID) -> tuple[Thread, str]:
        t = self._thread(thread_id)
        if actor_id == t.parent_id and self.directory.is_parent_of(actor_id, t.pupil_id):
            return t, "parent"
        if actor_id == t.staff_id and t.organisation_id in {
                m.organisation_id for m in self.directory.memberships_for(actor_id)
                if m.role in STAFF}:
            return t, "staff"
        raise NotFound("thread")

    def send_message(self, actor_id: UUID, thread_id: UUID, body: str, *, client_key: str,
                     now: datetime, voice_file_id: UUID | None = None,
                     translation: str | None = None) -> Message:
        """`translation`: the sender's reviewed version in the other language (for example an
        AI draft from `draft_translation` that the teacher checked)."""
        t, role = self._participant(actor_id, thread_id)
        if t.status != "open":
            raise Refused("this conversation is closed")
        existing = self.db.scalar(select(Message).where(
            Message.thread_id == t.id, Message.sender_id == actor_id,
            Message.client_key == client_key))
        if existing is not None:
            return existing
        text = _text(body, "message", MESSAGE_MAX, required=voice_file_id is None) or ""
        if voice_file_id is not None:
            self._voice_file(t, voice_file_id)
        tr = _text(translation, "translation", MESSAGE_MAX, required=False)
        tr_lang = OTHER[translate.language_of(text)] if tr else None
        if tr and (not text or translate.language_of(tr) != tr_lang):
            raise Refused("the translation must be in the other language")
        other, audience = ((t.staff_id, "staff") if role == "parent" else (t.parent_id, "parent"))
        notifier = self._notifier(now)
        m = Message(organisation_id=t.organisation_id, thread_id=t.id, sender_id=actor_id,
                    sender_role=role, body=text, voice_file_id=voice_file_id,
                    translation=tr, translation_language=tr_lang,
                    translation_kind="sender_reviewed" if tr else None,
                    client_key=client_key, sent_at=now,
                    deliver_at=notifier.deliver_time(t.organisation_id, audience, now),
                    screen_version=screen.VERSION)
        self.db.add(m)
        self.db.flush()
        reason = screen.concern(f"{text}\n{tr or ''}")
        if reason is not None:
            self._flag(t, m, sg.FlagReason(reason), raised_by=None)
        notifier.queue(Recipient(other, t.organisation_id, audience), "b5.message",
                       {"thread_id": str(t.id)}, Urgency.TIMELY,
                       dedupe_key=f"b5.message:{m.id}")
        return m

    def _voice_file(self, t: Thread, file_id: UUID) -> files.StoredFile:
        try:
            f = files.file_store(self.db).get(file_id, organisation_id=t.organisation_id)
        except files.FileNotFound as e:
            raise NotFound("voice note") from e
        if f.purpose != VOICE_PURPOSE or f.pupil_id != t.pupil_id:
            raise NotFound("voice note")
        return f

    def upload_voice(self, actor_id: UUID, thread_id: UUID, *, content_type: str,
                     data: bytes) -> files.StoredFile:
        """Keep a voice note for a message the sender is about to send."""
        t, _ = self._participant(actor_id, thread_id)
        if t.status != "open":
            raise Refused("this conversation is closed")
        if content_type not in VOICE_TYPES:
            raise Refused(f"a voice note must be one of {VOICE_TYPES}")
        if len(data) > VOICE_MAX_BYTES:
            raise Refused("the voice note is too long")
        try:
            return files.file_store(self.db).put(
                organisation_id=t.organisation_id, owner_id=actor_id, filename="voice-note",
                content_type=content_type, data=data, scope=files.FileScope.PRIVATE,
                purpose=VOICE_PURPOSE, pupil_id=t.pupil_id)
        except files.FileError as e:
            raise Refused(str(e)) from e

    def voice_url(self, actor_id: UUID, message_id: UUID, now: datetime) -> str:
        m = self.db.get(Message, message_id)
        if m is None or m.voice_file_id is None:
            raise NotFound("voice note")
        t = self._thread(m.thread_id)
        try:
            self._participant(actor_id, t.id)
        except NotFound:
            if not self._leader_may_open(actor_id, t):
                raise
        if m.sender_id != actor_id and m.deliver_at > now:
            raise NotFound("voice note")
        if actor_id != t.parent_id:
            log_access(self.db, viewer_id=actor_id, pupil_ids=[t.pupil_id],
                       what="b5.voice_note", organisation_id=t.organisation_id, object_id=m.id)
        return files.file_store(self.db).get_signed_url(m.voice_file_id,
                                                        organisation_id=t.organisation_id)

    def _thread_class(self, t: Thread) -> UUID | None:
        cs = self.directory.classes_of_pupil(t.pupil_id)
        return cs[0].id if cs else None

    def draft_translation(self, actor_id: UUID, thread_id: UUID, text: str) -> dict[str, str]:
        """Staff: an AI draft of what they are about to send, in the other language, for them
        to check and edit before sending (send it as `translation`)."""
        t, role = self._participant(actor_id, thread_id)
        if role != "staff":
            raise Forbidden("translation drafts are a staff tool")
        names = list(self.directory.pupil_names(t.organisation_id, [t.pupil_id]).values())
        target = OTHER[translate.language_of(text)]
        return {"language": target,
                "text": self._translate(actor_id, self._thread_class(t), text, target, names),
                "prompt_version": translate.PROMPT_VERSION}

    def translate_for_reader(self, actor_id: UUID, message_id: UUID, now: datetime) -> Message:
        """Staff reading a parent's message in the other language: an automatic translation,
        kept on the message and labelled as such on screen."""
        m = self.db.get(Message, message_id)
        if m is None:
            raise NotFound("message")
        t, role = self._participant(actor_id, m.thread_id)
        if role != "staff" or m.sender_id == actor_id or m.deliver_at > now:
            raise NotFound("message")
        if m.translation is None and m.body:
            target = OTHER[translate.language_of(m.body)]
            names = list(self.directory.pupil_names(t.organisation_id, [t.pupil_id]).values())
            m.translation = self._translate(actor_id, self._thread_class(t), m.body, target,
                                            names)
            m.translation_language, m.translation_kind = target, "reader_requested"
            self.db.flush()
        return m

    def _flag(self, t: Thread, m: Message, reason: sg.FlagReason,
              raised_by: UUID | None, note: str | None = None) -> None:
        sg.raise_flag(self.db, sg.FlagSource.TEACHER if raised_by else sg.FlagSource.MESSAGE,
                      [t.pupil_id], reason, sg.ExcerptRef("b5.message", m.id),
                      organisation_id=t.organisation_id, raised_by=raised_by, note=note)
        m.concern_flag = reason.value
        self.db.flush()

    def report_message(self, actor_id: UUID, message_id: UUID, now: datetime) -> Message:
        """A participant or leader tells the welfare lead about a message (by reference)."""
        m = self.db.get(Message, message_id)
        if m is None:
            raise NotFound("message")
        t = self._thread(m.thread_id)
        try:
            _, role = self._participant(actor_id, t.id)
        except NotFound:
            if not self._leader_may_open(actor_id, t):
                raise
            role = "leader"
        if m.deliver_at > now and m.sender_id != actor_id:
            raise NotFound("message")
        if role in ("staff", "leader"):
            self._flag(t, m, sg.FlagReason.OTHER, raised_by=actor_id)
        else:  # the welfare queue records only staff by name; the thread shows who wrote
            self._flag(t, m, sg.FlagReason.OTHER, raised_by=None, note=PARENT_REPORT)
        return m

    def _leader_may_open(self, actor_id: UUID, t: Thread) -> bool:
        return (self.is_leader(actor_id, t.organisation_id)
                and self._on("comms.leaders_see_threads",
                             self.directory.school_chain(t.organisation_id)))

    def open_thread(self, actor_id: UUID, thread_id: UUID, now: datetime) -> dict[str, Any]:
        """The thread as `actor_id` may see it. The other side's messages appear from their
        delivery time; opening marks them read. A leader's oversight opening is recorded."""
        t = self._thread(thread_id)
        try:
            _, role = self._participant(actor_id, thread_id)
        except NotFound:
            if not self._leader_may_open(actor_id, t):
                raise
            role = "leader"
            self.db.add(ThreadView(organisation_id=t.organisation_id, thread_id=t.id,
                                   viewer_id=actor_id, viewed_at=now))
        if role != "parent":
            log_access(self.db, viewer_id=actor_id, pupil_ids=[t.pupil_id], what="b5.thread",
                       organisation_id=t.organisation_id, object_id=t.id)
        msgs = list(self.db.scalars(select(Message).where(Message.thread_id == t.id)
                                    .order_by(Message.sent_at, Message.id)))
        shown = [m for m in msgs if m.sender_id == actor_id or m.deliver_at <= now]
        if role in ("parent", "staff"):
            for m in shown:
                if m.sender_id != actor_id and m.read_at is None:
                    m.read_at = now
        self.db.flush()
        chain = self.directory.school_chain(t.organisation_id)
        return {**self._named(t), "viewer": role,
                "reply_within_school_days": self.setting("comms.reply_within_school_days", chain),
                "messages": [message_json(m, actor_id, now) for m in shown]}

    def my_threads(self, actor_id: UUID, now: datetime) -> list[dict[str, Any]]:
        rows = list(self.db.scalars(select(Thread).where(
            (Thread.parent_id == actor_id) | (Thread.staff_id == actor_id))
            .order_by(Thread.created_at.desc()).limit(200)))
        out = []
        for t in rows:
            try:
                self._participant(actor_id, t.id)
            except NotFound:
                continue  # a revoked parent link or membership: no longer theirs
            unread = self.db.scalar(select(func.count()).select_from(Message).where(
                Message.thread_id == t.id, Message.sender_id != actor_id,
                Message.deliver_at <= now, Message.read_at.is_(None)))
            out.append((t, int(unread or 0)))
        return [{**self._named(t), "unread": n, "mine_as": "parent" if t.parent_id == actor_id
                 else "staff"} for t, n in out]

    def _named(self, t: Thread) -> dict[str, Any]:
        """A thread with the names both sides already know: the child's, and who is writing."""
        labels = self.directory.staff_labels([t.staff_id, t.parent_id])
        # A parent is known to the school by a sign-in email, which is not a name and is not
        # shown around: the screen says "their parent". (A parent who is also staff of the
        # school has the name the school gave them.)
        parent = labels.get(t.parent_id)
        return {**thread_json(t),
                "pupil_name": self.directory.pupil_names(t.organisation_id,
                                                         [t.pupil_id]).get(t.pupil_id),
                "staff_label": labels.get(t.staff_id),
                "parent_label": parent if parent and "@" not in parent else None}

    def school_threads(self, actor_id: UUID, organisation_id: UUID) -> list[dict[str, Any]]:
        """For leaders' oversight: every thread of the school, without message text."""
        chain = self.directory.school_chain(organisation_id)
        if not (self.is_leader(actor_id, organisation_id)
                and self._on("comms.leaders_see_threads", chain)):
            raise NotFound("school")
        rows = list(self.db.scalars(scoped(select(Thread), Thread.organisation_id,
                                           {organisation_id})
                                    .order_by(Thread.created_at.desc()).limit(500)))
        pupils = sorted({t.pupil_id for t in rows}, key=str)
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="b5.school_threads",
                   organisation_id=organisation_id)
        return [self._named(t) for t in rows]

    def close_thread(self, actor_id: UUID, thread_id: UUID, now: datetime) -> Thread:
        t = self._thread(thread_id)
        try:
            _, role = self._participant(actor_id, thread_id)
        except NotFound:
            if not self._leader_may_open(actor_id, t):
                raise
            role = "leader"
        if role == "parent":
            raise Forbidden("staff close conversations; parents can start a new one")
        if t.status == "open":
            t.status, t.closed_at = "closed", now
            self.db.flush()
        return t

    # =========================================================================================
    # The weekly family message
    # =========================================================================================

    def _subject(self, subject: str) -> str:
        if subject not in LOOP_SUBJECTS:
            raise Refused(f"subject must be one of {LOOP_SUBJECTS}")
        return subject

    def build_week(self, actor_id: UUID | None, class_id: UUID, subject: str,
                   now: datetime) -> list[WeeklyMessage]:
        """Draft this week's message for every pupil in the class (idempotent). `actor_id`
        None is the scheduled run."""
        subject = self._subject(subject)
        c = self._require_staff(actor_id, class_id) if actor_id else self._class(class_id)
        chain = self.directory.scope_chain(class_id)
        if not self._on("comms.weekly_message", chain):
            raise Refused("the weekly family message is switched off")
        if self.facts is None:
            raise Refused("weekly facts are not available")
        week = quiet.week_start(now)
        one_at_a_time(self.db, f"weekly:{class_id}:{subject}:{week}")
        pupils = list(self.directory.pupils_in(class_id))
        have = {m.pupil_id: m for m in self.db.scalars(scoped(select(WeeklyMessage).where(
            WeeklyMessage.class_id == class_id, WeeklyMessage.subject == subject,
            WeeklyMessage.week_start == week), WeeklyMessage.organisation_id,
            {c.organisation_id}))}
        todo = [p for p in pupils if p not in have]
        facts = self.facts.week(c.organisation_id, todo, subject, week) if todo else {}
        parents = self.directory.parents_of(todo)
        week_index = week.toordinal() // 7
        for p in todo:
            f = facts.get(p)
            d = weekly.draft(subject, f.worked_on if f else (), f.focus if f else (), week_index)
            m = WeeklyMessage(organisation_id=c.organisation_id, class_id=class_id, pupil_id=p,
                              subject=subject, week_start=week,
                              method_version=weekly.METHOD_VERSION,
                              worked_on=[str(s) for s in d.worked_on],
                              next_steps=[str(s) for s in d.next_steps], home_tip_key=d.tip_key)
            if not parents.get(p):
                m.status, m.skipped_reason = "skipped", "no_family_linked"
            self.db.add(m)
            have[p] = m
        self.db.flush()
        return [have[p] for p in pupils if p in have]

    def class_week(self, actor_id: UUID, class_id: UUID, subject: str,
                   now: datetime) -> dict[str, Any]:
        """The teacher's review screen: every pupil's draft with wording in both languages."""
        subject = self._subject(subject)
        c = self._require_staff(actor_id, class_id)
        week = quiet.week_start(now)
        rows = list(self.db.scalars(scoped(select(WeeklyMessage).where(
            WeeklyMessage.class_id == class_id, WeeklyMessage.subject == subject,
            WeeklyMessage.week_start == week), WeeklyMessage.organisation_id,
            {c.organisation_id})))
        names = self.directory.pupil_names(c.organisation_id, [r.pupil_id for r in rows])
        log_access(self.db, viewer_id=actor_id, pupil_ids=[r.pupil_id for r in rows],
                   what="b5.weekly_review", organisation_id=c.organisation_id)
        labels = self.labels_for(rows)
        chain = self.directory.scope_chain(class_id)
        rows.sort(key=lambda r: names.get(r.pupil_id, ""))
        return {"class_id": str(class_id), "subject": subject, "week_start": week.isoformat(),
                "send_day": self.setting("comms.weekly_message_send_day", chain),
                "tips": [weekly.tip_json(t.key) for t in weekly.tips_for(subject)],
                "messages": [{**weekly_json(r, labels), "pupil_name": names.get(r.pupil_id)}
                             for r in rows]}

    def labels_for(self, rows: Sequence[WeeklyMessage]) -> dict[str, dict[str, object]]:
        ids = {UUID(s) for r in rows for s in (*r.worked_on, *r.next_steps)}
        return self.facts.labels(ids) if (self.facts and ids) else {}

    def _weekly_for_staff(self, actor_id: UUID, message_id: UUID) -> WeeklyMessage:
        m = self.db.get(WeeklyMessage, message_id)
        if m is None or not self.is_staff_of_class(actor_id, m.class_id):
            raise NotFound("weekly message")
        return m

    def edit_weekly(self, actor_id: UUID, message_id: UUID, *, worked_on: Sequence[UUID],
                    next_steps: Sequence[UUID], tip_key: str | None, note: str | None,
                    note_other: str | None = None) -> WeeklyMessage:
        """The teacher may drop drafted standards, pick another tip and add a personal line;
        `note_other` is the same line in the other language (typed, or an AI draft they kept).
        Editing an approved message sends it back to draft (it is approved again)."""
        m = self._weekly_for_staff(actor_id, message_id)
        if m.status == "sent":
            raise Refused("this message has been sent")
        won, nxt = [str(s) for s in worked_on], [str(s) for s in next_steps]
        if not set(won) <= set(m.worked_on) | set(m.next_steps) or not set(nxt) <= set(
                m.worked_on) | set(m.next_steps):
            raise Refused("only standards from this week's learning can be named")
        if tip_key is not None and tip_key not in {t.key for t in weekly.tips_for(m.subject)}:
            raise Refused("unknown tip")
        text = _text(note, "note", WEEKLY_FIELD_MAX, required=False)
        other = _text(note_other, "note", WEEKLY_FIELD_MAX, required=False)
        if other is not None and text is None:
            raise Refused("write the note before its translation")
        source = translate.language_of(text) if text else None
        if other is not None and source is not None and translate.language_of(other) == source:
            raise Refused("the second note must be in the other language")
        if screen.concern(f"{text or ''}\n{other or ''}") is not None:
            raise Refused("a concern belongs with the welfare lead, not the weekly message")
        same_note = source is not None and text == (m.note_ar if source == "ar" else m.note_en)
        same_other = other == (m.note_en if source == "ar" else m.note_ar)
        m.worked_on, m.next_steps, m.home_tip_key = won, nxt, tip_key
        m.note_source = source
        m.note_ar = text if source == "ar" else other
        m.note_en = text if source == "en" else other
        if not (same_note and same_other):
            m.note_ai_drafted = False
        m.edited = True
        self._back_to_draft(m)
        self.db.flush()
        return m

    def _back_to_draft(self, m: WeeklyMessage) -> None:
        if m.status in ("approved", "skipped"):
            m.status, m.approved_by, m.approved_at, m.skipped_reason = "draft", None, None, None

    def draft_weekly_translation(self, actor_id: UUID, message_id: UUID) -> WeeklyMessage:
        """An AI draft of the teacher's note in the other language, so the family reads it in
        their own. It waits in the draft for the teacher to check and approve."""
        m = self._weekly_for_staff(actor_id, message_id)
        if m.status == "sent":
            raise Refused("this message has been sent")
        if m.note_source is None:
            raise Refused("write a note first")
        text = m.note_ar if m.note_source == "ar" else m.note_en
        target = OTHER[m.note_source]
        names = list(self.directory.pupil_names(m.organisation_id, [m.pupil_id]).values())
        out = self._translate(actor_id, m.class_id, text or "", target, names)
        if target == "ar":
            m.note_ar = out[:WEEKLY_FIELD_MAX]
        else:
            m.note_en = out[:WEEKLY_FIELD_MAX]
        m.note_ai_drafted = True
        self._back_to_draft(m)
        self.db.flush()
        return m

    def approve_weekly(self, actor_id: UUID, class_id: UUID, message_ids: Sequence[UUID],
                       now: datetime) -> int:
        """Approve drafts (one, several or the whole class in one tap). Idempotent."""
        c = self._require_staff(actor_id, class_id)
        rows = list(self.db.scalars(scoped(select(WeeklyMessage).where(
            WeeklyMessage.class_id == class_id, WeeklyMessage.id.in_(list(message_ids))),
            WeeklyMessage.organisation_id, {c.organisation_id})))
        if len(rows) != len(set(message_ids)):
            raise NotFound("weekly message")
        n = 0
        for m in rows:
            if m.status == "draft":
                m.status, m.approved_by, m.approved_at = "approved", actor_id, now
                n += 1
        self.db.flush()
        return n

    def skip_weekly(self, actor_id: UUID, message_id: UUID, reason: str) -> WeeklyMessage:
        if reason not in SKIP_REASONS:
            raise Refused(f"reason must be one of {SKIP_REASONS}")
        m = self._weekly_for_staff(actor_id, message_id)
        if m.status == "sent":
            raise Refused("this message has been sent")
        m.status, m.skipped_reason, m.approved_by, m.approved_at = "skipped", reason, None, None
        self.db.flush()
        return m

    def send_due(self, now: datetime) -> int:
        """The scheduled run: send approved messages whose school's send day has come. Only
        approved messages are ever sent. Safe to run again."""
        rows = list(self.db.scalars(select(WeeklyMessage).where(
            WeeklyMessage.status == "approved").order_by(WeeklyMessage.created_at)
            .with_for_update(skip_locked=True)))
        notifier = self._notifier(now)
        sent = 0
        for m in rows:
            chain = self.directory.scope_chain(m.class_id)
            day = str(self.setting("comms.weekly_message_send_day", chain))
            if not quiet.send_day_reached(now, m.week_start, day):
                continue
            parents = list(self.directory.parents_of([m.pupil_id]).get(m.pupil_id, ()))
            if not parents:
                m.status, m.skipped_reason = "skipped", "no_family_linked"
                continue
            for p in parents:
                n, _ = notifier.queue(Recipient(p, m.organisation_id, "parent"),
                                      "b5.weekly_message", {"message_id": str(m.id),
                                                            "pupil_id": str(m.pupil_id)},
                                      Urgency.TIMELY, dedupe_key=f"b5.weekly:{m.id}")
                if self.db.scalar(select(WeeklyRead.id).where(
                        WeeklyRead.message_id == m.id, WeeklyRead.parent_id == p)) is None:
                    self.db.add(WeeklyRead(organisation_id=m.organisation_id, message_id=m.id,
                                           parent_id=p, delivered_at=n.deliver_at))
            m.status, m.sent_at = "sent", now
            sent += 1
        self.db.flush()
        return sent

    def weekly_for_parent(self, parent_id: UUID, pupil_id: UUID,
                          now: datetime) -> list[dict[str, Any]]:
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        reads = {r.message_id: r for r in self.db.scalars(select(WeeklyRead).where(
            WeeklyRead.parent_id == parent_id, WeeklyRead.delivered_at <= now))}
        rows = list(self.db.scalars(select(WeeklyMessage).where(
            WeeklyMessage.pupil_id == pupil_id, WeeklyMessage.status == "sent",
            WeeklyMessage.id.in_(list(reads))).order_by(WeeklyMessage.week_start.desc())
            .limit(40))) if reads else []
        labels = self.labels_for(rows)
        return [{**weekly_json(r, labels, family=True),
                 "read": reads[r.id].read_at is not None} for r in rows]

    def open_weekly(self, parent_id: UUID, message_id: UUID, now: datetime) -> dict[str, Any]:
        r = self.db.scalar(select(WeeklyRead).where(WeeklyRead.message_id == message_id,
                                                    WeeklyRead.parent_id == parent_id,
                                                    WeeklyRead.delivered_at <= now))
        m = self.db.get(WeeklyMessage, message_id)
        if r is None or m is None or not self.directory.is_parent_of(parent_id, m.pupil_id):
            raise NotFound("weekly message")
        if r.read_at is None:
            r.read_at = now
            self.db.flush()
        return {**weekly_json(m, self.labels_for([m]), family=True), "read": True}

    def reach(self, actor_id: UUID, class_id: UUID, week: date | None,
              now: datetime) -> dict[str, Any]:
        """The L2 gate figure for one class and week: families reached (a parent opened the
        message) out of pupils with a linked family. Counts only, never names."""
        c = self._require_staff(actor_id, class_id)
        wk = week or quiet.week_start(now)
        rows = list(self.db.scalars(scoped(select(WeeklyMessage).where(
            WeeklyMessage.class_id == class_id, WeeklyMessage.week_start == wk),
            WeeklyMessage.organisation_id, {c.organisation_id})))
        pupils = set(self.directory.pupils_in(class_id))
        with_family = {p for p, ps in self.directory.parents_of(pupils).items() if ps}
        reached = set(self.db.scalars(select(WeeklyMessage.pupil_id).join(
            WeeklyRead, WeeklyRead.message_id == WeeklyMessage.id).where(
            WeeklyMessage.id.in_([r.id for r in rows]), WeeklyRead.read_at.is_not(None))))
        status: dict[str, int] = {}
        for r in rows:
            status[r.status] = status.get(r.status, 0) + 1
        share = len(reached & with_family) / len(with_family) if with_family else None
        return {"class_id": str(class_id), "week_start": wk.isoformat(), "pupils": len(pupils),
                "families_linked": len(with_family), "families_reached": len(reached),
                "reach_share": round(share, 3) if share is not None else None,
                "gate_share": 0.8, "messages": status}


# ---- views -----------------------------------------------------------------------------------

def notice_json(n: Notice, r: NoticeReceipt | None = None) -> dict[str, Any]:
    return {"id": str(n.id), "class_id": str(n.class_id) if n.class_id else None,
            "audience": n.audience, "title_ar": n.title_ar, "body_ar": n.body_ar,
            "title_en": n.title_en, "body_en": n.body_en, "needs_ack": n.needs_ack,
            "urgent": n.urgent, "published_at": n.published_at.isoformat(),
            "withdrawn": n.withdrawn_at is not None, "read": r is not None,
            "acknowledged": bool(r and r.acknowledged_at)}


def thread_json(t: Thread) -> dict[str, Any]:
    return {"id": str(t.id), "pupil_id": str(t.pupil_id), "parent_id": str(t.parent_id),
            "staff_id": str(t.staff_id), "topic": t.topic, "status": t.status,
            "created_at": t.created_at.isoformat()}


def message_json(m: Message, viewer: UUID, now: datetime) -> dict[str, Any]:
    mine = m.sender_id == viewer
    return {"id": str(m.id), "from": m.sender_role, "mine": mine, "body": m.body,
            "voice_note": m.voice_file_id is not None, "translation": m.translation,
            "translation_language": m.translation_language,
            "translation_kind": m.translation_kind,
            "sent_at": m.sent_at.isoformat(),
            "delivered": m.deliver_at <= now, "deliver_at": m.deliver_at.isoformat(),
            "read": m.read_at is not None if mine else None}


def weekly_json(m: WeeklyMessage, labels: dict[str, dict[str, object]], *,
                family: bool = False) -> dict[str, Any]:
    def lab(ids: Sequence[str]) -> list[dict[str, Any]]:
        return [{"standard_id": s, **{k: v for k, v in labels.get(s, {}).items()
                                      if k in ("code", "text_ar", "text_en", "provenance")}}
                for s in ids]

    out: dict[str, Any] = {
        "id": str(m.id), "pupil_id": str(m.pupil_id), "subject": m.subject,
        "week_start": m.week_start.isoformat(), "worked_on": lab(m.worked_on),
        "next_steps": lab(m.next_steps), "tip": weekly.tip_json(m.home_tip_key),
        "note_ar": m.note_ar, "note_en": m.note_en, "note_source": m.note_source,
        "note_translated_by_ai": m.note_ai_drafted,
        "method_version": m.method_version}
    if not family:
        out.update({"status": m.status, "edited": m.edited, "skipped_reason": m.skipped_reason,
                    "approved_at": m.approved_at.isoformat() if m.approved_at else None})
    return out
