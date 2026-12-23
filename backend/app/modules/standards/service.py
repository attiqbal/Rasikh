"""Service interface of standards. Other modules read standards and link items only here."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import Column, MetaData, Select, String, Table, Uuid, func, or_, select
from sqlalchemy.orm import Session

from app.modules.standards import models as m
from app.modules.standards.provenance import Provenance


@dataclass(frozen=True)
class Framework:
    id: UUID
    code: str  # e.g. "qa-arabic-moehe-2018"
    subject: str
    provenance: Provenance
    source_ref: str | None  # citation for official frameworks
    text_status: str = "verified"  # machine_extracted until proof-read against the source
    language: str = "ar"  # the language the source is written in
    title_ar: str | None = None
    title_en: str | None = None


@dataclass(frozen=True)
class Standard:
    id: UUID
    framework_id: UUID
    code: str  # e.g. "AR.G05.08.03"
    grade: int  # 0 is KG
    title_ar: str | None  # None when the source is English only
    title_en: str | None
    stream: str | None = None  # grades 11-12: literary, scientific or technical
    domain: str | None = None  # domain code, e.g. "reading"
    weight: float | None = None  # importance within the grade; never a score


@dataclass(frozen=True)
class GradeCoverage:
    grade: int
    stream: str | None
    standards: int
    with_items: int  # standards that at least one published item is linked to


# The question version table is question_bank's; read only its id and status, by table name,
# so standards does not import question_bank's models (module boundary rule).
_QV = Table("question_bank_question_versions", MetaData(),
            Column("id", Uuid, primary_key=True), Column("status", String(12)),
            Column("question_id", String(40)))
_Q = Table("question_bank_questions", MetaData(),
           Column("id", String(40), primary_key=True), Column("scope_id", Uuid),
           Column("use", String(8)))


class LinkError(ValueError):
    pass


class StandardsService(Protocol):
    def framework(self, code: str) -> Framework | None: ...
    def standards_for(self, framework_id: UUID, grade: int,
                      stream: str | None = None) -> Sequence[Standard]: ...
    def standards_for_item(self, question_version_id: UUID) -> Sequence[Standard]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[Standard]: ...
    def coverage_by_grade(self, framework_id: UUID) -> Sequence[GradeCoverage]: ...


def _framework(row: m.Framework) -> Framework:
    src = row.source or {}
    ref = ", ".join(str(src[k]) for k in ("publisher", "year", "url") if src.get(k)) or None
    return Framework(row.id, row.code, row.subject, Provenance(row.provenance), ref,
                     row.text_status, row.language, row.title_ar, row.title_en)


def _standard(row: m.Standard, domain: str | None = None) -> Standard:
    return Standard(row.id, row.framework_id, row.code, row.grade, row.text_ar, row.text_en,
                    row.stream, domain, row.weight)


class SqlStandardsService:
    """Reads and item links over the standards tables. Writes come from the importer, except
    item links and textbook references, which content tooling sets here."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _rows(self, stmt: Select[m.Standard]) -> list[Standard]:
        q = (stmt.join(m.Strand, m.Strand.id == m.Standard.strand_id)
                 .join(m.Domain, m.Domain.id == m.Strand.domain_id)
                 .add_columns(m.Domain.code))
        return [_standard(s, d) for s, d in self.db.execute(q).all()]

    def frameworks(self) -> Sequence[Framework]:
        rows = self.db.scalars(select(m.Framework).order_by(m.Framework.code))
        return [_framework(r) for r in rows]

    def framework(self, code: str) -> Framework | None:
        row = self.db.scalar(select(m.Framework).where(m.Framework.code == code))
        return _framework(row) if row else None

    def standards_for(self, framework_id: UUID, grade: int,
                      stream: str | None = None) -> Sequence[Standard]:
        stmt = select(m.Standard).where(m.Standard.framework_id == framework_id,
                                        m.Standard.grade == grade)
        if stream is not None:
            stmt = stmt.where(m.Standard.stream == stream)
        return self._rows(stmt.order_by(m.Standard.position))

    def standard(self, framework_id: UUID, code: str) -> Standard | None:
        rows = self._rows(select(m.Standard).where(m.Standard.framework_id == framework_id,
                                                   m.Standard.code == code))
        return rows[0] if rows else None

    def standards_by_id(self, ids: Iterable[UUID]) -> dict[UUID, tuple[Standard, Framework]]:
        """Standards with their framework, by id (used by reports, WS5, to label results and to
        keep placeholder frameworks out of evidence)."""
        wanted = list(set(ids))
        if not wanted:
            return {}
        fws = {f.id: f for f in self.frameworks()}
        rows = self._rows(select(m.Standard).where(m.Standard.id.in_(wanted)))
        return {s.id: (s, fws[s.framework_id]) for s in rows}

    def labels(self, ids: Iterable[UUID]) -> dict[str, dict[str, Any]]:
        """What screens show for a standard: code, Arabic and English text, grade, provenance
        (placeholder text is labelled as such on screen)."""
        return {str(sid): {"code": s.code, "text_ar": s.title_ar, "text_en": s.title_en,
                           "grade": s.grade, "provenance": f.provenance.value}
                for sid, (s, f) in self.standards_by_id(ids).items()}

    def outcomes(self, standard_id: UUID) -> Sequence[tuple[str, str]]:
        """(code, text) of a standard's learning outcomes, in order: the Arabic wording where
        there is one, else the English (English-only sources)."""
        return [(o.code, o.text_ar or o.text_en or "") for o in self.db.scalars(
            select(m.Outcome).where(m.Outcome.standard_id == standard_id)
            .order_by(m.Outcome.number))]

    def competencies(self, standard_id: UUID) -> Sequence[str]:
        return list(self.db.scalars(
            select(m.CompetencyTag.code)
            .join(m.StandardTag, m.StandardTag.tag_id == m.CompetencyTag.id)
            .where(m.StandardTag.standard_id == standard_id).order_by(m.CompetencyTag.code)))

    def competency_names(self) -> dict[str, tuple[str, str]]:
        """Every competency's English and Arabic name, by code."""
        return {t.code: (t.name_en or t.name_ar, t.name_ar)
                for t in self.db.scalars(select(m.CompetencyTag))}

    def standards_for_item(self, question_version_id: UUID) -> Sequence[Standard]:
        stmt = (select(m.Standard)
                .join(m.ItemStandard, m.ItemStandard.standard_id == m.Standard.id)
                .where(m.ItemStandard.question_version_id == question_version_id)
                .order_by(m.ItemStandard.primary.desc(), m.Standard.code))
        return self._rows(stmt)

    def prerequisites(self, standard_id: UUID) -> Sequence[Standard]:
        stmt = (select(m.Standard)
                .join(m.Prerequisite, m.Prerequisite.prerequisite_id == m.Standard.id)
                .where(m.Prerequisite.standard_id == standard_id)
                .order_by(m.Standard.grade, m.Standard.code))
        return self._rows(stmt)

    def frameworks_for(self, subject: str) -> Sequence[Framework]:
        rows = self.db.scalars(select(m.Framework).where(m.Framework.subject == subject)
                               .order_by(m.Framework.code))
        return [_framework(r) for r in rows]

    def subjects_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, str]:
        """Standard id -> the subject of its framework (unknown ids are left out)."""
        ids = list(set(standard_ids))
        if not ids:
            return {}
        rows = self.db.execute(select(m.Standard.id, m.Framework.subject)
                               .join(m.Framework, m.Framework.id == m.Standard.framework_id)
                               .where(m.Standard.id.in_(ids))).all()
        return {sid: subject for sid, subject in rows}

    def by_ids(self, standard_ids: Iterable[UUID]) -> Sequence[Standard]:
        """The standards with these ids (unknown ids are skipped), ordered by code."""
        ids = list(set(standard_ids))
        if not ids:
            return []
        return self._rows(select(m.Standard).where(m.Standard.id.in_(ids))
                          .order_by(m.Standard.code))

    def dependents_count(self, standard_ids: Iterable[UUID]) -> dict[UUID, int]:
        """How many standards list each of these as a prerequisite (WS9's importance)."""
        ids = list(set(standard_ids))
        if not ids:
            return {}
        rows = self.db.execute(
            select(m.Prerequisite.prerequisite_id, func.count())
            .where(m.Prerequisite.prerequisite_id.in_(ids))
            .group_by(m.Prerequisite.prerequisite_id)).all()
        return {sid: int(n) for sid, n in rows}

    def by_codes(self, codes: Iterable[str]) -> dict[str, list[Standard]]:
        """Standards with these codes in any framework (a code may exist in more than one)."""
        wanted = list(set(codes))
        out: dict[str, list[Standard]] = {}
        if wanted:
            for s in self._rows(select(m.Standard).where(m.Standard.code.in_(wanted))
                                .order_by(m.Standard.code, m.Standard.framework_id)):
                out.setdefault(s.code, []).append(s)
        return out

    def items_for_standard(self, standard_id: UUID, *, scopes: Iterable[UUID] = (),
                           use: str = "practice", published_only: bool = True
                           ) -> Sequence[UUID]:
        """Item versions linked to a standard (published only by default), primary links
        first, in a stable order. Used by the learning loop (WS4) to pick practice items.

        `scopes` are the places the reader sits under (nation, region, school): questions one
        school wrote never reach another. Shared content has no scope and is always included.
        Questions kept for checks come only with `use="check"`."""
        stmt = (select(m.ItemStandard.question_version_id)
                .join(_QV, _QV.c.id == m.ItemStandard.question_version_id)
                .join(_Q, _Q.c.id == _QV.c.question_id)
                .where(m.ItemStandard.standard_id == standard_id, _Q.c.use == use,
                       or_(_Q.c.scope_id.is_(None), _Q.c.scope_id.in_(list(scopes)))))
        if published_only:
            stmt = stmt.where(_QV.c.status == "published")
        stmt = stmt.order_by(m.ItemStandard.primary.desc(), m.ItemStandard.question_version_id)
        return list(self.db.scalars(stmt))

    def link_item(self, question_version_id: UUID, standard_ids: Iterable[UUID], *,
                  primary: UUID | None = None,
                  provenance: Provenance = Provenance.UNOFFICIAL_MAPPING) -> None:
        """Set the standards an item version assesses (replaces earlier links). Idempotent."""
        wanted = list(dict.fromkeys(standard_ids))
        if not wanted:
            raise LinkError("an item needs at least one standard")
        if primary is not None and primary not in wanted:
            raise LinkError("the primary standard must be one of the linked standards")
        found = set(self.db.scalars(select(m.Standard.id).where(m.Standard.id.in_(wanted))))
        if missing := [s for s in wanted if s not in found]:
            raise LinkError(f"unknown standards: {missing}")
        links = self.db.scalars(select(m.ItemStandard).where(
            m.ItemStandard.question_version_id == question_version_id))
        current = {link.standard_id: link for link in links}
        for sid, old in current.items():
            if sid not in wanted:
                self.db.delete(old)
        for sid in wanted:
            link = current.get(sid)
            if link is None:
                link = m.ItemStandard(question_version_id=question_version_id, standard_id=sid)
                self.db.add(link)
            link.primary = sid == (primary or wanted[0])
            link.provenance = provenance.value
        self.db.flush()

    def set_textbook_ref(self, question_version_id: UUID, book: str, unit: str | None = None,
                         page: int | None = None) -> None:
        row = self.db.get(m.TextbookRef, question_version_id)
        if row is None:
            row = m.TextbookRef(question_version_id=question_version_id)
            self.db.add(row)
        row.book, row.unit, row.page = book, unit, page
        self.db.flush()

    def textbook_ref(self, question_version_id: UUID) -> tuple[str, str | None, int | None] | None:
        row = self.db.get(m.TextbookRef, question_version_id)
        return (row.book, row.unit, row.page) if row else None

    def coverage_by_grade(self, framework_id: UUID) -> Sequence[GradeCoverage]:
        """How many standards each grade has, and how many have a published item."""
        published = (select(m.ItemStandard.standard_id)
                     .join(_QV, _QV.c.id == m.ItemStandard.question_version_id)
                     .where(_QV.c.status == "published").distinct().subquery())
        stmt = (select(m.Standard.grade, m.Standard.stream, func.count(m.Standard.id),
                       func.count(published.c.standard_id))
                .outerjoin(published, published.c.standard_id == m.Standard.id)
                .where(m.Standard.framework_id == framework_id)
                .group_by(m.Standard.grade, m.Standard.stream)
                .order_by(m.Standard.grade, m.Standard.stream.nulls_first()))
        return [GradeCoverage(g, s, n, k) for g, s, n, k in self.db.execute(stmt).all()]



