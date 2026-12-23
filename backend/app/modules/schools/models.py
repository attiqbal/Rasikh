"""schools: authorities, organisations, memberships, classes, rosters, pupils, join codes, parent
links, school calendars, and policy setting values, locks and audit (Rasikh WS3, migration r0002).

Every school-owned row carries `organisation_id` and is read through `tenancy.query.scoped()`.
Pupils are stored with a display name and a grade only: no birth date, no email (invariant 8).
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class Authority(Base):
    """A nation (in Qatar, the ministry) or a region or group of schools above a school."""

    __tablename__ = "schools_authorities"
    __table_args__ = (
        CheckConstraint("level in (1, 2)", name="level"),
        CheckConstraint("kind in ('nation','region','group')", name="kind"),
        CheckConstraint("(level = 1) = (parent_id is null)", name="parent"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    level: Mapped[int] = mapped_column(SmallInteger)  # tenancy.scopes.Level: 1 nation, 2 region
    kind: Mapped[str] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(120))
    name_ar: Mapped[str | None] = mapped_column(String(120))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_authorities.id"), index=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Organisation(Base):
    """A private school. Region, curriculum type, school type and voucher status are reference
    data, set by Rasikh staff at onboarding, so national figures can be grouped fairly."""

    __tablename__ = "schools_organisations"
    __table_args__ = (CheckConstraint("school_type in ('private')", name="school_type"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(160))
    name_ar: Mapped[str | None] = mapped_column(String(160))
    nation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("schools_authorities.id"),
                                                 index=True)
    region_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_authorities.id"), index=True)
    curriculum_type: Mapped[str] = mapped_column(String(16))
    school_type: Mapped[str] = mapped_column(String(16), default="private",
                                             server_default="private")
    voucher: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # The school is the data controller for its pupils' data; Rasikh processes it for them.
    controller_name: Mapped[str] = mapped_column(String(200))
    timezone: Mapped[str] = mapped_column(String(40), default="Asia/Qatar",
                                          server_default="Asia/Qatar")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class MembershipRow(Base):
    """tenancy.Membership, stored. `organisation_id` is the school, or the authority for
    authority roles. Revoked rows stay for the record."""

    __tablename__ = "schools_memberships"
    __table_args__ = (
        CheckConstraint("scope_level between 1 and 4", name="scope_level"),
        CheckConstraint(
            "role in ('authority_admin','school_admin','school_leader','teacher','welfare_team',"
            "'parent','pupil')", name="role"),
        Index("uq_schools_memberships_active", "person_id", "role", "scope_id", unique=True,
              postgresql_where=text("revoked_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    person_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    role: Mapped[str] = mapped_column(String(16))
    scope_level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    granted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    display_name: Mapped[str | None] = mapped_column(String(80))  # as the school shows them
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SchoolClass(Base):
    __tablename__ = "schools_classes"
    __table_args__ = (CheckConstraint("grade between 0 and 12", name="grade"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    grade: Mapped[int] = mapped_column(SmallInteger)  # 0 = KG; age is handled as a grade
    academic_year: Mapped[str] = mapped_column(String(9))  # "2026-2027"
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Pupil(Base):
    """A pupil of one school. Signs in with a school-issued username and secret (no email).
    `generated` pupils are demo data. A real pupil cannot sign in until a parent's consent is
    recorded (`consent_status` 'given'); generated pupils need none ('not_needed')."""

    __tablename__ = "schools_pupils"
    __table_args__ = (
        CheckConstraint("consent_status in ('not_needed','pending','given','withdrawn')",
                        name="consent_status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), unique=True)
    username: Mapped[str] = mapped_column(String(24), unique=True)
    display_name: Mapped[str] = mapped_column(String(60))
    grade: Mapped[int] = mapped_column(SmallInteger)
    generated: Mapped[bool] = mapped_column(Boolean)
    consent_status: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    # Set when the pupil leaves the school or consent is withdrawn; starts the retention clock.
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PupilConsent(Base):
    """Append-only record of a parent's consent for a real pupil, given or withdrawn (a trigger
    blocks edits). Method: the linked parent confirmed in the app, or the school attested that it
    holds a signed form (only where the school's `pupils.consent_method` allows it)."""

    __tablename__ = "schools_pupil_consents"
    __table_args__ = (
        CheckConstraint("action in ('given','withdrawn')", name="action"),
        CheckConstraint("method in ('parent_in_app','school_form')", name="method"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    # No foreign key: the record outlives the pupil row (kept as the consent evidence).
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    action: Mapped[str] = mapped_column(String(10))
    method: Mapped[str] = mapped_column(String(14))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    reference: Mapped[str | None] = mapped_column(String(80))  # the school's form reference
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class RosterEntry(Base):
    __tablename__ = "schools_roster"

    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), primary_key=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), primary_key=True, index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    added_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ExpectedPupil(Base):
    """A name the teacher expects in a class. A join request with the class code and a matching
    name is approved without waiting for the teacher (a roster match)."""

    __tablename__ = "schools_expected_pupils"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    match_name: Mapped[str] = mapped_column(String(60))  # normalised display name
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    claimed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)  # the pupil id


