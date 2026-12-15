"""CASE 1.0 (1EdTech Competencies and Academic Standards Exchange) export of a standards
framework, so an LMS, an item bank or the ministry's systems can read Qatar's standards with the
same codes Rasikh tags everything with.

Deterministic (invariant 3, method `case-export-v1`): identifiers are UUIDv5 of the framework
code and the standard code, so a re-import of the same file exports the same identifiers and a
partner's links survive. The export is built from the database on request; nothing is edited.

Honesty rules (placeholder guard, H4/H5):
- `adoptionStatus` is "Adopted" only for an official framework whose wording is verified; a
  machine-extracted wording or a Rasikh mapping is "Draft", with the reason in `notes`.
- Rasikh is never named as the publisher of a ministry framework: it is the `creator` of the
  export only, and the publisher comes from the file's source.
- Prerequisite links are Rasikh's derivation: exported as `precedes` with a note saying so.

CASE has one statement per item: the source language's wording is `fullStatement` and the
other language, where there is one, is `alternativeLabel`.
"""

import uuid
from typing import Any

from app.modules.standards.provenance import Provenance
from app.modules.standards.service import FrameworkExport

METHOD_VERSION = "case-export-v1"
NAMESPACE = uuid.UUID("6b1d2c55-3a0e-5b8a-9c41-7f3e2d1a0b10")  # Rasikh CASE namespace (fixed)
PATH = "/ims/case/v1p0"
CREATOR = "Rasikh (export of the published standards)"


def ident(framework_code: str, local: str = "") -> str:
    return str(uuid.uuid5(NAMESPACE, f"{framework_code}#{local}"))


def education_level(grade: int) -> str:
    return "KG" if grade == 0 else f"{grade:02d}"


def adoption_status(ex: FrameworkExport) -> str:
    fw = ex.framework
    official = fw.provenance is Provenance.OFFICIAL and fw.text_status == "verified"
    return "Adopted" if official else "Draft"


def _notes(ex: FrameworkExport) -> str:
    fw = ex.framework
    parts: list[str] = []
    if fw.provenance is not Provenance.OFFICIAL:
        parts.append(f"Provenance: {fw.provenance.value}. Not official.")
    if fw.text_status != "verified":
        parts.append(f"Wording status: {fw.text_status}; proof-read against the source before "
                     "quoting it as official.")
    parts.append("Prerequisite (precedes) links are Rasikh's own mapping, not the publisher's.")
    return " ".join(parts)


def _texts(lang: str, ar: str | None, en: str | None) -> tuple[str, str | None]:
    primary, other = (ar, en) if lang == "ar" else (en, ar)
    return (primary or other or ""), (other if primary else None)


def build_package(ex: FrameworkExport, base_url: str) -> dict[str, Any]:
    fw = ex.framework
    code = fw.code
    lang = fw.language
    base = base_url.rstrip("/") + PATH
    doc_id = ident(code)
    changed = ex.loaded_at
    doc_ref = {"title": fw.title_en or fw.title_ar or code, "identifier": doc_id,
               "uri": f"{base}/CFDocuments/{doc_id}"}

    def item_ref(item_id: str, title: str) -> dict[str, str]:
        return {"title": title[:200], "identifier": item_id, "uri": f"{base}/CFItems/{item_id}"}

    items: list[dict[str, Any]] = []
    assocs: list[dict[str, Any]] = []
    refs: dict[str, dict[str, str]] = {}

    def add_item(local: str, statement: str, alt: str | None, kind: str, human: str | None,
                 levels: list[str] | None = None) -> str:
        item_id = ident(code, local)
        row: dict[str, Any] = {
            "identifier": item_id, "uri": f"{base}/CFItems/{item_id}",
            "CFDocumentURI": doc_ref, "fullStatement": statement, "CFItemType": kind,
            "language": lang, "lastChangeDateTime": changed,
        }
        if alt:
            row["alternativeLabel"] = alt
        if human:
            row["humanCodingScheme"] = human
        if levels:
            row["educationLevel"] = levels
        items.append(row)
        refs[local] = item_ref(item_id, human or statement)
        return item_id

    def child_of(child: str, parent: str | None) -> None:
        origin = refs[child]
        dest = refs[parent] if parent else doc_ref
        a_id = ident(code, f"assoc:isChildOf:{child}:{parent or ''}")
        assocs.append({"identifier": a_id, "uri": f"{base}/CFAssociations/{a_id}",
                       "associationType": "isChildOf", "CFDocumentURI": doc_ref,
                       "originNodeURI": origin, "destinationNodeURI": dest,
                       "lastChangeDateTime": changed})

    for dcode, ar, en in ex.domains:
        stmt, alt = _texts(lang, ar, en)
        add_item(f"domain:{dcode}", stmt or dcode, alt, "Domain", None)
        child_of(f"domain:{dcode}", None)
    for band, number, dcode, ar, en in ex.strands:
        local = f"strand:{band}:{number}"
        stmt, alt = _texts(lang, ar, en)
        add_item(local, stmt or f"{band} {number}", alt, "Strand", None)
        child_of(local, f"domain:{dcode}")
    for scode, grade, stream, band, number, ar, en in ex.standards:
        stmt, alt = _texts(lang, ar, en)
        add_item(f"std:{scode}", stmt, alt, "Standard", scode, [education_level(grade)])
        child_of(f"std:{scode}", f"strand:{band}:{number}")
        if stream:
            items[-1]["notes"] = f"Grades 11-12 track: {stream}."
    for scode, ocode, ar, en in ex.outcomes:
        stmt, alt = _texts(lang, ar, en)
        add_item(f"std:{ocode}", stmt, alt, "Learning outcome", ocode)
        child_of(f"std:{ocode}", f"std:{scode}")
    for scode, pcode in ex.prerequisites:
        a_id = ident(code, f"assoc:precedes:{pcode}:{scode}")
        assocs.append({"identifier": a_id, "uri": f"{base}/CFAssociations/{a_id}",
                       "associationType": "precedes", "CFDocumentURI": doc_ref,
                       "originNodeURI": refs[f"std:{pcode}"],
                       "destinationNodeURI": refs[f"std:{scode}"],
                       "notes": "Rasikh mapping (unofficial), for planning only.",
                       "lastChangeDateTime": changed})

    document = _document(ex, base)
    return {"CFDocument": document, "CFItems": items, "CFAssociations": assocs}


def _document(ex: FrameworkExport, base: str) -> dict[str, Any]:
    fw = ex.framework
    code = fw.code
    lang = fw.language
    doc_id = ident(code)
    changed = ex.loaded_at
    doc_ref = {"uri": f"{base}/CFDocuments/{doc_id}"}
    src = ex.source
    document: dict[str, Any] = {
        "identifier": doc_id, "uri": doc_ref["uri"], "creator": CREATOR,
        "title": fw.title_en or fw.title_ar or code, "lastChangeDateTime": changed,
        "language": lang, "version": ex.version, "adoptionStatus": adoption_status(ex),
        "subject": [fw.subject], "notes": _notes(ex),
        "CFPackageURI": {"title": code, "identifier": doc_id,
                         "uri": f"{base}/CFPackages/{doc_id}"},
    }
    if fw.title_ar and lang == "ar":
        document["title"] = fw.title_ar
    if src.get("publisher"):
        document["publisher"] = str(src["publisher"])
    if src.get("url"):
        document["officialSourceURL"] = str(src["url"])
    if src.get("title"):
        document["description"] = str(src["title"])
    return document


def document_summary(ex: FrameworkExport, base_url: str) -> dict[str, Any]:
    return _document(ex, base_url.rstrip("/") + PATH)
