"""interop tables (migration r0023). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

What is deliberately not stored: LTI id tokens, platform names of people, agent request bodies
or query strings, and agent tokens in clear (only an Argon2 hash and a short prefix).
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
PUPIL = "schools_pupils.id"
EVIDENCE_SOURCES = "('teacher','supervised','oral','project')"  # never 'practice' (ADR 0003)


# ---- LTI 1.3 ----------------------------------------------------------------------------------

class LtiPlatform(Base):
    """An LMS (Moodle, Canvas, Teams, Schoology...) a school registered to launch Rasikh."""

    __tablename__ = "interop_lti_platforms"
    __table_args__ = (
        UniqueConstraint("issuer", "client_id", name="uq_interop_lti_platforms_issuer_client"),
        CheckConstraint("status in ('active','disabled')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    name: Mapped[str] = mapped_column(String(80))
    issuer: Mapped[str] = mapped_column(String(255))
    client_id: Mapped[str] = mapped_column(String(255))
    deployment_ids: Mapped[list[str]] = mapped_column(JSONB)
    auth_login_url: Mapped[str] = mapped_column(String(500))
    jwks_url: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), default="active", server_default="active")
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class LtiLoginState(Base):
    """One OIDC login initiation: the state and nonce Rasikh sent to the platform, used once.
    After a verified launch it carries a one-time hand-off code (hashed) that the web app swaps
    for a session, or, for a person not linked yet, for linking after they sign in. Rows are
    short-lived and purged; `subject` is kept only until the hand-off is used or expires."""

    __tablename__ = "interop_lti_login_states"

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    platform_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("interop_lti_platforms.id", ondelete="CASCADE"), index=True)
    nonce: Mapped[str] = mapped_column(String(64), unique=True)
    target_link_uri: Mapped[str] = mapped_column(String(500))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    handoff_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    handoff_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    handoff_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    person_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"))
    subject: Mapped[str | None] = mapped_column(String(255))


class LtiUserLink(Base):
    """The school says: this platform user (`sub`) is this Rasikh person. Launches sign in only
    linked people; Rasikh never creates an account from a launch."""

    __tablename__ = "interop_lti_user_links"
    __table_args__ = (
        UniqueConstraint("platform_id", "subject", name="uq_interop_lti_user_links_subject"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    platform_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("interop_lti_platforms.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(255))
    person_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)
    linked_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    linked_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class LtiLaunch(Base):
    """Audit of each launch: outcome and message type. The platform's `sub` is stored only as a
    keyed hash, so the log carries no identifier the platform could read back."""

    __tablename__ = "interop_lti_launches"
    __table_args__ = (
        CheckConstraint("outcome in ('signed_in','unlinked','refused')", name="outcome"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    platform_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("interop_lti_platforms.id", ondelete="CASCADE"), index=True)
    subject_hash: Mapped[str | None] = mapped_column(String(64))
    message_type: Mapped[str | None] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(80))
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# ---- QTI 3.0 ----------------------------------------------------------------------------------

class QtiImportRun(Base):
    __tablename__ = "interop_qti_import_runs"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    started_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    filename: Mapped[str] = mapped_column(String(200))
    content_hash: Mapped[str] = mapped_column(String(64))
    items_found: Mapped[int] = mapped_column(Integer)
    items_staged: Mapped[int] = mapped_column(Integer)
    errors: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class QtiItem(Base):
    """An imported item, staged in the school's area. Staged items are never served to pupils;
    a reviewer accepts or rejects each one."""

    __tablename__ = "interop_qti_items"
    __table_args__ = (
        UniqueConstraint("organisation_id", "identifier", "content_hash",
                         name="uq_interop_qti_items_identity"),
        CheckConstraint("status in ('staged','accepted','rejected')", name="status"),
        CheckConstraint("interaction in ('choice','text_entry')", name="interaction"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("interop_qti_import_runs.id", ondelete="CASCADE"), index=True)
    identifier: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    language: Mapped[str | None] = mapped_column(String(8))
    interaction: Mapped[str] = mapped_column(String(12))
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)  # stem, options, key (staff only)
    standard_codes: Mapped[list[str]] = mapped_column(JSONB)
    content_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(10), default="staged", server_default="staged")
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# ---- CASE 1.0 ---------------------------------------------------------------------------------

class CaseExport(Base):
    """Log of each CASE package built: which framework, its content hash, by whom (null when
    served on the public endpoint)."""

    __tablename__ = "interop_case_exports"

    id: Mapped[uuid.UUID] = uuid_pk()
    framework_code: Mapped[str] = mapped_column(String(64), index=True)
    framework_hash: Mapped[str] = mapped_column(String(64))
    method_version: Mapped[str] = mapped_column(String(16))
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# ---- Open Badges 3.0 --------------------------------------------------------------------------

class BadgeAchievement(Base):
    """What a school recognises: one standard, secured by supervised or teacher evidence."""

    __tablename__ = "interop_badge_achievements"
    __table_args__ = (
        UniqueConstraint("organisation_id", "standard_code",
                         name="uq_interop_badge_achievements_standard"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    framework_code: Mapped[str] = mapped_column(String(64))
    standard_code: Mapped[str] = mapped_column(String(32))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    name_en: Mapped[str | None] = mapped_column(String(200))
    criteria_ar: Mapped[str | None] = mapped_column(Text)
    criteria_en: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BadgeAward(Base):
    """One credential issued to one pupil. A revoked award stays (with who and why) so a
    verifier gets a clear answer."""

    __tablename__ = "interop_badge_awards"
    __table_args__ = (
        CheckConstraint(f"evidence_source in {EVIDENCE_SOURCES}", name="evidence_source"),
        CheckConstraint("(revoked_at is null) = (revoked_by is null)", name="revoked_pair"),
        Index("uq_interop_badge_awards_live", "achievement_id", "pupil_id", unique=True,
              postgresql_where=text("revoked_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("interop_badge_achievements.id"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    evidence_source: Mapped[str] = mapped_column(String(12))
    evidence_ref: Mapped[str | None] = mapped_column(String(100))
    awarded_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    method_version: Mapped[str] = mapped_column(String(16))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    revoke_reason: Mapped[str | None] = mapped_column(String(200))


# ---- Agent API --------------------------------------------------------------------------------

class AgentClient(Base):
    """An AI agent a school admin approved, with the scopes it may use and an expiry."""

    __tablename__ = "interop_agent_clients"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    name: Mapped[str] = mapped_column(String(80))
    purpose: Mapped[str] = mapped_column(String(300))
    scopes: Mapped[list[str]] = mapped_column(JSONB)
    token_prefix: Mapped[str] = mapped_column(String(12), unique=True)
    token_hash: Mapped[str] = mapped_column(String(200))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))


class AgentCall(Base):
    """One call by an agent, allowed or refused. The route template only: no query string, no
    body, no identifiers from the path."""

    __tablename__ = "interop_agent_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("interop_agent_clients.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    scope: Mapped[str] = mapped_column(String(40))
    route: Mapped[str] = mapped_column(String(120))
    status_code: Mapped[int] = mapped_column(SmallInteger)
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# ---- PDPPL: classification and personal data (B0 contracts, DATA-1, DATA-2, DATA-6) ---------
# Imported last so the contract registry knows these tables whenever the models are loaded.
from app.modules.contracts.privacy import (  # noqa: E402
    Classification,
    classify,
    register_personal_data,
)

classify("interop_lti_platforms", Classification.C3,
         "Kept while the school uses the platform; deleted with the school.")
classify("interop_lti_login_states", Classification.C3,
         "Single-use; deleted 20 minutes after expiry by the nightly purge.")
classify("interop_lti_user_links", Classification.C3,
         "Kept until the school unlinks the account or the person is erased.")
classify("interop_lti_launches", Classification.C2,
         "Audit log with hashed platform ids; deleted after 12 months by the nightly purge.")
classify("interop_qti_import_runs", Classification.C1,
         "Kept with the school's items; deleted with the school.")
classify("interop_qti_items", Classification.C2,
         "Item content with answer keys; kept until the school deletes it or leaves.")
classify("interop_case_exports", Classification.C1, "Export log; deleted after 12 months.")
classify("interop_badge_achievements", Classification.C1,
         "Kept while any award points at it; deleted with the school.")
classify("interop_badge_awards", Classification.C3,
         "A child's credential; erased with the pupil (consent withdrawn, left, retention).")
classify("interop_agent_clients", Classification.C3,
         "Credentials (hashed); kept until revoked plus 12 months for the call log.")
classify("interop_agent_calls", Classification.C1,
         "Route templates and status codes only; deleted after 12 months.")

register_personal_data("interop_badge_awards", "pupil_id")
register_personal_data("interop_lti_user_links", "person_id", keyed_by="user")
