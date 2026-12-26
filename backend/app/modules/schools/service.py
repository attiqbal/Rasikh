"""Service interface of schools. Other modules use this file only.

The types and the `SchoolsService` protocol were WS0's interface; `Schools` implements it and the
operations the schools API needs. Every method that reads or changes school data takes an `Actor`
and checks it (invariant 7); school-owned rows are read through `tenancy.query.scoped()`.
"""

import secrets
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, normalise_email
from app.modules.policy import loader
from app.modules.policy.catalogue import LANGUAGE_PUPIL_SWITCH
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import ChangeRefused, Resolved
from app.modules.policy.store import ScopeChain, SettingChange
from app.modules.schools import calendar, models
from app.modules.schools.access import SCHOOL_GRANTABLE, Actor
from app.modules.schools.settings import (
    AI_HELP,
    CONSENT_METHOD,
    JOIN_CODE_DAYS,
    REAL_PUPILS_ENABLED,
)
from app.modules.schools.store import DbSettingStore, UnknownScope, chain_for
from app.modules.tenancy.memberships import Membership, MembershipError, Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

CURRICULUM_TYPES = ("national", "british", "american", "ib", "indian", "french", "other")
PUPIL_EMAIL_DOMAIN = "pupils.rasikh.invalid"  # never deliverable; pupils have no email
# Easy to read aloud and copy: no 0/o, 1/l/i.
_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
JOIN_REQUEST_DAYS = 7
MAX_GENERATED = 40



SCHOOL_TZ = ZoneInfo("Asia/Qatar")  # school-local clock for quiet hours


def in_quiet_hours(now: datetime, start_hour: int, end_hour: int) -> bool:
    """Whether `now` falls in quiet hours on the school's clock; they may cross midnight."""
    h = now.astimezone(SCHOOL_TZ).time()
    start, end = time(start_hour), time(end_hour)
    return (h >= start or h < end) if start > end else start <= h < end

class SchoolType(StrEnum):
    PRIVATE = "private"  # Rasikh serves private schools only (plan, 6 Dec)


@dataclass(frozen=True)
class Organisation:
    id: UUID
    name: str
    region_id: UUID | None
    curriculum_type: str  # reference data, e.g. "national", "british", "american", "ib"
    school_type: SchoolType
    voucher: bool  # takes the government education voucher
    nation_id: UUID | None = None
    name_ar: str | None = None
    controller_name: str | None = None  # the school is the data controller


@dataclass(frozen=True)
class SchoolClass:
    id: UUID
    organisation_id: UUID
    name: str
    grade: int
    academic_year: str = ""


class SchoolsService(Protocol):
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...


class NotFound(LookupError):
    """Also raised when the actor may not see the thing, so ids cannot be probed."""


class Forbidden(PermissionError):
    pass


class Invalid(ValueError):
    pass


class Locked(Invalid):
    """A higher level has locked this."""


class NotYet(Invalid):
    """Switched off by policy for now (e.g. real pupils before the authority permits them)."""


class ConsentPending(Forbidden):
    """A real pupil whose parent has not consented yet (or has withdrawn consent)."""


@dataclass(frozen=True)
class IssuedSignIn:
    pupil_id: UUID
    display_name: str
    username: str
    secret: str  # shown once, to the teacher or the joining device; only a hash is kept


def _now() -> datetime:
    return datetime.now(UTC)


def _token(n: int) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(n))


