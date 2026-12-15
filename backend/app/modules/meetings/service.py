"""Meetings service (B8): the only way other modules and the API use live lessons.

Rules this service keeps (each has a test):
- Authorise by ownership on every call (invariant 7): school admins connect providers; a teacher
  schedules for the classes they teach (leaders and admins for any class in their school); pupils
  and their parents see and join only their own classes' lessons. Anything else is "not found".
- Providers receive the lesson title, its times and the hosting teacher's account, nothing about
  pupils (DATA-4, DATA-12). A title that contains a pupil's name on the roster is refused.
- A provider is used only if the authority and school allow it, the school recorded its processor
  terms (DATA-5), and its secret is set in the secret store (credentials.py).
- Lobby on and nobody before the host, always. Cloud recording only where the authority permits
  it and the school switches it on.
- Attendance is reconcile-v1's proposal until a teacher confirms it. Unmatched provider names are
  cleared on confirmation.
- Server time only (invariant 5); creating calls are idempotent by client key (invariant 6).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.contracts.privacy import log_access
from app.modules.meetings import reconcile as rec
from app.modules.meetings.credentials import (
    Credential,
    CredentialSource,
    EnvCredentials,
    MissingCredential,
    valid_ref,
)
from app.modules.meetings.google_meet import GoogleMeetProvider
from app.modules.meetings.models import (
    RETENTION_DAYS,
    UNMATCHED_DAYS,
    AttendanceLine,
    Connection,
    HostAccount,
    JoinClick,
    Meeting,
)
from app.modules.meetings.ports import Directory, PolicySettings
from app.modules.meetings.provider import (
    KEYS,
    Capability,
    HostLookup,
    JoinInfo,
    JoinRole,
    ManualLinkProvider,
    MeetingArtifact,
    MeetingError,
    MeetingProvider,
    SessionSpec,
)
from app.modules.meetings.reconcile import normalise
from app.modules.meetings.teams import TeamsProvider
from app.modules.meetings.zoom import ZoomProvider
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
MAX_MINUTES = 240
JOIN_EARLY = timedelta(minutes=15)
TITLE_MAX = 120

AdapterFactory = Callable[[str, Credential, HostLookup], MeetingProvider]


class NotFound(LookupError):
    pass


class Forbidden(PermissionError):
    pass


class Refused(ValueError):
    pass


class ProviderUnavailable(RuntimeError):
    """The provider failed or refused; safe to show (no token, no names)."""


def default_adapters(key: str, credential: Credential, hosts: HostLookup) -> MeetingProvider:
    if key == "zoom":
        return ZoomProvider(credential, hosts)
    if key == "teams":
        return TeamsProvider(credential, hosts)
    if key == "meet":
        return GoogleMeetProvider(credential, hosts)
    raise Refused(f"unknown provider {key}")


@dataclass
class MeetingsService:
    db: Session
    directory: Directory
    store: SettingStore
    credentials: CredentialSource = field(default_factory=EnvCredentials)
    adapters: AdapterFactory = default_adapters

    def __post_init__(self) -> None:
        self.settings = PolicySettings(self.store)

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def staff_class(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        """A teacher of the class, or a leader or admin of its school."""
        c = self._class(class_id)
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == class_id:
                    return c
            elif m.scope_level is Level.SCHOOL and m.scope_id == c.organisation_id:
                return c
        raise Forbidden("not staff for this class")

    def school_role(self, actor_id: UUID, org_id: UUID, *roles: Role) -> None:
        if not any(m.organisation_id == org_id and m.role in roles and
                   m.scope_level is Level.SCHOOL for m in self.directory.memberships_for(actor_id)):
            raise Forbidden("not allowed in this school")

    def is_school_staff(self, actor_id: UUID, org_id: UUID) -> bool:
        return any(m.organisation_id == org_id and m.role in STAFF
                   for m in self.directory.memberships_for(actor_id))

    def pupil_class(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not in this class")
        return c

    def parent_child(self, parent_id: UUID, pupil_id: UUID) -> None:
        if pupil_id not in set(self.directory.children_of(parent_id)):
            raise Forbidden("not this parent's child")

    def _meeting(self, meeting_id: UUID) -> Meeting:
        m = self.db.get(Meeting, meeting_id)
        if m is None:
            raise NotFound("meeting")
        return m

    def _staff_meeting(self, actor_id: UUID, meeting_id: UUID) -> tuple[Meeting, SchoolClass]:
        m = self._meeting(meeting_id)
        return m, self.staff_class(actor_id, m.class_id)

    # ---- settings --------------------------------------------------------------------------

    def allowed(self, chain: ScopeChain) -> list[str]:
        return [k for k in self.settings.words("meetings.providers_allowed", chain) if k in KEYS]

    def recording_on(self, chain: ScopeChain) -> bool:
        return self.settings.on("meetings.cloud_recording_enabled", chain)

    # ---- connections (school admins) -------------------------------------------------------

    def connect(self, actor_id: UUID, org_id: UUID, provider: str, *,
                credential_ref: str | None, processor_terms: str, data_region: str,
                now: datetime) -> Connection:
        self.school_role(actor_id, org_id, Role.SCHOOL_ADMIN)
        if provider not in self.allowed(self.directory.school_chain(org_id)):
            raise Refused("this provider is not allowed for this school")
        terms, region = processor_terms.strip(), data_region.strip()
        if not 5 <= len(terms) <= 300 or not 2 <= len(region) <= 60:
            raise Refused("record the provider's processor terms and where it keeps data")
        if provider == "manual":
            credential_ref = None
        else:
            if not credential_ref or not valid_ref(credential_ref):
                raise Refused("name the secret-store entry for this provider's credentials")
            try:
                self.credentials.resolve(credential_ref)
            except MissingCredential as exc:
                raise Refused("the secret for this provider is not set yet") from exc
        row = self.db.scalar(scoped(select(Connection), Connection.organisation_id, {org_id})
                             .where(Connection.provider == provider))
        if row is None:
            row = Connection(organisation_id=org_id, provider=provider, connected_by=actor_id)
            self.db.add(row)
        row.credential_ref, row.status, row.revoked_at = credential_ref, "active", None
        row.processor_terms, row.data_region = terms, region
        row.terms_recorded_by, row.terms_recorded_at = actor_id, now
        self.db.flush()
        audit.record(self.db, actor_id, "meetings_connected", "meetings_connection", str(row.id),
                     {"provider": provider})
        return row

    def revoke(self, actor_id: UUID, org_id: UUID, provider: str, now: datetime) -> None:
        self.school_role(actor_id, org_id, Role.SCHOOL_ADMIN)
        row = self.db.scalar(scoped(select(Connection), Connection.organisation_id, {org_id})
                             .where(Connection.provider == provider))
        if row is None or row.status == "revoked":
            return
        row.status, row.revoked_at = "revoked", now
        self.db.flush()
        audit.record(self.db, actor_id, "meetings_revoked", "meetings_connection", str(row.id),
                     {"provider": provider})

    def connections(self, actor_id: UUID, org_id: UUID) -> list[dict[str, Any]]:
        if not self.is_school_staff(actor_id, org_id):
            raise Forbidden("not staff of this school")
        rows = {r.provider: r for r in self.db.scalars(
            scoped(select(Connection), Connection.organisation_id, {org_id}))}
        out = []
        for key in self.allowed(self.directory.school_chain(org_id)):
            r = rows.get(key)
            out.append({"provider": key, "connected": bool(r and r.status == "active"),
                        "processor_terms": r.processor_terms if r else None,
                        "data_region": r.data_region if r else None,
                        "terms_recorded_at": r.terms_recorded_at.isoformat() if r else None})
        return out

    def set_host_account(self, actor_id: UUID, org_id: UUID, provider: str,
                         host_account: str) -> None:
        """A teacher names the provider account they host from (when not their Rasikh email)."""
        if not self.is_school_staff(actor_id, org_id) or provider not in KEYS:
            raise Forbidden("not staff of this school")
        host_account = host_account.strip()
        if not 3 <= len(host_account) <= 200:
            raise Refused("host account looks wrong")
        row = self.db.scalar(scoped(select(HostAccount), HostAccount.organisation_id, {org_id})
                             .where(HostAccount.person_id == actor_id,
                                    HostAccount.provider == provider))
        if row is None:
            self.db.add(HostAccount(organisation_id=org_id, person_id=actor_id,
                                    provider=provider, host_account=host_account))
        else:
            row.host_account = host_account
        self.db.flush()

    def _host_lookup(self, org_id: UUID, provider: str) -> HostLookup:
        def lookup(person_id: UUID | None) -> str:
            if person_id is None:
                raise Refused("a live lesson needs a hosting teacher")
            row = self.db.scalar(scoped(select(HostAccount.host_account),
                                        HostAccount.organisation_id, {org_id})
                                 .where(HostAccount.person_id == person_id,
                                        HostAccount.provider == provider))
            email = row or self.directory.person_email(person_id)
            if not email:
                raise Refused("set your account for this provider first")
            return email
        return lookup

    def adapter(self, org_id: UUID, provider: str) -> MeetingProvider:
        if provider == "manual":
            return ManualLinkProvider()
        conn = self.db.scalar(scoped(select(Connection), Connection.organisation_id, {org_id})
                              .where(Connection.provider == provider,
                                     Connection.status == "active"))
        if conn is None or conn.credential_ref is None:
            raise Refused("this school has not connected that provider")
        try:
            cred = self.credentials.resolve(conn.credential_ref)
        except MissingCredential as exc:
            raise ProviderUnavailable(f"{provider} is not configured") from exc
        return self.adapters(provider, cred, self._host_lookup(org_id, provider))

    # ---- scheduling (staff of the class) ---------------------------------------------------

    def _title(self, c: SchoolClass, title: str | None) -> str:
        t = " ".join((title or c.name).split())[:TITLE_MAX]
        if not t:
            raise Refused("give the lesson a title")
        words = normalise(t)
        joined = " " + " ".join(words) + " "
        for name in self.directory.pupil_names(c.organisation_id,
                                               self.directory.pupils_in(c.id)).values():
            first = normalise(name)[:1]
            if first and len(first[0]) > 2 and f" {first[0]} " in joined:
                raise Refused("lesson titles go to the video provider: leave pupils' names out")
        return t

    def _spec(self, m_title: str, c: SchoolClass, starts_at: datetime, ends_at: datetime,
              host: UUID, chain: ScopeChain, link: str | None) -> SessionSpec:
        return SessionSpec(title=m_title, starts_at=starts_at, ends_at=ends_at,
                           organisation_id=c.organisation_id, class_id=c.id, host_user_id=host,
                           join_url=link, lobby=True, allow_recording=self.recording_on(chain))

    @staticmethod
    def _check_times(starts_at: datetime, ends_at: datetime, now: datetime) -> None:
        if starts_at.tzinfo is None or ends_at.tzinfo is None:
            raise Refused("times need a time zone")
        if ends_at <= starts_at or ends_at - starts_at > timedelta(minutes=MAX_MINUTES):
            raise Refused(f"a live lesson lasts between 1 and {MAX_MINUTES} minutes")
        if ends_at <= now:
            raise Refused("that time has passed")

    def schedule(self, actor_id: UUID, class_id: UUID, *, provider: str, starts_at: datetime,
                 ends_at: datetime, client_key: str, now: datetime, title: str | None = None,
                 link: str | None = None) -> Meeting:
        c = self.staff_class(actor_id, class_id)
        existing = self.db.scalar(scoped(select(Meeting), Meeting.organisation_id,
                                         {c.organisation_id})
                                  .where(Meeting.class_id == class_id,
                                         Meeting.client_key == client_key))
        if existing is not None:
            return existing
        chain = self.directory.scope_chain(class_id)
        if provider not in self.allowed(chain):
            raise Refused("this provider is not allowed for this class")
        self._check_times(starts_at, ends_at, now)
        t = self._title(c, title)
        spec = self._spec(t, c, starts_at, ends_at, actor_id, chain, link)
        adapter = self.adapter(c.organisation_id, provider)
        try:
            session = adapter.create_session(spec)
        except MeetingError as exc:
            if provider == "manual":
                raise Refused(str(exc)) from exc
            raise ProviderUnavailable(str(exc)) from exc
        conn_id = None if provider == "manual" else self.db.scalar(
            scoped(select(Connection.id), Connection.organisation_id, {c.organisation_id})
            .where(Connection.provider == provider))
        m = Meeting(organisation_id=c.organisation_id, class_id=class_id, provider=provider,
                    connection_id=conn_id, external_id=session.external_id,
                    join_url=session.join_url, title=t, starts_at=starts_at, ends_at=ends_at,
                    record_to_cloud=spec.allow_recording, client_key=client_key,
                    created_by=actor_id)
        self.db.add(m)
        self.db.flush()
        return m

    def reschedule(self, actor_id: UUID, meeting_id: UUID, *, starts_at: datetime,
                   ends_at: datetime, now: datetime, link: str | None = None) -> Meeting:
        m, c = self._staff_meeting(actor_id, meeting_id)
        if m.status != "scheduled":
            raise Refused("this lesson was cancelled")
        self._check_times(starts_at, ends_at, now)
        chain = self.directory.scope_chain(m.class_id)
        use_link = (link or m.join_url) if m.provider == "manual" else None
        spec = self._spec(m.title, c, starts_at, ends_at, m.created_by, chain, use_link)
        try:
            session = self.adapter(m.organisation_id, m.provider).update_session(
                m.external_id, spec)
        except MeetingError as exc:
            raise ProviderUnavailable(str(exc)) from exc
        m.starts_at, m.ends_at = starts_at, ends_at
        m.external_id, m.join_url = session.external_id, session.join_url
        self.db.flush()
        return m

    def cancel(self, actor_id: UUID, meeting_id: UUID, now: datetime) -> Meeting:
        m, _ = self._staff_meeting(actor_id, meeting_id)
        if m.status == "cancelled":
            return m
        if m.provider != "manual":
            try:
                self.adapter(m.organisation_id, m.provider).cancel_session(m.external_id)
            except MeetingError as exc:
                raise ProviderUnavailable(str(exc)) from exc
        m.status, m.cancelled_at = "cancelled", now
        self.db.flush()
        return m

    def cancel_internal(self, meeting_id: UUID, now: datetime) -> None:
        """For continuity: a closure that ends early cancels its future live lessons. The
        caller has already authorised the closure."""
        m = self._meeting(meeting_id)
        if m.status == "cancelled":
            return
        if m.provider != "manual":
            try:
                self.adapter(m.organisation_id, m.provider).cancel_session(m.external_id)
            except (MeetingError, Refused, ProviderUnavailable):
                pass  # the provider room stays but Rasikh no longer links to it
        m.status, m.cancelled_at = "cancelled", now
        self.db.flush()

    # ---- reading and joining ---------------------------------------------------------------

    def for_class(self, class_id: UUID, start: datetime, end: datetime) -> list[Meeting]:
        """Internal read; callers authorise first."""
        c = self._class(class_id)
        return list(self.db.scalars(scoped(select(Meeting), Meeting.organisation_id,
                                           {c.organisation_id})
                                    .where(Meeting.class_id == class_id,
                                           Meeting.starts_at < end, Meeting.ends_at > start)
                                    .order_by(Meeting.starts_at)))

    def class_meetings(self, actor_id: UUID, class_id: UUID, start: datetime,
                       end: datetime) -> list[Meeting]:
        self.staff_class(actor_id, class_id)
        return self.for_class(class_id, start, end)

    def pupil_meetings(self, pupil_id: UUID, class_id: UUID, start: datetime,
                       end: datetime) -> list[Meeting]:
        self.pupil_class(pupil_id, class_id)
        return [m for m in self.for_class(class_id, start, end) if m.status == "scheduled"]

    def host_join(self, actor_id: UUID, meeting_id: UUID) -> JoinInfo:
        m, _ = self._staff_meeting(actor_id, meeting_id)
        if m.status != "scheduled":
            raise Refused("this lesson was cancelled")
        try:
            return self.adapter(m.organisation_id, m.provider).get_join_info(
                m.external_id, JoinRole.HOST)
        except MeetingError as exc:
            raise ProviderUnavailable(str(exc)) from exc

    def join(self, pupil_id: UUID, meeting_id: UUID, now: datetime,
             parent_id: UUID | None = None) -> JoinInfo:
        """A pupil (or their parent, for a young child) opens the lesson through Rasikh. The
        click is recorded with server time; the link is the stored one (no provider call)."""
        m = self._meeting(meeting_id)
        if parent_id is not None:
            self.parent_child(parent_id, pupil_id)
        self.pupil_class(pupil_id, m.class_id)
        if m.status != "scheduled":
            raise Refused("this lesson was cancelled")
        if not m.starts_at - JOIN_EARLY <= now <= m.ends_at:
            raise Refused("this lesson is not open yet" if now < m.starts_at else
                          "this lesson has finished")
        click = self.db.scalar(scoped(select(JoinClick), JoinClick.organisation_id,
                                      {m.organisation_id})
                               .where(JoinClick.meeting_id == m.id,
                                      JoinClick.pupil_id == pupil_id))
        if click is None:
            self.db.add(JoinClick(organisation_id=m.organisation_id, meeting_id=m.id,
                                  pupil_id=pupil_id, first_at=now, last_at=now, clicks=1))
        else:
            click.last_at, click.clicks = now, min(click.clicks + 1, 999)
        self.db.flush()
        return JoinInfo(m.join_url)

    def artifacts(self, actor_id: UUID, meeting_id: UUID) -> Sequence[MeetingArtifact]:
        """Recordings and transcripts, for the class's staff only, and only for lessons that
        were set to record."""
        m, _ = self._staff_meeting(actor_id, meeting_id)
        if not m.record_to_cloud or m.provider == "manual":
            return []
        adapter = self.adapter(m.organisation_id, m.provider)
        if Capability.ARTIFACTS not in adapter.capabilities:
            return []
        try:
            return adapter.list_artifacts(m.external_id)
        except MeetingError as exc:
            raise ProviderUnavailable(str(exc)) from exc

    # ---- attendance (teacher confirms) -----------------------------------------------------

    def reconcile(self, actor_id: UUID, meeting_id: UUID, now: datetime
                  ) -> list[AttendanceLine]:
        m, c = self._staff_meeting(actor_id, meeting_id)
        chain = self.directory.scope_chain(m.class_id)
        if not self.settings.on("meetings.attendance_reconciliation", chain):
            raise Refused("attendance lists are switched off for this school")
        if m.status != "scheduled" or now < m.ends_at:
            raise Refused("attendance can be proposed once the lesson has finished")
        if self._lines(m, confirmed_only=True):
            raise Refused("this lesson's attendance is already confirmed")
        records = []
        hosts: list[str] = []
        if m.provider != "manual":
            adapter = self.adapter(m.organisation_id, m.provider)
            if Capability.ATTENDANCE in adapter.capabilities:
                try:
                    records = list(adapter.get_attendance(m.external_id))
                except MeetingError as exc:
                    raise ProviderUnavailable(str(exc)) from exc
            host = self._host_lookup(m.organisation_id, m.provider)
            for t in {m.created_by, *self.directory.teachers_of(m.class_id)}:
                try:
                    hosts.append(host(t))
                except Refused:
                    pass
        roster = self.directory.pupil_names(c.organisation_id, self.directory.pupils_in(c.id))
        clicked = self.db.scalars(scoped(select(JoinClick.pupil_id), JoinClick.organisation_id,
                                         {m.organisation_id})
                                  .where(JoinClick.meeting_id == m.id))
        minutes = round((m.ends_at - m.starts_at).total_seconds() / 60)
        proposed = rec.reconcile(roster, clicked, records, lesson_minutes=minutes,
                                 host_accounts=hosts)
        self.db.execute(delete(AttendanceLine).where(AttendanceLine.meeting_id == m.id,
                                                     AttendanceLine.status == "proposed"))
        for p in proposed:
            self.db.add(AttendanceLine(
                organisation_id=m.organisation_id, meeting_id=m.id, pupil_id=p.pupil_id,
                unmatched_label=p.label, minutes=p.minutes, sources=p.sources,
                present=p.present, status="proposed", method_version=rec.VERSION))
        self.db.flush()
        return self.attendance(actor_id, meeting_id)

    def _lines(self, m: Meeting, confirmed_only: bool = False) -> list[AttendanceLine]:
        stmt = scoped(select(AttendanceLine), AttendanceLine.organisation_id,
                      {m.organisation_id}).where(AttendanceLine.meeting_id == m.id)
        if confirmed_only:
            stmt = stmt.where(AttendanceLine.status == "confirmed")
        return list(self.db.scalars(stmt.order_by(AttendanceLine.unmatched_label.nulls_first())))

    def attendance(self, actor_id: UUID, meeting_id: UUID) -> list[AttendanceLine]:
        m, _ = self._staff_meeting(actor_id, meeting_id)
        lines = self._lines(m)
        log_access(self.db, viewer_id=actor_id,
                   pupil_ids=[ln.pupil_id for ln in lines if ln.pupil_id],
                   what="b8.attendance", organisation_id=m.organisation_id, object_id=m.id)
        return lines

    def confirm(self, actor_id: UUID, meeting_id: UUID, present: Mapping[UUID, bool],
                now: datetime) -> list[AttendanceLine]:
        """The teacher's word is final: `present` overrides the proposal for the pupils it
        names. Unmatched provider rows are dropped, so their names are not kept. Confirming
        again changes nothing (idempotent)."""
        m, c = self._staff_meeting(actor_id, meeting_id)
        lines = self._lines(m)
        if not lines:
            raise Refused("propose the attendance first")
        if all(ln.status == "confirmed" for ln in lines):
            return lines
        roster = set(self.directory.pupils_in(c.id))
        unknown = set(present) - roster
        if unknown:
            raise Refused("some pupils are not in this class")
        for ln in lines:
            if ln.pupil_id is None:
                self.db.delete(ln)
                continue
            if ln.pupil_id in present:
                ln.present = present[ln.pupil_id]
                if "teacher" not in ln.sources:
                    ln.sources = [*ln.sources, "teacher"]
            ln.status, ln.decided_by, ln.decided_at = "confirmed", actor_id, now
        self.db.flush()
        return self._lines(m)

    def presence_on(self, pupil_ids: Sequence[UUID], class_id: UUID, start: datetime,
                    end: datetime) -> set[UUID]:
        """Internal read for continuity's reachability check: pupils who opened, or were
        confirmed present at, a live lesson of the class in the window."""
        ids = [m.id for m in self.for_class(class_id, start, end)]
        if not ids:
            return set()
        org = self._class(class_id).organisation_id
        clicked = set(self.db.scalars(scoped(select(JoinClick.pupil_id),
                                             JoinClick.organisation_id, {org})
                                      .where(JoinClick.meeting_id.in_(ids),
                                             JoinClick.pupil_id.in_(list(pupil_ids)))))
        confirmed = set(self.db.scalars(scoped(select(AttendanceLine.pupil_id),
                                               AttendanceLine.organisation_id, {org})
                                        .where(AttendanceLine.meeting_id.in_(ids),
                                               AttendanceLine.status == "confirmed",
                                               AttendanceLine.present.is_(True))))
        return {p for p in clicked | confirmed if p is not None}


# ---- retention and PDPPL (registered in models.py) ------------------------------------------

def _count(result: object) -> int:
    return int(getattr(result, "rowcount", 0) or 0)


def purge_expired(db: Session, now: datetime) -> int:
    """Nightly: join clicks older than the retention period, and unmatched provider names
    that no teacher confirmed in time."""
    old = select(Meeting.id).where(Meeting.ends_at < now - timedelta(days=RETENTION_DAYS))
    n = _count(db.execute(delete(JoinClick).where(JoinClick.meeting_id.in_(old))))
    stale = select(Meeting.id).where(Meeting.ends_at < now - timedelta(days=UNMATCHED_DAYS))
    n += _count(db.execute(delete(AttendanceLine).where(AttendanceLine.meeting_id.in_(stale),
                                                        AttendanceLine.pupil_id.is_(None))))
    return n