# ---- B10 (Rasikh 2031): one read of a whole framework, for the CASE export ------------------

@dataclass(frozen=True)
class FrameworkExport:
    """Everything a standards exchange format needs about one framework, read in a few queries.
    Rows are plain tuples so the exporter does not depend on this module's models."""

    framework: Framework
    content_hash: str
    loaded_at: str  # ISO time the file was first loaded
    version: str
    source: dict[str, Any]
    domains: Sequence[tuple[str, str | None, str | None]]  # code, name_ar, name_en
    strands: Sequence[tuple[str, int, str, str | None, str | None]]  # band, no, domain, ar, en
    # code, grade, stream, band, strand number, text_ar, text_en
    standards: Sequence[tuple[str, int, str | None, str, int, str | None, str | None]]
    outcomes: Sequence[tuple[str, str, str | None, str | None]]  # standard, code, ar, en
    prerequisites: Sequence[tuple[str, str]]  # (standard code, prerequisite code)


def framework_export(db: Session, code: str) -> FrameworkExport | None:
    fw = db.scalar(select(m.Framework).where(m.Framework.code == code))
    if fw is None:
        return None
    domains = db.execute(select(m.Domain.code, m.Domain.name_ar, m.Domain.name_en)
                         .where(m.Domain.framework_id == fw.id)
                         .order_by(m.Domain.position)).all()
    strands = db.execute(select(m.Strand.band, m.Strand.number, m.Domain.code, m.Strand.name_ar,
                                m.Strand.name_en)
                         .join(m.Domain, m.Domain.id == m.Strand.domain_id)
                         .where(m.Strand.framework_id == fw.id)
                         .order_by(m.Strand.band, m.Strand.number)).all()
    standards = db.execute(select(m.Standard.code, m.Standard.grade, m.Standard.stream,
                                  m.Strand.band, m.Strand.number, m.Standard.text_ar,
                                  m.Standard.text_en)
                           .join(m.Strand, m.Strand.id == m.Standard.strand_id)
                           .where(m.Standard.framework_id == fw.id)
                           .order_by(m.Standard.position)).all()
    outcomes = db.execute(select(m.Standard.code, m.Outcome.code, m.Outcome.text_ar,
                                 m.Outcome.text_en)
                          .join(m.Standard, m.Standard.id == m.Outcome.standard_id)
                          .where(m.Standard.framework_id == fw.id)
                          .order_by(m.Standard.position, m.Outcome.number)).all()
    pre_std = m.Standard.__table__.alias("pre_std")
    prerequisites = db.execute(select(m.Standard.code, pre_std.c.code)
                               .join(m.Prerequisite, m.Prerequisite.standard_id == m.Standard.id)
                               .join(pre_std, pre_std.c.id == m.Prerequisite.prerequisite_id)
                               .where(m.Standard.framework_id == fw.id)
                               .order_by(m.Standard.code, pre_std.c.code)).all()
    return FrameworkExport(
        _framework(fw), fw.content_hash, fw.created_at.isoformat(), fw.version, fw.source or {},
        [(r[0], r[1], r[2]) for r in domains],
        [(r[0], r[1], r[2], r[3], r[4]) for r in strands],
        [(r[0], r[1], r[2], r[3], r[4], r[5], r[6]) for r in standards],
        [(r[0], r[1], r[2], r[3]) for r in outcomes],
        [(r[0], r[1]) for r in prerequisites])