class JoinCode(Base):
    """A class code. Only a hash is stored; codes expire and can be revoked."""

    __tablename__ = "schools_join_codes"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JoinRequest(Base):
    """A pupil asking to join a class with its code. The device that asked keeps a secret
    `ticket` and collects a new sign-in once the request is approved (once only). The sign-in
    secret is made at collection, so it is never stored."""

    __tablename__ = "schools_join_requests"
    __table_args__ = (
        CheckConstraint("status in ('pending','approved','refused','collected')",
                        name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    code_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("schools_join_codes.id"))
    display_name: Mapped[str] = mapped_column(String(60))
    ticket_hash: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending")
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("schools_pupils.id"))
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ParentLink(Base):
    """A parent linked to a pupil. Created by the school (no parent self-sign-up)."""

    __tablename__ = "schools_parent_links"
    __table_args__ = (
        Index("uq_schools_parent_links_active", "parent_user_id", "pupil_id", unique=True,
              postgresql_where=text("revoked_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    parent_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Calendar(Base):
    """One level's school year: two semesters, three terms, or a custom list. A locked calendar
    is the one every school below follows."""

    __tablename__ = "schools_calendars"
    __table_args__ = (
        CheckConstraint("scope_level between 1 and 3", name="scope_level"),
        CheckConstraint("structure in ('two_semesters','three_terms','custom')",
                        name="structure"),
        UniqueConstraint("scope_level", "scope_id", "academic_year"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    scope_level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    academic_year: Mapped[str] = mapped_column(String(9))
    structure: Mapped[str] = mapped_column(String(16))
    locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    updated_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    updated_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Term(Base):
    __tablename__ = "schools_terms"
    __table_args__ = (
        CheckConstraint("starts_on <= ends_on", name="dates"),
        UniqueConstraint("calendar_id", "seq"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    calendar_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_calendars.id", ondelete="CASCADE"), index=True)
    seq: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(60))
    name_ar: Mapped[str | None] = mapped_column(String(60))
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date] = mapped_column(Date)


class SettingValue(Base):
    """What one level says about one policy setting (policy.resolve.SettingRecord)."""

    __tablename__ = "schools_setting_values"
    __table_args__ = (
        CheckConstraint("level between 1 and 4", name="level"),
        UniqueConstraint("key", "level", "scope_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    key: Mapped[str] = mapped_column(String(80), index=True)
    level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    # {"v": value} so false and 0 survive JSON; null means "no value, only a lock or range".
    value: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    minimum: Mapped[int | None] = mapped_column(Integer)
    maximum: Mapped[int | None] = mapped_column(Integer)
    choices: Mapped[list[Any] | None] = mapped_column(JSONB)
    updated_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    updated_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class SettingAudit(Base):
    """Append-only: who changed which setting, when, from what to what (a trigger blocks edits)."""

    __tablename__ = "schools_setting_audit"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(80))
    level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    old: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    new: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    reason: Mapped[str | None] = mapped_column(String(300))
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


Index("ix_schools_setting_audit_scope", SettingAudit.key, SettingAudit.level,
      SettingAudit.scope_id, SettingAudit.at)
