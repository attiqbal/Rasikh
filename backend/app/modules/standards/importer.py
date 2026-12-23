"""Load a standards file (content/standards/*.json) into the standards tables.

    uv run python -m app.modules.standards.importer ../content/standards/qa-arabic-moehe-2018.json

Every subject's file has the same shape. A file whose `framework.language` is "en" (English,
science, computing) needs `text_en` on each standard; Arabic files need `text_ar`. A placeholder
framework (Qatar history, until the official standards are found) holds no
standards.

Idempotent: re-importing the same file changes nothing. A changed file updates rows in place by
code (standard ids stay stable, so item links survive), adds new ones, and removes standards,
outcomes and links that the file no longer has. Item-to-standard links are not in these files.
"""

import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.curriculum.exams import CONTENT
from app.modules.standards.models import (
    CompetencyTag,
    Domain,
    Framework,
    Outcome,
    Prerequisite,
    Standard,
    StandardTag,
    Strand,
)
from app.modules.standards.provenance import Provenance
from app.modules.standards.subjects import SUBJECTS


class StandardsImportError(ValueError):
    pass


@dataclass(frozen=True)
class ImportResult:
    framework_code: str
    changed: bool
    standards: int
    outcomes: int
    prerequisites: int


def _hash(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def validate(data: dict[str, Any]) -> None:
    prov = data.get("provenance")
    if prov not in {p.value for p in Provenance}:
        raise StandardsImportError("the file must declare provenance: official or placeholder")
    if prov == Provenance.OFFICIAL and not data.get("source"):
        raise StandardsImportError("an official framework must cite its source")
    fw = data.get("framework") or {}
    for key in ("code", "subject", "title_ar", "version"):
        if not fw.get(key):
            raise StandardsImportError(f"framework.{key} is missing")
    language = fw.get("language", "ar")
    if language not in ("ar", "en"):
        raise StandardsImportError("framework.language must be ar or en")
    if fw["subject"] not in SUBJECTS:
        raise StandardsImportError(f"unknown subject {fw['subject']}")
    if not SUBJECTS[fw["subject"]].accepts_standards and data.get("standards"):
        raise StandardsImportError(f"{fw['subject']} awaits the official standards: Rasikh does "
                                   "not draft its own; load the official ones when found")
    for row in [*data.get("domains", []), *data.get("strands", [])]:
        if not (row.get("name_ar") or row.get("name_en")):
            raise StandardsImportError(f"{row}: needs an Arabic or English name")
    domains = {d["code"] for d in data.get("domains", [])}
    strands = {(s["band"], s["number"]) for s in data.get("strands", [])}
    for s in data.get("strands", []):
        if s["domain"] not in domains:
            raise StandardsImportError(
                f"strand {s['band']}/{s['number']}: unknown domain {s['domain']}")
    codes: set[str] = set()
    for st in data.get("standards", []):
        if st["code"] in codes:
            raise StandardsImportError(f"duplicate standard code {st['code']}")
        codes.add(st["code"])
        if (st["band"], st["strand"]) not in strands:
            raise StandardsImportError(f"{st['code']}: unknown strand {st['band']}/{st['strand']}")
        if not 0 <= st["grade"] <= 12:
            raise StandardsImportError(f"{st['code']}: grade {st['grade']} is outside KG-12")
        if not st.get(f"text_{language}"):
            raise StandardsImportError(f"{st['code']}: no text in the source language")
        for o in st.get("outcomes", []):
            if o.get("text_ar") is None and o.get("text_en") is None:
                raise StandardsImportError(f"{o['code']}: an outcome needs wording")
    for link in data.get("prerequisites", []):
        if link["standard"] not in codes or link["prerequisite"] not in codes:
            raise StandardsImportError(f"prerequisite link to an unknown standard: {link}")
        if link["standard"] == link["prerequisite"]:
            raise StandardsImportError(f"{link['standard']} cannot be its own prerequisite")


def import_file(db: Session, path: Path) -> ImportResult:
    raw = path.read_bytes()
    return import_data(db, json.loads(raw), _hash(raw))


def import_data(db: Session, data: dict[str, Any], content_hash: str) -> ImportResult:
    validate(data)
    fw_in = data["framework"]
    provenance = data["provenance"]
    fw = db.scalar(select(Framework).where(Framework.code == fw_in["code"]))
    counts = (len(data.get("standards", [])),
              sum(len(s.get("outcomes", [])) for s in data.get("standards", [])),
              len(data.get("prerequisites", [])))
    if fw is not None and fw.content_hash == content_hash:
        return ImportResult(fw.code, False, *counts)
    text_status = fw_in.get("text_status") or (
        "placeholder" if provenance == Provenance.PLACEHOLDER else "verified")
    if fw is None:
        fw = Framework(code=fw_in["code"])
        db.add(fw)
    fw.subject = fw_in["subject"]
    fw.title_ar = fw_in["title_ar"]
    fw.title_en = fw_in.get("title_en")
    fw.version = fw_in["version"]
    fw.track = fw_in.get("track")
    fw.provenance = provenance
    fw.text_status = text_status
    fw.language = fw_in.get("language", "ar")
    fw.source = data.get("source")
    fw.domain_weights = fw_in.get("domain_weights")
    fw.content_hash = content_hash
    db.flush()

    # Competency tags are shared by all frameworks.
    tags = {t.code: t for t in db.scalars(select(CompetencyTag))}
    for c in data.get("competencies", []):
        tag = tags.get(c["code"]) or CompetencyTag(code=c["code"])
        tag.name_ar, tag.name_en = c["name_ar"], c.get("name_en")
        if c["code"] not in tags:
            db.add(tag)
            tags[c["code"]] = tag

    domains = {d.code: d for d in db.scalars(select(Domain).where(Domain.framework_id == fw.id))}
    for i, d in enumerate(data.get("domains", [])):
        drow = domains.get(d["code"])
        if drow is None:
            drow = domains[d["code"]] = Domain(framework_id=fw.id, code=d["code"])
            db.add(drow)
        drow.name_ar, drow.name_en, drow.position = d.get("name_ar"), d.get("name_en"), i
    db.flush()

    strands = {(s.band, s.number): s
               for s in db.scalars(select(Strand).where(Strand.framework_id == fw.id))}
    for s in data.get("strands", []):
        key = (s["band"], s["number"])
        trow = strands.get(key)
        if trow is None:
            trow = strands[key] = Strand(framework_id=fw.id, band=s["band"], number=s["number"],
                                         domain_id=domains[s["domain"]].id)
            db.add(trow)
        trow.domain_id = domains[s["domain"]].id
        trow.name_ar, trow.name_en = s.get("name_ar"), s.get("name_en")
    db.flush()

    existing = {s.code: s
                for s in db.scalars(select(Standard).where(Standard.framework_id == fw.id))}
    wanted = {s["code"] for s in data.get("standards", [])}
    for code, gone in existing.items():
        if code not in wanted:
            db.delete(gone)
    weight_prov = fw_in.get("weight_provenance", Provenance.UNOFFICIAL_MAPPING.value)
    by_code: dict[str, Standard] = {}
    for pos, s in enumerate(data.get("standards", [])):
        row = existing.get(s["code"])
        if row is None:
            row = Standard(framework_id=fw.id, code=s["code"])
            db.add(row)
        row.strand_id = strands[(s["band"], s["strand"])].id
        row.grade, row.stream, row.number, row.position = (
            s["grade"], s.get("stream"), s["number"], pos)
        row.text_ar, row.text_en = s.get("text_ar"), s.get("text_en")
        row.weight = s.get("weight")
        row.weight_provenance = weight_prov if row.weight is not None else None
        pages = s.get("source_pages")
        row.source_ref = _pages(pages)
        by_code[s["code"]] = row
    db.flush()

    ids = [r.id for r in by_code.values()]
    _sync_outcomes(db, data, by_code, ids)
    _sync_tags(db, data, by_code, tags, ids)
    _sync_prerequisites(db, data, by_code, ids)
    db.flush()
    return ImportResult(fw.code, True, *counts)


def _pages(pages: list[int] | None) -> str | None:
    if not pages:
        return None
    first, last = pages
    return f"p. {first}" if first == last else f"pp. {first}-{last}"


def _sync_outcomes(db: Session, data: dict[str, Any], by_code: dict[str, Standard],
                   ids: list[UUID]) -> None:
    have = {(o.standard_id, o.number): o
            for o in db.scalars(select(Outcome).where(Outcome.standard_id.in_(ids)))}
    keep = set()
    for s in data.get("standards", []):
        sid = by_code[s["code"]].id
        for o in s.get("outcomes", []):
            key = (sid, o["number"])
            keep.add(key)
            row = have.get(key)
            if row is None:
                row = Outcome(standard_id=sid, number=o["number"])
                db.add(row)
            row.code, row.text_ar, row.text_en = o["code"], o.get("text_ar"), o.get("text_en")
    for key, row in have.items():
        if key not in keep:
            db.delete(row)


def _sync_tags(db: Session, data: dict[str, Any], by_code: dict[str, Standard],
               tags: dict[str, CompetencyTag], ids: list[UUID]) -> None:
    db.flush()
    db.execute(delete(StandardTag).where(StandardTag.standard_id.in_(ids)))
    for s in data.get("standards", []):
        for c in s.get("competencies", []):
            if c not in tags:
                raise StandardsImportError(f"{s['code']}: unknown competency {c}")
            db.add(StandardTag(standard_id=by_code[s["code"]].id, tag_id=tags[c].id))


def _sync_prerequisites(db: Session, data: dict[str, Any], by_code: dict[str, Standard],
                        ids: list[UUID]) -> None:
    db.execute(delete(Prerequisite).where(Prerequisite.standard_id.in_(ids)))
    for link in data.get("prerequisites", []):
        db.add(Prerequisite(standard_id=by_code[link["standard"]].id,
                            prerequisite_id=by_code[link["prerequisite"]].id,
                            provenance=link.get("provenance",
                                                Provenance.UNOFFICIAL_MAPPING.value),
                            method=link["method"]))


def shipped() -> list[Path]:
    """The standards files that ship with Rasikh (content/standards)."""
    return sorted((CONTENT / "standards").glob("*.json"))


def main() -> None:  # pragma: no cover - thin CLI
    from app.db import make_engine, session_scope

    engine = make_engine()
    # --all: every framework Rasikh ships (deploy/deploy.sh). Unchanged files are skipped.
    files = shipped() if sys.argv[1:] == ["--all"] else [Path(a) for a in sys.argv[1:]]
    if not files:
        raise SystemExit("usage: python -m app.modules.standards.importer --all | FILE...")
    for path in files:
        with session_scope(engine) as db:
            r = import_file(db, path)
        state = "imported" if r.changed else "unchanged"
        print(f"{r.framework_code}: {state} ({r.standards} standards, {r.outcomes} outcomes, "
              f"{r.prerequisites} prerequisite links)")


if __name__ == "__main__":  # pragma: no cover
    main()
