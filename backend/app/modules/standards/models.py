"""standards: frameworks, domains, strands, standards, outcomes, competency tags, prerequisite
links, item-to-standard links and textbook references (migration r0001).

Frameworks are loaded from files in content/standards/ by the importer, never edited by hand
in the database. A framework's provenance (official, placeholder) comes from its file; links
and weights that Rasikh derives itself carry `unofficial_mapping` (red-team H5).
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

PROVENANCES = "('official','placeholder','unofficial_mapping')"
TEXT_STATUSES = "('verified','machine_extracted','placeholder')"
# Grades 11-12 tracks. "literary" is the humanities track in every subject's file.
STREAMS = "('literary','scientific','technical')"
LANGUAGES = "('ar','en')"
# A name or statement needs at least one language: the English, science and computing
# documents are published in English only.
NAMED = "name_ar is not null or name_en is not null"
WORDED = "text_ar is not null or text_en is not null"


class Framework(Base):
    __tablename__ = "standards_frameworks"
    __table_args__ = (
        CheckConstraint(f"provenance in {PROVENANCES}", name="provenance"),
        CheckConstraint(f"text_status in {TEXT_STATUSES}", name="text_status"),
        CheckConstraint("track is null or track in ('native','additional')", name="track"),
        CheckConstraint(f"language in {LANGUAGES}", name="language"),
        # An official framework always cites its source (placeholder guard).
        CheckConstraint("provenance <> 'official' or source is not null", name="official_source"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(64), unique=True)  # qa-arabic-moehe-2018
    subject: Mapped[str] = mapped_column(String(32), index=True)
    title_ar: Mapped[str] = mapped_column(Text)
    title_en: Mapped[str | None] = mapped_column(Text)
    version: Mapped[str] = mapped_column(String(16))
    track: Mapped[str | None] = mapped_column(String(12))
    provenance: Mapped[str] = mapped_column(String(20))
    # Whether the wording has been proof-read against the source (machine_extracted until then).
    text_status: Mapped[str] = mapped_column(String(20))
    # The language the source is written in, so screens know which wording is official.
    language: Mapped[str] = mapped_column(String(2), default="ar", server_default="ar")
    source: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # publisher, url, year, pages
    domain_weights: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # per band, from source
    content_hash: Mapped[str] = mapped_column(String(64))  # of the imported file
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Domain(Base):
    __tablename__ = "standards_domains"
    __table_args__ = (UniqueConstraint("framework_id", "code"),
                      CheckConstraint(NAMED, name="named"))

    id: Mapped[uuid.UUID] = uuid_pk()
    framework_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_frameworks.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(32))  # reading
    name_ar: Mapped[str | None] = mapped_column(Text)  # English-only sources may lack one
    name_en: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(SmallInteger)


class Strand(Base):
    """A strand (محور) of a domain. Numbering restarts per grade band in the Arabic standards."""

    __tablename__ = "standards_strands"
    __table_args__ = (UniqueConstraint("framework_id", "band", "number"),
                      CheckConstraint(NAMED, name="named"))

    id: Mapped[uuid.UUID] = uuid_pk()
    framework_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_frameworks.id", ondelete="CASCADE"), index=True)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_domains.id", ondelete="CASCADE"))
    band: Mapped[str] = mapped_column(String(8))  # KG-3, 4-6, 7-12
    number: Mapped[int] = mapped_column(SmallInteger)
    name_ar: Mapped[str | None] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(Text)


class Standard(Base):
    __tablename__ = "standards_standards"
    __table_args__ = (
        UniqueConstraint("framework_id", "code"),
        CheckConstraint("grade between 0 and 12", name="grade"),  # 0 is KG
        CheckConstraint(f"stream is null or stream in {STREAMS}", name="stream"),
        CheckConstraint(WORDED, name="worded"),
        CheckConstraint("weight is null or (weight >= 0 and weight <= 1)", name="weight"),
        CheckConstraint(f"weight_provenance is null or weight_provenance in {PROVENANCES}",
                        name="weight_provenance"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    framework_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_frameworks.id", ondelete="CASCADE"), index=True)
    strand_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_strands.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(32))  # AR.G03.09.02
    grade: Mapped[int] = mapped_column(SmallInteger)
    stream: Mapped[str | None] = mapped_column(String(12))  # grades 11-12 only
    number: Mapped[int] = mapped_column(SmallInteger)
    position: Mapped[int] = mapped_column(Integer)  # order in the source
    text_ar: Mapped[str | None] = mapped_column(Text)
    text_en: Mapped[str | None] = mapped_column(Text)
    # Importance within its grade (sums to 1 per grade and stream where set). Feeds WS9's
    # learner model; never a score.
    weight: Mapped[float | None] = mapped_column(Float)
    weight_provenance: Mapped[str | None] = mapped_column(String(20))
    source_ref: Mapped[str | None] = mapped_column(String(64))  # e.g. "pp. 116-135"


class Outcome(Base):
    """A learning outcome (نتاج تعلم) under a standard."""

    __tablename__ = "standards_outcomes"
    __table_args__ = (UniqueConstraint("standard_id", "number"),
                      CheckConstraint(WORDED, name="worded"))

    id: Mapped[uuid.UUID] = uuid_pk()
    standard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(40), index=True)  # AR.G03.09.02.01
    number: Mapped[int] = mapped_column(SmallInteger)
    text_ar: Mapped[str | None] = mapped_column(Text)
    text_en: Mapped[str | None] = mapped_column(Text)


class CompetencyTag(Base):
    """A cross-curricular competency of the Qatar National Curriculum Framework."""

    __tablename__ = "standards_competency_tags"

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True)  # critical_thinking
    name_ar: Mapped[str] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(Text)


class StandardTag(Base):
    __tablename__ = "standards_standard_tags"

    standard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), primary_key=True)
    tag_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_competency_tags.id", ondelete="CASCADE"), primary_key=True)


class Prerequisite(Base):
    """`prerequisite_id` should be secure before `standard_id` is taught. For WS9's plan."""

    __tablename__ = "standards_prerequisites"
    __table_args__ = (
        CheckConstraint("standard_id <> prerequisite_id", name="not_self"),
        CheckConstraint(f"provenance in {PROVENANCES}", name="provenance"),
    )

    standard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), primary_key=True)
    prerequisite_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), primary_key=True,
        index=True)
    provenance: Mapped[str] = mapped_column(String(20))
    method: Mapped[str] = mapped_column(String(40))  # e.g. same-code-previous-grade-v1


class ItemStandard(Base):
    """Links a question version to the standards it assesses. A version may carry several;
    links are stored beside the immutable version (invariant 4), so linking never edits it."""

    __tablename__ = "standards_item_links"
    __table_args__ = (CheckConstraint(f"provenance in {PROVENANCES}", name="provenance"),)

    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id", ondelete="CASCADE"),
        primary_key=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), primary_key=True,
        index=True)
    outcome_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("standards_outcomes.id", ondelete="SET NULL"))
    primary: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Who says this item assesses this standard: Rasikh's own mapping unless a partner's.
    provenance: Mapped[str] = mapped_column(String(20), default="unofficial_mapping",
                                            server_default="unofficial_mapping")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class TextbookRef(Base):
    """Optional ministry textbook reference for an item (book, unit, page)."""

    __tablename__ = "standards_textbook_refs"
    __table_args__ = (CheckConstraint("page is null or page > 0", name="page"),)

    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id", ondelete="CASCADE"),
        primary_key=True)
    book: Mapped[str] = mapped_column(String(200))
    unit: Mapped[str | None] = mapped_column(String(100))
    page: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
