"""safeguarding tables (migration r0019). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

A concern holds what a member of staff saw or heard, in their words, and points at the source of a
flag (`excerpt_ref`) instead of copying it. The case log, the access log and escalations are
append-only (a database trigger refuses edits and deletes); the whole case is removed only by the
retention purge once its retention date has passed.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    delete,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data
from app.modules.contracts.safeguarding import FlagReason, FlagSource

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

USERS = "identity_users.id"
ORGS = "schools_organisations.id"
PUPILS = "schools_pupils.id"
CONCERNS = "safeguarding_concerns.id"

# Sources and reasons are B0's `contracts.safeguarding` FlagSource and FlagReason values.
SOURCES = tuple(s.value for s in FlagSource)
# Staff may also record a behaviour note, which goes to the welfare lead (NDS-8). The last five
# complete the risks of the ministry's Student Protection and Care Policy (MoEHE circular 15 of
# 2025, Art. 3-3). `staff_allegation` covers any adult at school: staff, substitutes, volunteers
# and contractors.
CATEGORIES = (*(r.value for r in FlagReason), "behaviour", "neglect", "peer_abuse",
              "inappropriate_content", "staff_allegation", "critical_incident")
URGENCIES = ("routine", "urgent", "immediate")
STATUSES = ("new", "triaged", "in_progress", "escalated", "closed")
OUTCOMES = ("no_further_action", "support_in_school", "monitoring", "referred_external",
            "noted", "flag_not_a_concern")
ACTION_KINDS = ("raised", "triage", "assign", "note", "escalate", "access_grant",
                "access_revoke", "close", "reopen", "investigation")
ESCALATION_TO = ("welfare_lead", "school_leader", "external_agency")
# Outside bodies the ministry's policy names (Arts. 3-1-7, 3-1-8, 3-3(4), 3-12), and "other".
AGENCY_KEYS = ("scap", "police", "aman", "hmc", "phcc", "ministry", "other")
# The internal investigation of an allegation against an adult at school (Art. 3-12).
INVESTIGATION_STAGES = ("started", "ministry_told", "ministry_approved", "finished")


def _in(col: str, values: tuple[str, ...]) -> str:
    return f"{col} in ({','.join(repr(v) for v in values)})"


class Concern(Base):
    """One worry about one or more pupils, raised by staff or flagged by Rasikh."""

    __tablename__ = "safeguarding_concerns"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint(_in("source", SOURCES), name="source"),
        CheckConstraint(_in("category", CATEGORIES), name="category"),
        CheckConstraint(_in("urgency", URGENCIES), name="urgency"),
        CheckConstraint(_in("status", STATUSES), name="status"),
        CheckConstraint(f"outcome is null or {_in('outcome', OUTCOMES)}", name="outcome"),
        CheckConstraint("(status = 'closed') = (closed_at is not null)", name="closed_has_time"),
        CheckConstraint("(status = 'closed') = (outcome is not null)", name="closed_has_outcome"),
        CheckConstraint("source <> 'teacher' or raised_by is not null", name="teacher_named"),
        CheckConstraint("(excerpt_kind is null) = (excerpt_id is null)", name="excerpt_pair"),
        Index("ix_safeguarding_concerns_queue", "organisation_id", "status", "triage_due_at"),
        # The same source item flagged twice is one concern (contract: idempotent).
        Index("uq_safeguarding_concerns_excerpt", "organisation_id", "source", "excerpt_kind",
              "excerpt_id", unique=True, postgresql_where=text("excerpt_id is not null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(12))
    category: Mapped[str] = mapped_column(String(24))
    urgency: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(12), default="new", server_default="new")
    # What was seen or heard, in the raiser's words; facts, not opinions. Never sent to an AI.
    summary: Mapped[str] = mapped_column(Text)
    # Where a flag came from (contracts.safeguarding.ExcerptRef, e.g. "b5.message" + id); the
    # words stay in the owning module.
    excerpt_kind: Mapped[str | None] = mapped_column(String(40))
    excerpt_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    raised_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    raised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    triage_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    triaged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    # The member of staff an allegation is about. They never see the case or its counts, whatever
    # their role.
    about_person: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    outcome: Mapped[str | None] = mapped_column(String(20))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retain_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    method_version: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Subject(Base):
    """A pupil a concern is about. If the pupil's record is erased before the case's retention
    date, the link is cleared and the name as it was stays with the case (child protection
    duty; Qatar legal review pending)."""

    __tablename__ = "safeguarding_subjects"
    __table_args__ = (UniqueConstraint("concern_id", "pupil_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    concern_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(CONCERNS, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey(PUPILS, ondelete="SET NULL"), index=True)
    name_at_raise: Mapped[str] = mapped_column(String(60))


class Action(Base):
    """The case chronology: every step anyone took, in order. Append-only."""

    __tablename__ = "safeguarding_actions"
    __table_args__ = (
        CheckConstraint(_in("kind", ACTION_KINDS), name="kind"),
        Index("uq_safeguarding_actions_client_key", "concern_id", "client_key", unique=True,
              postgresql_where=text("client_key is not null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    concern_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(CONCERNS, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    seq: Mapped[int] = mapped_column(BigInteger, Identity(), unique=True)  # order of entry
    kind: Mapped[str] = mapped_column(String(16))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict, server_default="{}")
    client_key: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Escalation(Base):
    """A case passed to the welfare lead, a school leader or an outside agency. Rasikh records
    the referral; it never sends case data to an agency itself. Append-only."""

    __tablename__ = "safeguarding_escalations"
    __table_args__ = (
        CheckConstraint(_in("escalated_to", ESCALATION_TO), name="escalated_to"),
        CheckConstraint("escalated_to <> 'external_agency' or agency is not null",
                        name="agency_named"),
        CheckConstraint(f"agency_key is null or {_in('agency_key', AGENCY_KEYS)}",
                        name="agency_key"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    concern_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(CONCERNS, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    escalated_to: Mapped[str] = mapped_column(String(16))
    to_person: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    agency: Mapped[str | None] = mapped_column(String(120))
    agency_key: Mapped[str | None] = mapped_column(String(12))
    reference: Mapped[str | None] = mapped_column(String(80))
    escalated_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    escalated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AccessGrant(Base):
    """Need-to-know access to one case for one named member of staff, until it expires or is
    revoked."""

    __tablename__ = "safeguarding_access_grants"
    __table_args__ = (CheckConstraint("expires_at > granted_at", name="expires_after_grant"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    concern_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(CONCERNS, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    person_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    reason: Mapped[str] = mapped_column(String(300))
    granted_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AccessLog(Base):
    """Who opened which case, when. Append-only; the welfare team can read it."""

    __tablename__ = "safeguarding_access_log"

    id: Mapped[uuid.UUID] = uuid_pk()
    concern_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(CONCERNS, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    person_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    why: Mapped[str] = mapped_column(String(16))  # welfare_team | grant | leader


OFFICER_KINDS = ("officer", "deputy")


class Officer(Base):
    """A school's named Student Protection and Care Officer or a deputy (MoEHE circular 15 of
    2025, Art. 3-1-10: one or more, at all times, on and off campus). Rows are ended, never
    deleted, so the school can show who held the duty on any day."""

    __tablename__ = "safeguarding_officers"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint(_in("kind", OFFICER_KINDS), name="kind"),
        CheckConstraint("ended_on is null or ended_on >= started_on", name="ends_after_start"),
        Index("uq_safeguarding_officers_current", "organisation_id", "person_id", unique=True,
              postgresql_where=text("ended_on is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    person_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(80))  # as staff, pupils and families know them
    phone: Mapped[str | None] = mapped_column(String(24))
    covers: Mapped[str | None] = mapped_column(String(120))  # e.g. school trips
    accreditation: Mapped[str | None] = mapped_column(String(120))
    trained_on: Mapped[date | None] = mapped_column(Date)
    ministry_told_on: Mapped[date | None] = mapped_column(Date)
    started_on: Mapped[date] = mapped_column(Date)
    ended_on: Mapped[date | None] = mapped_column(Date)
    appointed_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    ended_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ProtectionYear(Base):
    """What a school did about the student protection policy in one school year, for the yearly
    report: dates a person confirms, not figures Rasikh can count."""

    __tablename__ = "safeguarding_protection_years"
    __table_args__ = (
        UniqueConstraint("organisation_id", "school_year"),
        CheckConstraint("staff_trained is null or staff_trained >= 0", name="staff_trained"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    school_year: Mapped[str] = mapped_column(String(9))
    shared_with_staff_on: Mapped[date | None] = mapped_column(Date)
    shared_with_families_on: Mapped[date | None] = mapped_column(Date)
    pupils_taught_on: Mapped[date | None] = mapped_column(Date)
    staff_trained_on: Mapped[date | None] = mapped_column(Date)
    staff_trained: Mapped[int | None] = mapped_column(SmallInteger)
    backgrounds_checked_on: Mapped[date | None] = mapped_column(Date)
    policy_reviewed_on: Mapped[date | None] = mapped_column(Date)
    updated_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


PLAN_STATUSES = ("draft", "ready", "submitted", "approved", "returned", "ended")
NEED_AREAS = ("learning", "communication", "sensory", "physical", "social_emotional",
              "other")


class IndividualPlan(Base):
    """An individual educational plan for a pupil with a disability or special educational
    need (LIC-7). For a voucher pupil the ministry approves it; the school records submission
    and the decision, Rasikh never submits for the school. `need_area` is a broad area, never a
    diagnosis: special-nature data kept only for this lawful purpose (PDPPL Art. 16, DATA-1).

    `sections` follows the format named by `format_key` (formats.py); the ministry's own form
    is not yet published, so the format is a labelled placeholder until it is. A returned plan
    goes back to draft as a new version; earlier versions stay in the event log.
    """

    __tablename__ = "safeguarding_individual_plans"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint(_in("status", PLAN_STATUSES), name="status"),
        CheckConstraint(_in("need_area", NEED_AREAS), name="need_area"),
        CheckConstraint("version >= 1", name="version"),
        CheckConstraint("voucher or status not in ('submitted','returned')",
                        name="ministry_steps_for_voucher_only"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    # The WS5 support plan this builds on, if any (reports_support_plans.id; read via reports).
    support_plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    format_key: Mapped[str] = mapped_column(String(40))
    voucher: Mapped[bool] = mapped_column(Boolean)
    need_area: Mapped[str] = mapped_column(String(20))
    sections: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict,
                                                        server_default="{}")
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    version: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    review_on: Mapped[date | None] = mapped_column(Date)
    decision_reference: Mapped[str | None] = mapped_column(String(80))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PlanEvent(Base):
    """Every change to an individual plan, with the sections as they were. Append-only."""

    __tablename__ = "safeguarding_plan_events"
    __table_args__ = (
        Index("uq_safeguarding_plan_events_client_key", "plan_id", "client_key", unique=True,
              postgresql_where=text("client_key is not null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safeguarding_individual_plans.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    seq: Mapped[int] = mapped_column(BigInteger, Identity(), unique=True)  # order of entry
    kind: Mapped[str] = mapped_column(String(12))  # created|edited|status
    status: Mapped[str] = mapped_column(String(10))
    version: Mapped[int] = mapped_column(SmallInteger)
    sections: Mapped[dict[str, object]] = mapped_column(JSONB)
    note: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    client_key: Mapped[str | None] = mapped_column(String(64))


# ---- PDPPL export and erase (B0 contracts.privacy) ---------------------------------------
# Data classification (DATA-6, NCSA): everything here is C3, children's welfare and health data
# (special nature under PDPPL Art. 16), kept only for child protection and, for plans, the
# ministry's individual plan duty (LIC-7).
CASE_RETENTION = ("Until retain_until: safeguarding.retention_years after the case closes "
                  "(default 7), then purged with the case; kept on pupil erase until then.")
for _table in ("safeguarding_concerns", "safeguarding_subjects", "safeguarding_actions",
               "safeguarding_escalations", "safeguarding_access_grants",
               "safeguarding_access_log"):
    classify(_table, Classification.C3, CASE_RETENTION)
for _table in ("safeguarding_individual_plans", "safeguarding_plan_events"):
    classify(_table, Classification.C3, "While the pupil is at the school; erased with the "
                                        "pupil's record (WS3 retention).")
classify("safeguarding_officers", Classification.C2,
         "Kept while the school uses Rasikh, so it can show who held the duty on any day.")
classify("safeguarding_protection_years", Classification.C2,
         "Kept while the school uses Rasikh; dates and one count, no names of pupils.")
KEEP_REASON = ("Safeguarding cases are kept until their retention date even when the pupil's "
               "other data is erased (child protection duty); the link to the pupil record is "
               "cleared and the name at the time stays. Pending Qatar legal review.")


def _export_subjects(db: "Session", pupil_id: uuid.UUID) -> Sequence[dict[str, Any]]:
    """Case notes are not released automatically, because releasing them can put a child at
    risk: the export says how many cases exist so the school's welfare lead can review the
    request by hand (pending Qatar legal review)."""
    n = db.scalar(select(func.count()).select_from(Subject).where(
        Subject.pupil_id == pupil_id)) or 0
    return [{"safeguarding_records": n, "released": False,
             "note": "Held by the school's welfare team; ask the school to review."}] if n else []


def _erase_subjects(db: "Session", pupil_id: uuid.UUID) -> int:
    """Removes cases about this pupil whose retention date has passed; the rest are kept and
    lose their link when the pupil row goes (ON DELETE SET NULL)."""
    now = datetime.now(UTC)
    ids = list(db.scalars(select(Subject.concern_id).where(Subject.pupil_id == pupil_id)))
    if not ids:
        return 0
    gone = list(db.scalars(select(Concern.id).where(
        Concern.id.in_(ids), Concern.status == "closed", Concern.retain_until <= now)))
    if gone:
        db.execute(delete(Concern).where(Concern.id.in_(gone)))
    return len(gone)


register_personal_data("safeguarding_subjects", "pupil_id", export_fn=_export_subjects,
                       erase_fn=_erase_subjects, keep_on_erase=KEEP_REASON)
register_personal_data("safeguarding_individual_plans", "pupil_id")