def _norm_name(raw: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", raw).casefold().split())


def _clean_name(raw: str, field: str = "name", max_len: int = 60) -> str:
    name = " ".join(raw.split())
    if not name or len(name) > max_len:
        raise Invalid(f"Enter a {field} of 1 to {max_len} characters.")
    return name


PUPIL_NAME_MAX = 30


def _pupil_name(raw: str) -> str:
    """Data minimisation for real pupils: a first name and an initial is enough. Anything that
    looks like contact details or an id number is refused."""
    name = _clean_name(raw, max_len=PUPIL_NAME_MAX)
    if any(c.isdigit() for c in name) or "@" in name:
        raise Invalid("Use a first name and an initial only, with no numbers.")
    return name


def _membership(row: models.MembershipRow) -> Membership:
    return Membership(row.person_id, row.organisation_id, Role(row.role), Level(row.scope_level),
                      row.scope_id)


def _org(row: models.Organisation) -> Organisation:
    return Organisation(row.id, row.name, row.region_id, row.curriculum_type,
                        SchoolType(row.school_type), row.voucher, row.nation_id, row.name_ar,
                        row.controller_name)


def _class(row: models.SchoolClass) -> SchoolClass:
    return SchoolClass(row.id, row.organisation_id, row.name, row.grade, row.academic_year)


class Directory:
    """tenancy.MembershipDirectory over schools_memberships."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        rows = self.db.scalars(select(models.MembershipRow).where(
            models.MembershipRow.person_id == person_id,
            models.MembershipRow.revoked_at.is_(None)))
        return [_membership(r) for r in rows]


class Schools:
    def __init__(self, db: Session, identity: IdentityService) -> None:
        self.db, self.identity = db, identity
        self.store = DbSettingStore(db)
        self.directory = Directory(db)

    def actor(self, user: User) -> Actor:
        return Actor(user.id, user.role == "admin", self.directory.memberships_for(user.id))

    # ---- WS0 SchoolsService (internal reads for other modules; no actor) ------------------
    def organisation(self, organisation_id: UUID) -> Organisation | None:
        row = self.db.get(models.Organisation, organisation_id)
        return None if row is None else _org(row)

    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]:
        stmt = scoped(select(models.SchoolClass), models.SchoolClass.organisation_id,
                      {organisation_id}).where(models.SchoolClass.archived_at.is_(None))
        return [_class(r) for r in self.db.scalars(stmt.order_by(models.SchoolClass.grade,
                                                                 models.SchoolClass.name))]

    def scope_chain(self, class_id: UUID) -> ScopeChain:
        try:
            return chain_for(self.db, Level.CLASS, class_id)
        except UnknownScope as e:
            raise NotFound from e

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        klass = self._class_row(class_id)
        stmt = scoped(select(models.RosterEntry.pupil_id), models.RosterEntry.organisation_id,
                      {klass.organisation_id}).where(models.RosterEntry.class_id == class_id)
        return list(self.db.scalars(stmt))

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        try:
            return chain_for(self.db, Level.SCHOOL, organisation_id)
        except UnknownScope as e:
            raise NotFound from e

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        """Person ids of the class's assigned teachers (for WS5 reports)."""
        klass = self._class_row(class_id)
        stmt = scoped(select(models.MembershipRow.person_id),
                      models.MembershipRow.organisation_id, {klass.organisation_id}).where(
            models.MembershipRow.scope_id == class_id,
            models.MembershipRow.role == Role.TEACHER.value,
            models.MembershipRow.revoked_at.is_(None))
        return sorted(set(self.db.scalars(stmt)), key=str)

    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]:
        """The classes a pupil is on the roster of (not archived), for their home screen and
        their parent's."""
        pupil = self.db.get(models.Pupil, pupil_id)
        if pupil is None:
            return []
        stmt = scoped(select(models.SchoolClass), models.SchoolClass.organisation_id,
                      {pupil.organisation_id}).join(
            models.RosterEntry, models.RosterEntry.class_id == models.SchoolClass.id).where(
            models.RosterEntry.pupil_id == pupil_id, models.SchoolClass.archived_at.is_(None))
        return [_class(r) for r in self.db.scalars(stmt.order_by(models.SchoolClass.name))]

    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]:
        """Display names of this school's pupils (for WS5 reports inside the school)."""
        ids = list(set(pupil_ids))
        if not ids:
            return {}
        stmt = scoped(select(models.Pupil.id, models.Pupil.display_name),
                      models.Pupil.organisation_id, {organisation_id}).where(
            models.Pupil.id.in_(ids))
        return {i: n for i, n in self.db.execute(stmt)}

    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]:
        """How staff are named to families and colleagues: the name their school gave them, else
        their sign-in email."""
        ids = list(set(person_ids))
        if not ids:
            return {}
        out = {i: e for i, e in self.db.execute(select(User.id, User.email)
                                                .where(User.id.in_(ids)))}
        named = select(models.MembershipRow.person_id, models.MembershipRow.display_name).where(
            models.MembershipRow.person_id.in_(ids),
            models.MembershipRow.display_name.is_not(None)).order_by(
                models.MembershipRow.revoked_at.is_(None), models.MembershipRow.created_at)
        out.update({i: n for i, n in self.db.execute(named) if n})  # a current role wins
        return out

    def own_name(self, user_id: UUID) -> str | None:
        """The name a school knows this person by (a pupil's name, or the name a school gave a
        member of staff), for their own account badge. None for anyone else: a sign-in email
        or a school-issued username is not a name."""
        pupil = self.pupil_of(user_id)
        if pupil is not None:
            return pupil.display_name
        label = self.staff_labels([user_id]).get(user_id)
        return label if label and "@" not in label else None

    # ---- Rasikh staff: authorities, schools, first admins --------------------------------
    def _staff_only(self, actor: Actor) -> None:
        if not actor.is_staff:
            raise Forbidden("Only Rasikh staff can do this.")

    def staff_directory(self, actor: Actor) -> dict[str, list[dict[str, object]]]:
        """Authorities and schools with the people who run them, for Rasikh staff only."""
        self._staff_only(actor)
        admins: dict[UUID, list[str]] = {}
        for scope, email in self.db.execute(
                select(models.MembershipRow.scope_id, User.email)
                .join(User, User.id == models.MembershipRow.person_id)
                .where(models.MembershipRow.revoked_at.is_(None),
                       models.MembershipRow.role.in_(
                           (Role.AUTHORITY_ADMIN.value, Role.SCHOOL_ADMIN.value)))
                .order_by(User.email)):
            admins.setdefault(scope, []).append(email)
        authorities = self.db.scalars(select(models.Authority).order_by(
            models.Authority.level, models.Authority.name))
        schools = self.db.scalars(select(models.Organisation).order_by(models.Organisation.name))
        return {
            "authorities": [{
                "id": str(a.id), "level": Level(a.level).name.lower(), "kind": a.kind,
                "name": a.name, "name_ar": a.name_ar,
                "parent_id": str(a.parent_id) if a.parent_id else None,
                "admins": admins.get(a.id, [])} for a in authorities],
            "schools": [{
                "id": str(o.id), "name": o.name, "name_ar": o.name_ar,
                "nation_id": str(o.nation_id) if o.nation_id else None,
                "region_id": str(o.region_id) if o.region_id else None,
                "curriculum_type": o.curriculum_type, "voucher": o.voucher,
                "data_controller": o.controller_name,
                "admins": admins.get(o.id, [])} for o in schools],
        }

    def schools_in_nation(self, nation_id: UUID) -> Sequence[Organisation]:
        """Every school under a nation. Internal: the caller authorises."""
        return [_org(r) for r in self.db.scalars(select(models.Organisation).where(
            models.Organisation.nation_id == nation_id).order_by(models.Organisation.name))]

    def authority_names(self, ids: Iterable[UUID]) -> dict[UUID, tuple[str, str]]:
        """English and Arabic names of authorities; one name stands in for a missing other."""
        return {a.id: (a.name, a.name_ar or a.name) for a in self.db.scalars(
            select(models.Authority).where(models.Authority.id.in_(list(ids))))}

    def emails_of(self, ids: set[UUID]) -> dict[UUID, str]:
        """Who made a change, for people who may see that change. Pupils have no email."""
        if not ids:
            return {}
        return {i: e for i, e in self.db.execute(
            select(User.id, User.email).where(User.id.in_(ids))) if e}

    def create_authority(self, actor: Actor, *, level: Level, kind: str, name: str,
                         name_ar: str | None = None, parent_id: UUID | None = None
                         ) -> models.Authority:
        self._staff_only(actor)
        if level is Level.NATION:
            if kind != "nation" or parent_id is not None:
                raise Invalid("A nation has kind 'nation' and no parent.")
        elif level is Level.REGION:
            if kind not in ("region", "group"):
                raise Invalid("A region-level authority is a region or a group.")
            parent = self.db.get(models.Authority, parent_id) if parent_id else None
            if parent is None or parent.level != Level.NATION:
                raise Invalid("A region or group belongs to a nation.")
        else:
            raise Invalid("Authorities are nations, regions or groups.")
        row = models.Authority(level=int(level), kind=kind, name=_clean_name(name, max_len=120),
                               name_ar=name_ar, parent_id=parent_id)
        self.db.add(row)
        self.db.flush()
        audit.record(self.db, actor.person_id, "authority_created", "schools_authority",
                     str(row.id), {"level": int(level), "kind": kind})
        return row

    def create_organisation(self, actor: Actor, *, name: str, nation_id: UUID,
                            region_id: UUID | None, curriculum_type: str, voucher: bool,
                            controller_name: str, name_ar: str | None = None,
                            timezone: str = "Asia/Qatar") -> Organisation:
        self._staff_only(actor)
        nation = self.db.get(models.Authority, nation_id)
        if nation is None or nation.level != Level.NATION:
            raise Invalid("Choose the school's nation.")
        if region_id is not None:
            region = self.db.get(models.Authority, region_id)
            if region is None or region.level != Level.REGION or region.parent_id != nation_id:
                raise Invalid("The region or group must belong to the school's nation.")
        if curriculum_type not in CURRICULUM_TYPES:
            raise Invalid(f"Curriculum type is one of {', '.join(CURRICULUM_TYPES)}.")
        row = models.Organisation(
            name=_clean_name(name, max_len=160), name_ar=name_ar, nation_id=nation_id,
            region_id=region_id, curriculum_type=curriculum_type, school_type="private",
            voucher=voucher, controller_name=_clean_name(controller_name, "controller name", 200),
            timezone=timezone)
        self.db.add(row)
        self.db.flush()
        audit.record(self.db, actor.person_id, "school_created", "schools_organisation",
                     str(row.id), {"curriculum_type": curriculum_type, "voucher": voucher})
        return _org(row)

    def update_reference_data(self, actor: Actor, org_id: UUID, *,
                              region_id: UUID | None | str = "keep",
                              curriculum_type: str | None = None,
                              voucher: bool | None = None) -> Organisation:
        """Region, curriculum and voucher group national figures, so only Rasikh staff change
        them (on the school's or authority's word), and every change is audited."""
        self._staff_only(actor)
        row = self.db.get(models.Organisation, org_id)
        if row is None:
            raise NotFound
        before = {"region_id": str(row.region_id), "curriculum_type": row.curriculum_type,
                  "voucher": row.voucher}
        if region_id != "keep":
            if region_id is not None:
                region = self.db.get(models.Authority, region_id)
                if region is None or region.level != Level.REGION \
                        or region.parent_id != row.nation_id:
                    raise Invalid("The region or group must belong to the school's nation.")
            row.region_id = region_id  # type: ignore[assignment]
        if curriculum_type is not None:
            if curriculum_type not in CURRICULUM_TYPES:
                raise Invalid(f"Curriculum type is one of {', '.join(CURRICULUM_TYPES)}.")
            row.curriculum_type = curriculum_type
        if voucher is not None:
            row.voucher = voucher
        after = {"region_id": str(row.region_id), "curriculum_type": row.curriculum_type,
                 "voucher": row.voucher}
        if after != before:
            audit.record(self.db, actor.person_id, "school_reference_data", "schools_organisation",
                         str(row.id), {"before": before, "after": after})
        self.db.flush()
        return _org(row)

    def _user_by_email(self, email: str) -> User:
        try:
            address = normalise_email(email)
        except ValueError as e:
            raise Invalid("Enter a valid email address.") from e
        user = self.db.scalar(select(User).where(func.lower(User.email) == address))
        if user is None or user.status in ("suspended", "closed"):
            raise Invalid("No active Rasikh account uses that email. Ask them to sign up first.")
        if user.email.endswith("@" + PUPIL_EMAIL_DOMAIN):
            raise Invalid("A pupil sign-in cannot hold a staff or parent role.")
        return user

    def _grant(self, actor: Actor, person: User, org_id: UUID, role: Role, level: Level,
               scope_id: UUID) -> models.MembershipRow:
        try:
            Membership(person.id, org_id, role, level, scope_id)
        except MembershipError as e:
            raise Invalid(str(e)) from e
        existing = self.db.scalar(select(models.MembershipRow).where(
            models.MembershipRow.person_id == person.id, models.MembershipRow.role == role.value,
            models.MembershipRow.scope_id == scope_id,
            models.MembershipRow.revoked_at.is_(None)))
        if existing is not None:
            return existing  # idempotent (invariant 6)
        row = models.MembershipRow(person_id=person.id, organisation_id=org_id, role=role.value,
                                   scope_level=int(level), scope_id=scope_id,
                                   granted_by=actor.person_id)
        self.db.add(row)
        self.db.flush()
        audit.record(self.db, actor.person_id, "membership_granted", "schools_membership",
                     str(row.id), {"role": role.value, "scope_level": int(level),
                                   "scope_id": str(scope_id)})
        return row

    def grant_authority_admin(self, actor: Actor, email: str, authority_id: UUID
                              ) -> models.MembershipRow:
        """Only Rasikh staff create authority admins (plan, WS3)."""
        self._staff_only(actor)
        auth = self.db.get(models.Authority, authority_id)
        if auth is None:
            raise NotFound
        return self._grant(actor, self._user_by_email(email), auth.id, Role.AUTHORITY_ADMIN,
                           Level(auth.level), auth.id)

    # ---- school staff -----------------------------------------------------------------
    def _school(self, actor: Actor, org_id: UUID, *, manage: bool = False,
                lead: bool = False, rasikh_staff_ok: bool = False) -> models.Organisation:
        row = self.db.get(models.Organisation, org_id)
        if row is None:
            raise NotFound
        if manage:
            # Rasikh staff only ever grant a school's first admins; they never see its pupils.
            ok = actor.manages_school(org_id) or (rasikh_staff_ok and actor.is_staff)
        elif lead:
            ok = actor.leads_school(org_id)
        else:
            ok = actor.is_staff_of(org_id)
        if not ok:
            raise NotFound
        return row

    def school_view(self, actor: Actor, org_id: UUID) -> Organisation:
        return _org(self._school(actor, org_id))

    def grant_staff(self, actor: Actor, org_id: UUID, email: str, role: Role,
                    name: str | None = None) -> models.MembershipRow:
        """School admins grant staff roles; Rasikh staff may grant a school's first admin. A name
        is how the school wants this person shown; giving it again changes it."""
        self._school(actor, org_id, manage=True, rasikh_staff_ok=True)
        if role not in SCHOOL_GRANTABLE:
            raise Invalid("Schools grant admin, leader, teacher and welfare team roles.")
        row = self._grant(actor, self._user_by_email(email), org_id, role, Level.SCHOOL, org_id)
        if name and (clean := " ".join(name.split())[:80]) and clean != row.display_name:
            row.display_name = clean
            audit.record(self.db, actor.person_id, "staff_named", "schools_membership",
                         str(row.id), {})
            self.db.flush()
        return row

    def staff(self, actor: Actor, org_id: UUID) -> list[tuple[models.MembershipRow, str]]:
        self._school(actor, org_id, lead=True)
        rows = self.db.execute(
            scoped(select(models.MembershipRow, User.email), models.MembershipRow.organisation_id,
                   {org_id})
            .join(User, User.id == models.MembershipRow.person_id)
            .where(models.MembershipRow.revoked_at.is_(None),
                   models.MembershipRow.role.in_([r.value for r in SCHOOL_GRANTABLE]))
            .order_by(models.MembershipRow.role, User.email))
        return [(m, e) for m, e in rows]

    def revoke_membership(self, actor: Actor, org_id: UUID, membership_id: UUID) -> None:
        self._school(actor, org_id, manage=True)
        row = self.db.scalar(scoped(select(models.MembershipRow),
                                    models.MembershipRow.organisation_id, {org_id})
                             .where(models.MembershipRow.id == membership_id))
        if row is None or Role(row.role) not in SCHOOL_GRANTABLE:
            raise NotFound
        if row.revoked_at is not None:
            return
        if row.person_id == actor.person_id and Role(row.role) is Role.SCHOOL_ADMIN:
            raise Invalid("Ask another school admin to remove your admin role.")
        row.revoked_at = _now()
        # A teacher leaving the school also leaves its classes.
        if Role(row.role) is Role.TEACHER:
            for m in self.db.scalars(select(models.MembershipRow).where(
                    models.MembershipRow.person_id == row.person_id,
                    models.MembershipRow.organisation_id == org_id,
                    models.MembershipRow.role == Role.TEACHER.value,
                    models.MembershipRow.scope_level == int(Level.CLASS),
                    models.MembershipRow.revoked_at.is_(None))):
                m.revoked_at = row.revoked_at
        audit.record(self.db, actor.person_id, "membership_revoked", "schools_membership",
                     str(row.id), {"role": row.role})
        self.db.flush()

    # ---- classes ----------------------------------------------------------------------
    def _class_row(self, class_id: UUID) -> models.SchoolClass:
        row = self.db.get(models.SchoolClass, class_id)
        if row is None or row.archived_at is not None:
            raise NotFound
        return row

    def class_for(self, actor: Actor, class_id: UUID, *, manage: bool = False
                  ) -> models.SchoolClass:
        row = self._class_row(class_id)
        ok = (actor.manages_school(row.organisation_id) if manage
              else actor.sees_class(row.organisation_id, row.id))
        if not ok:
            raise NotFound
        return row

    def create_class(self, actor: Actor, org_id: UUID, name: str, grade: int,
                     academic_year: str) -> SchoolClass:
        self._school(actor, org_id, manage=True)
        if not 0 <= grade <= 12:
            raise Invalid("Grade is 0 (KG) to 12.")
        try:
            calendar.year_bounds(academic_year)
        except calendar.CalendarError as e:
            raise Invalid(str(e)) from e
        row = models.SchoolClass(organisation_id=org_id, name=_clean_name(name, max_len=80),
                                 grade=grade, academic_year=academic_year)
        self.db.add(row)
        self.db.flush()
        return _class(row)

    def visible_classes(self, actor: Actor, org_id: UUID) -> list[SchoolClass]:
        """Leaders see every class; a teacher sees only the classes they are assigned to."""
        self._school(actor, org_id)
        all_classes = self.classes(org_id)
        if actor.leads_school(org_id):
            return list(all_classes)
        return [c for c in all_classes if actor.teaches(c.id)]

    def assign_teacher(self, actor: Actor, class_id: UUID, email: str) -> models.MembershipRow:
        klass = self.class_for(actor, class_id, manage=True)
        person = self._user_by_email(email)
        if not Actor(person.id, False, self.directory.memberships_for(person.id)).has(
                Role.TEACHER, klass.organisation_id):
            raise Invalid("Add them as a teacher of the school first.")
        return self._grant(actor, person, klass.organisation_id, Role.TEACHER, Level.CLASS,
                           klass.id)

    def class_teachers(self, actor: Actor, class_id: UUID) -> list[tuple[UUID, str, str | None]]:
        """The class's teachers: membership id, sign-in email, and the name the school gave
        them (None when it has not named them yet)."""
        klass = self.class_for(actor, class_id)
        rows = self.db.execute(
            scoped(select(models.MembershipRow.id, User.email, User.id),
                   models.MembershipRow.organisation_id, {klass.organisation_id})
            .join(User, User.id == models.MembershipRow.person_id)
            .where(models.MembershipRow.scope_id == klass.id,
                   models.MembershipRow.role == Role.TEACHER.value,
                   models.MembershipRow.revoked_at.is_(None)).order_by(User.email)).all()
        names = self.staff_labels([person for _, _, person in rows])
        return [(i, e, names[person] if names.get(person, e) != e else None)
                for i, e, person in rows]

    def unassign_teacher(self, actor: Actor, class_id: UUID, membership_id: UUID) -> None:
        klass = self.class_for(actor, class_id, manage=True)
        row = self.db.scalar(scoped(select(models.MembershipRow),
                                    models.MembershipRow.organisation_id, {klass.organisation_id})
                             .where(models.MembershipRow.id == membership_id,
                                    models.MembershipRow.scope_id == klass.id))
        if row is None:
            raise NotFound
        if row.revoked_at is None:
            row.revoked_at = _now()
            audit.record(self.db, actor.person_id, "membership_revoked", "schools_membership",
                         str(row.id), {"role": row.role})
            self.db.flush()

    # ---- pupils -----------------------------------------------------------------------
    def roster(self, actor: Actor, class_id: UUID) -> list[models.Pupil]:
        klass = self.class_for(actor, class_id)
        stmt = (scoped(select(models.Pupil), models.Pupil.organisation_id,
                       {klass.organisation_id})
                .join(models.RosterEntry, models.RosterEntry.pupil_id == models.Pupil.id)
                .where(models.RosterEntry.class_id == class_id, models.Pupil.left_at.is_(None))
                .order_by(models.Pupil.display_name))
        return list(self.db.scalars(stmt))

    def _new_pupil(self, klass: models.SchoolClass, display_name: str, *, generated: bool,
                   ) -> tuple[models.Pupil, str]:
        if not generated:
            self._real_pupils_allowed(klass.organisation_id)
            display_name = _pupil_name(display_name)
        for _ in range(10):
            username = "r" + _token(7)
            if self.db.scalar(select(models.Pupil.id).where(
                    models.Pupil.username == username)) is None:
                break
        else:  # pragma: no cover - 31^7 usernames
            raise RuntimeError("could not find a free username")
        secret = f"{_token(4)}-{_token(4)}"
        user = User(email=f"{username}@{PUPIL_EMAIL_DOMAIN}",
                    password_hash=security.hash_password(secret), role="student",
                    account_type="learner",
                    # A real pupil cannot sign in until a parent's consent is recorded.
                    status="active" if generated else "pending", email_verified_at=_now())
        self.db.add(user)
        self.db.flush()
        pupil = models.Pupil(organisation_id=klass.organisation_id, user_id=user.id,
                             username=username, display_name=display_name, grade=klass.grade,
                             generated=generated,
                             consent_status="not_needed" if generated else "pending")
        self.db.add(pupil)
        self.db.flush()
        self.db.add(models.RosterEntry(class_id=klass.id, pupil_id=pupil.id,
                                       organisation_id=klass.organisation_id))
        self.db.add(models.MembershipRow(
            person_id=user.id, organisation_id=klass.organisation_id, role=Role.PUPIL.value,
            scope_level=int(Level.CLASS), scope_id=klass.id))
        self.db.flush()
        return pupil, secret

    def add_generated_pupils(self, actor: Actor, class_id: UUID, count: int
                             ) -> list[IssuedSignIn]:
        """Demo pupils for pilots and tests, clearly marked as generated."""
        klass = self.class_for(actor, class_id)
        if not 1 <= count <= MAX_GENERATED:
            raise Invalid(f"Add 1 to {MAX_GENERATED} generated pupils at a time.")
        have = len(self.pupils_in(class_id))
        out = []
        for i in range(count):
            pupil, secret = self._new_pupil(klass, f"Generated pupil {have + i + 1}",
                                            generated=True)
            out.append(IssuedSignIn(pupil.id, pupil.display_name, pupil.username, secret))
        audit.record(self.db, actor.person_id, "generated_pupils_added", "schools_class",
                     str(klass.id), {"count": count})
        return out

    def add_pupils(self, actor: Actor, class_id: UUID, names: Sequence[str]
                   ) -> list[IssuedSignIn]:
        """Real pupils added by their teacher (young pupils rarely type a class code). Each one
        can sign in only after a parent's consent is recorded."""
        klass = self.class_for(actor, class_id)
        if not 1 <= len(names) <= MAX_GENERATED:
            raise Invalid(f"Add 1 to {MAX_GENERATED} pupils at a time.")
        self._real_pupils_allowed(klass.organisation_id)
        clean = [_pupil_name(n) for n in names]
        out = []
        for name in clean:
            pupil, secret = self._new_pupil(klass, name, generated=False)
            out.append(IssuedSignIn(pupil.id, pupil.display_name, pupil.username, secret))
        audit.record(self.db, actor.person_id, "real_pupils_added", "schools_class",
                     str(klass.id), {"count": len(out)})
        return out

    def _pupil_for_teacher(self, actor: Actor, pupil_id: UUID) -> models.Pupil:
        pupil = self.db.get(models.Pupil, pupil_id)
        if pupil is None or pupil.left_at is not None:
            raise NotFound
        if actor.leads_school(pupil.organisation_id):
            return pupil
        classes = self.db.scalars(select(models.RosterEntry.class_id).where(
            models.RosterEntry.pupil_id == pupil.id))
        if not any(actor.teaches(c) for c in classes):
            raise NotFound
        return pupil

    def reset_sign_in(self, actor: Actor, pupil_id: UUID) -> IssuedSignIn:
        """A teacher of the pupil's class (or a school leader) issues a new secret. Every reset
        is audited and signs the pupil out everywhere."""
        pupil = self._pupil_for_teacher(actor, pupil_id)
        secret = f"{_token(4)}-{_token(4)}"
        user = self._pupil_user(pupil)
        user.password_hash = security.hash_password(secret)
        self.identity.revoke_all_sessions(user.id)
        audit.record(self.db, actor.person_id, "pupil_sign_in_reset", "schools_pupil",
                     str(pupil.id), None)
        self.db.flush()
        return IssuedSignIn(pupil.id, pupil.display_name, pupil.username, secret)

    def _pupil_user(self, pupil: models.Pupil) -> User:
        user = self.db.get(User, pupil.user_id)
        if user is None:  # pragma: no cover - foreign key
            raise NotFound
        return user

    def pupil_sign_in(self, username: str, secret: str) -> User:
        """Check a pupil's school-issued username and secret. Callers rate-limit."""
        pupil = self.db.scalar(select(models.Pupil).where(
            models.Pupil.username == username.strip().lower()))
        user = self.db.get(User, pupil.user_id) if pupil is not None else None
        ok = security.verify_password(user.password_hash if user else None, secret.strip())
        if not ok or pupil is None or user is None or pupil.left_at is not None \
                or user.status in ("suspended", "closed"):
            raise Forbidden("That username and secret do not match.")
        if not pupil.generated and not self._permit_covers(pupil.organisation_id):
            raise ConsentPending("Your school cannot open Rasikh to pupils yet. Ask your "
                                 "teacher.")
        if pupil.consent_status not in ("not_needed", "given") or user.status != "active":
            raise ConsentPending("Your school is waiting for a parent's consent. Ask your "
                                 "teacher.")
        return user

    # ---- B10 (Rasikh 2031): read a live pupil by id, for badges and exam prep -----------
    def live_pupil(self, pupil_id: UUID) -> models.Pupil | None:
        """The pupil row if the pupil has not left; no actor check (callers check access)."""
        pupil = self.db.get(models.Pupil, pupil_id)
        return pupil if pupil is not None and pupil.left_at is None else None

    def pupil_of(self, user_id: UUID) -> models.Pupil | None:
        return self.db.scalar(select(models.Pupil).where(models.Pupil.user_id == user_id,
                                                         models.Pupil.left_at.is_(None)))

    def _real_pupils_allowed(self, org_id: UUID) -> None:
        chain = chain_for(self.db, Level.SCHOOL, org_id)
        if self.store.resolve(REAL_PUPILS_ENABLED.key, chain).value is not True:
            raise NotYet("This school does not enrol real pupils yet. Its authority must permit "
                         "it and the school must switch it on. Use generated pupils for now.")
        if not self._permit_covers(org_id):
            raise NotYet("Real pupils need the NCSA permission for children's data (PDPPL "
                         "Article 16) to be recorded first. Use generated pupils for now.")

    def _permit_covers(self, org_id: UUID) -> bool:
        """B0 hard gate (DATA-1): a valid special-nature permit covers this school."""
        from app.modules.privacy import permits

        org = self.db.get(models.Organisation, org_id)
        return org is not None and permits.covering(
            self.db, org.id, org.nation_id, org.region_id) is not None

    def leave(self, actor: Actor, pupil_id: UUID) -> None:
        """The pupil has left the school: sign-in stops now, and the data is erased after the
        school's retention period (`privacy.pupil_retention_days_after_leaving`)."""
        pupil = self.db.get(models.Pupil, pupil_id)
        if pupil is None or not actor.leads_school(pupil.organisation_id):
            raise NotFound
        if pupil.left_at is not None:
            return
        self._stop(pupil)
        audit.record(self.db, actor.person_id, "pupil_left", "schools_pupil", str(pupil.id), None)
        self.db.flush()

    def _stop(self, pupil: models.Pupil) -> None:
        pupil.left_at = _now()
        user = self._pupil_user(pupil)
        user.status = "suspended"
        self.identity.revoke_all_sessions(user.id)
        for m in self.db.scalars(select(models.MembershipRow).where(
                models.MembershipRow.person_id == user.id,
                models.MembershipRow.revoked_at.is_(None))):
            m.revoked_at = pupil.left_at

    # ---- parental consent for real pupils ----------------------------------------------
    def _record_consent(self, pupil: models.Pupil, action: str, method: str, actor_id: UUID,
                        reference: str | None = None) -> str:
        if pupil.generated:
            raise Invalid("Generated pupils need no consent.")
        if pupil.consent_status == action or (action == "given" and pupil.left_at is not None):
            return str(pupil.consent_status)  # idempotent; a departed pupil cannot be revived
        self.db.add(models.PupilConsent(pupil_id=pupil.id, organisation_id=pupil.organisation_id,
                                        action=action, method=method, actor_id=actor_id,
                                        reference=reference))
        pupil.consent_status = action
        if action == "given":
            self._pupil_user(pupil).status = "active"
        else:
            # Withdrawn: sign-in stops now and the data is erased at the next nightly run.
            self._stop(pupil)
        audit.record(self.db, actor_id, f"pupil_consent_{action}", "schools_pupil",
                     str(pupil.id), {"method": method})
        self.db.flush()
        return action

    def _linked_child(self, parent_id: UUID, pupil_id: UUID) -> models.Pupil:
        pupil = self.db.scalar(
            select(models.Pupil).join(models.ParentLink,
                                      models.ParentLink.pupil_id == models.Pupil.id)
            .where(models.Pupil.id == pupil_id, models.ParentLink.parent_user_id == parent_id,
                   models.ParentLink.revoked_at.is_(None)))
        if pupil is None:
            raise NotFound
        return pupil

    def parent_consent(self, parent_id: UUID, pupil_id: UUID, give: bool) -> str:
        """A parent the school linked to this pupil gives or withdraws consent in the app."""
        pupil = self._linked_child(parent_id, pupil_id)
        return self._record_consent(pupil, "given" if give else "withdrawn", "parent_in_app",
                                    parent_id)

    def school_consent(self, actor: Actor, pupil_id: UUID, give: bool,
                       reference: str | None) -> str:
        """A school admin records consent from a signed form (only where the school's consent
        method allows forms), or records a withdrawal a parent made to the school."""
        pupil = self.db.get(models.Pupil, pupil_id)
        if pupil is None or not actor.manages_school(pupil.organisation_id):
            raise NotFound
        if give:
            chain = chain_for(self.db, Level.SCHOOL, pupil.organisation_id)
            if self.store.resolve(CONSENT_METHOD.key, chain).value != "school_form":
                raise Invalid("Consent for this school is given by the parent in the app.")
            if not reference or not reference.strip():
                raise Invalid("Enter the reference of the signed consent form.")
        return self._record_consent(pupil, "given" if give else "withdrawn", "school_form",
                                    actor.person_id, reference.strip() if reference else None)

    # ---- joining with a class code -----------------------------------------------------
    def create_join_code(self, actor: Actor, class_id: UUID) -> tuple[str, datetime]:
        klass = self.class_for(actor, class_id)
        days = self.store.resolve(JOIN_CODE_DAYS.key,
                                  chain_for(self.db, Level.SCHOOL, klass.organisation_id)).value
        if not isinstance(days, int):  # pragma: no cover - the registry types it
            raise TypeError(JOIN_CODE_DAYS.key)
        code = _token(8).upper()
        expires = _now() + timedelta(days=days)
        self.db.add(models.JoinCode(organisation_id=klass.organisation_id, class_id=klass.id,
                                    code_hash=security.token_hash(code),
                                    created_by=actor.person_id, expires_at=expires))
        audit.record(self.db, actor.person_id, "join_code_created", "schools_class",
                     str(klass.id), {"expires_at": expires.isoformat()})
        self.db.flush()
        return code, expires

    def revoke_join_codes(self, actor: Actor, class_id: UUID) -> int:
        klass = self.class_for(actor, class_id)
        n = 0
        for row in self.db.scalars(select(models.JoinCode).where(
                models.JoinCode.class_id == klass.id, models.JoinCode.revoked_at.is_(None))):
            row.revoked_at = _now()
            n += 1
        self.db.flush()
        return n

    def add_expected(self, actor: Actor, class_id: UUID, names: Sequence[str]) -> int:
        klass = self.class_for(actor, class_id)
        for raw in names:
            self.db.add(models.ExpectedPupil(
                organisation_id=klass.organisation_id, class_id=klass.id,
                match_name=_norm_name(_clean_name(raw)), created_by=actor.person_id))
        self.db.flush()
        return len(names)

    def request_join(self, code: str, display_name: str) -> tuple[str, str]:
        """A pupil asks to join with a class code. Returns (ticket, status). Approved at once on
        a roster match; otherwise a teacher decides. No email is collected."""
        row = self.db.scalar(select(models.JoinCode).where(
            models.JoinCode.code_hash == security.token_hash(code.strip().upper())))
        if row is None or row.revoked_at is not None or row.expires_at <= _now():
            raise Forbidden("That class code is not valid. Ask your teacher for a new one.")
        self._real_pupils_allowed(row.organisation_id)
        name = _pupil_name(display_name)
        ticket = security.new_token()
        req = models.JoinRequest(organisation_id=row.organisation_id, class_id=row.class_id,
                                 code_id=row.id, display_name=name,
                                 ticket_hash=security.token_hash(ticket),
                                 expires_at=_now() + timedelta(days=JOIN_REQUEST_DAYS))
        self.db.add(req)
        self.db.flush()
        match = self.db.scalar(select(models.ExpectedPupil).where(
            models.ExpectedPupil.class_id == row.class_id,
            models.ExpectedPupil.match_name == _norm_name(name),
            models.ExpectedPupil.claimed_by.is_(None)).with_for_update())
        if match is not None:
            pupil = self._approve(req, None)
            match.claimed_by = pupil.id
            self.db.flush()
        return ticket, req.status

    def join_requests(self, actor: Actor, class_id: UUID) -> list[models.JoinRequest]:
        klass = self.class_for(actor, class_id)
        stmt = (scoped(select(models.JoinRequest), models.JoinRequest.organisation_id,
                       {klass.organisation_id})
                .where(models.JoinRequest.class_id == class_id,
                       models.JoinRequest.status == "pending",
                       models.JoinRequest.expires_at > _now())
                .order_by(models.JoinRequest.created_at))
        return list(self.db.scalars(stmt))

    def _approve(self, req: models.JoinRequest, actor_id: UUID | None) -> models.Pupil:
        klass = self._class_row(req.class_id)
        pupil, _ = self._new_pupil(klass, req.display_name, generated=False)
        req.status, req.pupil_id = "approved", pupil.id
        req.decided_by, req.decided_at = actor_id, _now()
        audit.record(self.db, actor_id, "join_approved", "schools_join_request", str(req.id),
                     {"roster_match": actor_id is None})
        return pupil

    def decide_join(self, actor: Actor, class_id: UUID, request_id: UUID, approve: bool) -> str:
        klass = self.class_for(actor, class_id)
        req = self.db.scalar(scoped(select(models.JoinRequest),
                                    models.JoinRequest.organisation_id, {klass.organisation_id})
                             .where(models.JoinRequest.id == request_id,
                                    models.JoinRequest.class_id == klass.id).with_for_update())
        if req is None:
            raise NotFound
        if req.status != "pending":
            want = "approved" if approve else "refused"
            if req.status == want or (approve and req.status == "collected"):
                return str(req.status)  # idempotent
            raise Invalid(f"This request was already {req.status}.")
        if approve:
            self._approve(req, actor.person_id)
        else:
            req.status, req.decided_by, req.decided_at = "refused", actor.person_id, _now()
        self.db.flush()
        return str(req.status)

    def collect_join(self, ticket: str) -> tuple[str, IssuedSignIn | None]:
        """The joining device asks how its request went; once approved it receives the sign-in,
        once only. The secret is made now, so it is never stored."""
        req = self.db.scalar(select(models.JoinRequest).where(
            models.JoinRequest.ticket_hash == security.token_hash(ticket)).with_for_update())
        if req is None or (req.status == "pending" and req.expires_at <= _now()):
            raise NotFound
        if req.status != "approved" or req.pupil_id is None:
            return req.status, None
        pupil = self.db.get(models.Pupil, req.pupil_id)
        if pupil is None:  # pragma: no cover - foreign key
            raise NotFound
        user = self._pupil_user(pupil)
        secret = f"{_token(4)}-{_token(4)}"
        user.password_hash = security.hash_password(secret)
        req.status = "collected"
        self.db.flush()
        return "collected", IssuedSignIn(pupil.id, pupil.display_name, pupil.username, secret)

    # ---- parents ----------------------------------------------------------------------
    def link_parent(self, actor: Actor, org_id: UUID, email: str, pupil_id: UUID
                    ) -> models.ParentLink:
        """The school creates or verifies parent links; parents cannot link themselves."""
        self._school(actor, org_id, manage=True)
        pupil = self.db.scalar(scoped(select(models.Pupil), models.Pupil.organisation_id,
                                      {org_id}).where(models.Pupil.id == pupil_id))
        if pupil is None:
            raise NotFound
        parent = self._user_by_email(email)
        existing = self.db.scalar(select(models.ParentLink).where(
            models.ParentLink.parent_user_id == parent.id,
            models.ParentLink.pupil_id == pupil.id, models.ParentLink.revoked_at.is_(None)))
        if existing is not None:
            return existing
        self._grant(actor, parent, org_id, Role.PARENT, Level.SCHOOL, org_id)
        link = models.ParentLink(organisation_id=org_id, parent_user_id=parent.id,
                                 pupil_id=pupil.id, created_by=actor.person_id)
        self.db.add(link)
        self.db.flush()
        audit.record(self.db, actor.person_id, "parent_linked", "schools_parent_link",
                     str(link.id), None)
        return link

    def parent_links(self, actor: Actor, class_id: UUID) -> list[tuple[models.ParentLink, str]]:
        """Active parent links of the class's pupils with the parent's email, for the class's
        staff: the admin who manages links and the teacher who writes to a family."""
        klass = self.class_for(actor, class_id)
        ids = [p.id for p in self.roster(actor, class_id)]
        stmt = (scoped(select(models.ParentLink, User.email), models.ParentLink.organisation_id,
                       {klass.organisation_id})
                .join(User, User.id == models.ParentLink.parent_user_id)
                .where(models.ParentLink.pupil_id.in_(ids),
                       models.ParentLink.revoked_at.is_(None))
                .order_by(models.ParentLink.created_at, models.ParentLink.id))
        return [(link, email) for link, email in self.db.execute(stmt)]

    def unlink_parent(self, actor: Actor, org_id: UUID, link_id: UUID) -> None:
        """End a parent's link (a mistake, or a court order). Idempotent. Their parent role at
        the school ends with their last link there, so nothing about the child stays open."""
        self._school(actor, org_id, manage=True)
        link = self.db.scalar(scoped(select(models.ParentLink), models.ParentLink.organisation_id,
                                     {org_id}).where(models.ParentLink.id == link_id))
        if link is None:
            raise NotFound
        if link.revoked_at is not None:
            return
        link.revoked_at = _now()
        self.db.flush()
        left = self.db.scalar(scoped(select(models.ParentLink.id),
                                     models.ParentLink.organisation_id, {org_id})
                              .where(models.ParentLink.parent_user_id == link.parent_user_id,
                                     models.ParentLink.revoked_at.is_(None)).limit(1))
        if left is None:
            for m in self.db.scalars(select(models.MembershipRow).where(
                    models.MembershipRow.person_id == link.parent_user_id,
                    models.MembershipRow.organisation_id == org_id,
                    models.MembershipRow.role == Role.PARENT.value,
                    models.MembershipRow.revoked_at.is_(None))):
                m.revoked_at = link.revoked_at
        audit.record(self.db, actor.person_id, "parent_unlinked", "schools_parent_link",
                     str(link.id), None)
        self.db.flush()

    # --- b2031/B4: used by roster_import (OneRoster enrolments of an existing pupil) ---
    def enrol_pupil(self, actor: Actor, class_id: UUID, pupil_id: UUID) -> bool:
        """Put an existing pupil of the same school on another class's roster. Idempotent:
        False when they are already on it."""
        klass = self.class_for(actor, class_id, manage=True)
        pupil = self.db.scalar(scoped(select(models.Pupil), models.Pupil.organisation_id,
                                      {klass.organisation_id}).where(models.Pupil.id == pupil_id))
        if pupil is None or pupil.left_at is not None:
            raise NotFound
        if self.db.get(models.RosterEntry, (klass.id, pupil.id)) is not None:
            return False
        self.db.add(models.RosterEntry(class_id=klass.id, pupil_id=pupil.id,
                                       organisation_id=klass.organisation_id))
        self.db.add(models.MembershipRow(
            person_id=pupil.user_id, organisation_id=klass.organisation_id,
            role=Role.PUPIL.value, scope_level=int(Level.CLASS), scope_id=klass.id))
        self.db.flush()
        return True

    # Picture sign-in on a classroom device (identity.class_sign_in). The device stands in for
    # the teacher's actor, so these read only the class it was set up for.
    def class_on_device(self, class_id: UUID) -> models.SchoolClass:
        return self._class_row(class_id)

    def pupils_for_device(self, class_id: UUID) -> list[models.Pupil]:
        """Pupils of the class who may sign in now: on the roster, not left, consent in place."""
        klass = self._class_row(class_id)
        return list(self.db.scalars(
            scoped(select(models.Pupil), models.Pupil.organisation_id, {klass.organisation_id})
            .join(models.RosterEntry, models.RosterEntry.pupil_id == models.Pupil.id)
            .join(User, User.id == models.Pupil.user_id)
            .where(models.RosterEntry.class_id == class_id, models.Pupil.left_at.is_(None),
                   models.Pupil.consent_status.in_(("not_needed", "given")),
                   User.status == "active")
            .order_by(models.Pupil.display_name)))

    def pupil_user_for_device(self, class_id: UUID, pupil_id: UUID) -> tuple[models.Pupil, User]:
        pupil = next((p for p in self.pupils_for_device(class_id) if p.id == pupil_id), None)
        if pupil is None:
            raise NotFound
        return pupil, self._pupil_user(pupil)
    # --- end B4 ---

    def children_of(self, parent_id: UUID) -> list[models.Pupil]:
        return list(self.db.scalars(
            select(models.Pupil).join(models.ParentLink,
                                      models.ParentLink.pupil_id == models.Pupil.id)
            .where(models.ParentLink.parent_user_id == parent_id,
                   models.ParentLink.revoked_at.is_(None), models.Pupil.left_at.is_(None))
            .order_by(models.Pupil.display_name)))

    # ---- B8 (Rasikh 2031): begin ----
    def parents_of_school(self, organisation_id: UUID, pupil_ids: Iterable[UUID]
                   ) -> dict[UUID, list[UUID]]:
        """Active parent links of this school's pupils (identity user ids), for notices that
        must reach families, such as a school closure (B8)."""
        ids = list(set(pupil_ids))
        if not ids:
            return {}
        stmt = scoped(select(models.ParentLink.pupil_id, models.ParentLink.parent_user_id),
                      models.ParentLink.organisation_id, {organisation_id}).where(
            models.ParentLink.pupil_id.in_(ids), models.ParentLink.revoked_at.is_(None))
        out: dict[UUID, list[UUID]] = {}
        for pupil, parent in self.db.execute(stmt):
            out.setdefault(pupil, []).append(parent)
        return out
    # ---- B8 (Rasikh 2031): end ----

    # ---- authorities: aggregates only -------------------------------------------------
    def _authority(self, actor: Actor, authority_id: UUID) -> models.Authority:
        auth = self.db.get(models.Authority, authority_id)
        if auth is None:
            raise NotFound
        scopes = actor.authority_scopes()
        if auth.id not in scopes and (auth.parent_id is None or auth.parent_id not in scopes):
            raise NotFound
        return auth

    def authority_overview(self, actor: Actor, authority_id: UUID) -> list[dict[str, object]]:
        """Schools under an authority with counts only: no pupil or staff names leave a school."""
        auth = self._authority(actor, authority_id)
        col = (models.Organisation.nation_id if auth.level == Level.NATION
               else models.Organisation.region_id)
        out: list[dict[str, object]] = []
        for org in self.db.scalars(select(models.Organisation).where(col == auth.id)
                                   .order_by(models.Organisation.name)):
            classes = self.db.scalar(select(func.count()).select_from(models.SchoolClass).where(
                models.SchoolClass.organisation_id == org.id,
                models.SchoolClass.archived_at.is_(None))) or 0
            out.append({"id": str(org.id), "name": org.name, "name_ar": org.name_ar,
                        "region_id": str(org.region_id) if org.region_id else None,
                        "curriculum_type": org.curriculum_type, "voucher": org.voucher,
                        "classes": classes})
        return out

    # ---- policy settings --------------------------------------------------------------
    def may_set(self, actor: Actor, level: Level, scope_id: UUID) -> bool:
        """Authorities set nation and region; school admins and leaders their school; teachers
        their classes (and school leaders every class)."""
        if level in (Level.NATION, Level.REGION):
            auth = self.db.get(models.Authority, scope_id)
            if auth is None or auth.level != level:
                return False
            scopes = actor.authority_scopes()
            return auth.id in scopes or (auth.parent_id is not None and auth.parent_id in scopes)
        if level is Level.SCHOOL:
            return actor.leads_school(scope_id)
        if level is Level.CLASS:
            klass = self.db.get(models.SchoolClass, scope_id)
            return klass is not None and actor.sees_class(klass.organisation_id, klass.id)
        return False

    def may_read(self, actor: Actor, level: Level, scope_id: UUID) -> bool:
        if self.may_set(actor, level, scope_id):
            return True
        return level is Level.SCHOOL and actor.is_staff_of(scope_id)

    def settings_view(self, actor: Actor, level: Level, scope_id: UUID
                      ) -> tuple[ScopeChain, list[Resolved], dict[str, models.SettingValue]]:
        if not self.may_read(actor, level, scope_id):
            raise NotFound
        chain = chain_for(self.db, level, scope_id)
        own = {r.key: r for r in self.db.scalars(select(models.SettingValue).where(
            models.SettingValue.level == int(level), models.SettingValue.scope_id == scope_id))}
        return chain, self.store.resolve_all(chain), own

    def set_setting(self, actor: Actor, key: str, level: Level, scope_id: UUID,
                    value: Value | None, *, locked: bool = False, minimum: int | None = None,
                    maximum: int | None = None, choices: tuple[Value, ...] | None = None,
                    reason: str | None = None) -> SettingChange:
        if key not in REGISTRY:
            raise NotFound
        if not self.may_set(actor, level, scope_id):
            raise NotFound
        try:
            return self.store.write(key, level, scope_id, value, locked=locked,
                                    actor_id=actor.person_id, reason=reason, minimum=minimum,
                                    maximum=maximum, choices=choices)
        except ChangeRefused as e:
            raise Invalid(str(e)) from e

    def setting_history(self, actor: Actor, key: str, level: Level, scope_id: UUID
                        ) -> Sequence[SettingChange]:
        if key not in REGISTRY or not self.may_set(actor, level, scope_id):
            raise NotFound
        return self.store.history(key, level, scope_id)

    def language_switch_allowed(self, user_id: UUID) -> bool:
        """False only for a pupil whose school (or authority) has switched
        language.pupils_can_switch off. Staff, parents and other accounts may always switch."""
        pupil = self.pupil_of(user_id)
        if pupil is None:
            return True
        chain = chain_for(self.db, Level.SCHOOL, pupil.organisation_id)
        return self.store.resolve(LANGUAGE_PUPIL_SWITCH.key, chain).value is True

    def ai_help_allowed(self, user_id: UUID) -> bool:
        """False for a pupil unless their school (or its authority) switched
        `pupils.ai_help_enabled` on. Any feature that sends a pupil's words to an AI checks
        this first (the tutor, AI-drafted feedback). Not a pupil: True."""
        pupil = self.pupil_of(user_id)
        if pupil is None:
            return True
        chain = chain_for(self.db, Level.SCHOOL, pupil.organisation_id)
        return self.store.resolve(AI_HELP.key, chain).value is True

    def experience_for(self, user_id: UUID, now: datetime) -> dict[str, Any]:
        """The display settings the web app honours for this person (item 27), resolved at
        their school: the pupil's school, else the first school they work at, else the
        authority they work for, else the defaults. Quiet hours are the pupils'
        (`wellbeing.*`) for a pupil and the adults' (`comms.adult_*`) for everyone else;
        `quiet_now` is decided here on server time."""
        loader.load()
        pupil = self.pupil_of(user_id)
        place: tuple[Level, UUID] | None
        if pupil is not None:
            place = (Level.SCHOOL, pupil.organisation_id)
        else:
            # An authority role's organisation is the authority itself, not a school.
            held = sorted(self.directory.memberships_for(user_id),
                          key=lambda m: m.role is Role.AUTHORITY_ADMIN)
            place = next(((m.scope_level, m.scope_id) if m.role is Role.AUTHORITY_ADMIN
                          else (Level.SCHOOL, m.organisation_id) for m in held), None)
        chain = chain_for(self.db, *place) if place is not None else None

        def val(key: str) -> Value:
            if chain is None:
                return REGISTRY.get(key).default
            return self.store.resolve(key, chain).value

        prefix = "wellbeing.quiet_hours" if pupil is not None else "comms.adult_quiet_hours"
        start, end = int(val(f"{prefix}_start") or 0), int(val(f"{prefix}_end") or 0)
        quiet = in_quiet_hours(now, start, end)
        out: dict[str, Any] = {
            "large_type_max_grade": val("experience.large_type_max_grade"),
            "handwriting_recognition": val("experience.handwriting_recognition") is True,
            "quiet_hours": {"start": start, "end": end, "for": "pupil" if pupil else "adult"},
            "quiet_now": quiet}
        if pupil is None:
            out["voice_staff_cloud"] = val("experience.voice_staff_cloud") is True
        else:
            # So an older pupil's home does not ask for a portfolio it can never have.
            out["portfolio_max_grade"] = val("portfolio.max_grade")
        return out

    # ---- calendars --------------------------------------------------------------------
    def set_calendar(self, actor: Actor, level: Level, scope_id: UUID, academic_year: str,
                     structure: str, terms: Sequence[calendar.TermIn], *, locked: bool) -> bool:
        if level is Level.CLASS or not self.may_set(actor, level, scope_id):
            raise NotFound
        chain = chain_for(self.db, level, scope_id)
        try:
            return calendar.write(self.db, chain, level, scope_id, academic_year, structure,
                                  terms, locked=locked, actor_id=actor.person_id)
        except calendar.CalendarLocked as e:
            raise Locked(str(e)) from e
        except calendar.CalendarError as e:
            raise Invalid(str(e)) from e

    def remove_calendar(self, actor: Actor, level: Level, scope_id: UUID,
                        academic_year: str) -> bool:
        if level is Level.CLASS or not self.may_set(actor, level, scope_id):
            raise NotFound
        return calendar.remove(self.db, level, scope_id, academic_year, actor.person_id)

    def calendar_for(self, actor: Actor, level: Level, scope_id: UUID, academic_year: str
                     ) -> calendar.EffectiveCalendar | None:
        if level is Level.CLASS:
            raise NotFound
        member_of_school = level is Level.SCHOOL and any(
            m.organisation_id == scope_id for m in actor.memberships)
        if not (member_of_school or self.may_read(actor, level, scope_id)):
            raise NotFound
        try:
            calendar.year_bounds(academic_year)
        except calendar.CalendarError as e:
            raise Invalid(str(e)) from e
        return calendar.effective(self.db, chain_for(self.db, level, scope_id), academic_year)

    def term_on(self, organisation_id: UUID, day: date) -> calendar.TermOut | None:
        """The school's term or semester on `day` (for WS4 windows and WS5 snapshots)."""
        chain = chain_for(self.db, Level.SCHOOL, organisation_id)
        # A school year runs 1 July to 31 August of the next year, so summer days may sit in two.
        for first in (day.year, day.year - 1):
            cal = calendar.effective(self.db, chain, f"{first}-{first + 1}")
            term = cal.term_on(day) if cal else None
            if term is not None:
                return term
        return None

    # ---- Rasikh 2031 additions (append only; one marked block per stream) ----------------
    # B1: parents to notify about a pupil (attendance notices). Internal read, no actor.
    def parents_of(self, pupil_id: UUID) -> Sequence[UUID]:
        pupil = self.db.get(models.Pupil, pupil_id)
        if pupil is None:
            return []
        stmt = scoped(select(models.ParentLink.parent_user_id),
                      models.ParentLink.organisation_id, {pupil.organisation_id}).where(
            models.ParentLink.pupil_id == pupil_id, models.ParentLink.revoked_at.is_(None))
        return sorted(set(self.db.scalars(stmt)), key=str)

    # --- B5 families and messages (Rasikh 2031): read used by comms and portfolio ---
    def parents_of_many(self, pupil_ids: Iterable[UUID]) -> dict[UUID, list[UUID]]:
        """Active verified parent links of these pupils (the school created them), as parent
        user ids per pupil. Pupils who have left have none."""
        ids = list(set(pupil_ids))
        out: dict[UUID, list[UUID]] = {p: [] for p in ids}
        if not ids:
            return out
        rows = self.db.execute(
            select(models.ParentLink.pupil_id, models.ParentLink.parent_user_id)
            .join(models.Pupil, models.Pupil.id == models.ParentLink.pupil_id)
            .where(models.ParentLink.pupil_id.in_(ids), models.ParentLink.revoked_at.is_(None),
                   models.Pupil.left_at.is_(None))
            .order_by(models.ParentLink.created_at))
        for pupil, parent in rows:
            out[pupil].append(parent)
        return out
    # --- end B5 ---


# --- B5 families and messages (Rasikh 2031): read for the notifier, which has only a session ---
def pupil_by_user(db: Session, user_id: UUID) -> tuple[UUID, UUID] | None:
    """(pupil id, organisation id) of the pupil signing in as `user_id`, if any."""
    row = db.execute(select(models.Pupil.id, models.Pupil.organisation_id).where(
        models.Pupil.user_id == user_id, models.Pupil.left_at.is_(None))).first()
    return None if row is None else (row[0], row[1])
# --- end B5 ---
