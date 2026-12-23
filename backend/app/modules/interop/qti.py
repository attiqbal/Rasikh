"""QTI 3.0 items: write the exam engine's items as QTI 3 XML packages, and read QTI 3 items
from other banks into a school's staging area.

Supported (method `qti-v1`): single-answer choice items and text-entry items (one or several
accepted answers), the two answer types the engine marks deterministically (invariant 1).
Anything else is reported back as unsupported, never guessed.

Reading is defensive: XML is parsed with defusedxml (no entities, no external references), a
package is read in memory with limits on the number and size of files, and every text is kept
as plain text (markup in a stem is flattened, so imported content cannot carry script or HTML
into Rasikh's screens). Standards come from the manifest's LOM classification (source = the
framework code, taxon id = the standard code); unknown codes are dropped and reported.
"""

import hashlib
import io
import json
import re
import zipfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any
from xml.etree.ElementTree import Element, SubElement, tostring  # noqa: S405 (writing only)

from defusedxml import ElementTree as SafeET  # type: ignore[import-untyped]

METHOD_VERSION = "qti-v1"
NS = "http://www.imsglobal.org/xsd/imsqtiasi_v3p0"
CP_NS = "http://www.imsglobal.org/xsd/qti/qtiv3p0/imscp_v1p1"
LOM_NS = "http://ltsc.ieee.org/xsd/LOM"
RESOURCE_TYPE = "imsqti_item_xmlv3p0"
MATCH_CORRECT = "https://purl.imsglobal.org/spec/qti/v3p0/rptemplates/match_correct.xml"
MAP_RESPONSE = "https://purl.imsglobal.org/spec/qti/v3p0/rptemplates/map_response.xml"
MAX_FILES = 500
MAX_FILE_BYTES = 2_000_000
MAX_TOTAL_BYTES = 20_000_000
MAX_TEXT = 4000
_ID_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]{0,99}$")
_OPTION_RE = re.compile(r"^\s*([A-Z])\)\s*(.*)$", re.S)


class QtiError(ValueError):
    pass


@dataclass(frozen=True)
class QtiItemData:
    identifier: str
    title: str
    language: str | None
    interaction: str  # "choice" | "text_entry"
    stem: str
    options: tuple[tuple[str, str], ...]  # (identifier, text); empty for text entry
    correct: tuple[str, ...]  # one choice id, or the accepted text answers
    standard_codes: tuple[str, ...] = ()
    framework_code: str | None = None

    def content(self) -> dict[str, Any]:
        return {"stem": self.stem, "options": [list(o) for o in self.options],
                "correct": list(self.correct), "method": METHOD_VERSION}

    def content_hash(self) -> str:
        blob = json.dumps([self.identifier, self.interaction, self.content(), self.language],
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode()).hexdigest()


@dataclass
class ReadResult:
    items: list[QtiItemData] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)


# ---- from the engine's item content ------------------------------------------------------------

def from_engine(question_id: str, version: int, answer_type: str, content: dict[str, Any],
                standard_codes: Sequence[str] = (), framework_code: str | None = None
                ) -> QtiItemData:
    """An engine item version as QTI data. Only multiple choice and typed answers (words or a
    number) have a QTI form here; other answer types raise QtiError."""
    ident = _safe_id(f"{question_id}-v{version}")
    lang = content.get("lang") or "en"
    stem = _text(str(content.get("stem") or ""))
    if answer_type == "multiple_choice":
        options = tuple(_engine_option(o, i) for i, o in enumerate(content.get("options") or []))
        key = str(content.get("correct_answer") or "")
        if key not in {o[0] for o in options}:
            raise QtiError(f"{question_id}: the key is not one of the options")
        return QtiItemData(ident, question_id, lang, "choice", stem, options, (key,),
                           tuple(standard_codes), framework_code)
    if answer_type in ("student_produced_response", "numeric_entry"):
        accepted = [str(a) for a in content.get("accepted_answers")
                    or [content.get("correct_answer")] if a is not None]
        if not accepted:
            raise QtiError(f"{question_id}: no accepted answer")
        return QtiItemData(ident, question_id, lang, "text_entry", stem, (),
                           tuple(dict.fromkeys(accepted)), tuple(standard_codes), framework_code)
    raise QtiError(f"{question_id}: answer type {answer_type} has no QTI form yet")


def _engine_option(raw: Any, index: int) -> tuple[str, str]:
    if isinstance(raw, dict):
        oid = str(raw.get("id") or raw.get("label") or chr(65 + index))
        return oid, _text(str(raw.get("text") or ""))
    m = _OPTION_RE.match(str(raw))
    if m:
        return m.group(1), _text(m.group(2))
    return chr(65 + index), _text(str(raw))


# ---- writing ---------------------------------------------------------------------------------

def _serialise(root: Element) -> bytes:
    body: bytes = tostring(root, encoding="utf-8", xml_declaration=False)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + body


def item_xml(item: QtiItemData) -> bytes:
    root = Element("qti-assessment-item", {
        "xmlns": NS, "identifier": item.identifier, "title": item.title[:200],
        "adaptive": "false", "time-dependent": "false"})
    if item.language:
        root.set("{http://www.w3.org/XML/1998/namespace}lang", item.language)
    if item.interaction == "choice":
        decl = SubElement(root, "qti-response-declaration", {
            "identifier": "RESPONSE", "cardinality": "single", "base-type": "identifier"})
        cr = SubElement(decl, "qti-correct-response")
        SubElement(cr, "qti-value").text = item.correct[0]
    else:
        decl = SubElement(root, "qti-response-declaration", {
            "identifier": "RESPONSE", "cardinality": "single", "base-type": "string"})
        cr = SubElement(decl, "qti-correct-response")
        SubElement(cr, "qti-value").text = item.correct[0]
        mapping = SubElement(decl, "qti-mapping", {"default-value": "0"})
        for answer in item.correct:
            SubElement(mapping, "qti-map-entry", {"map-key": answer, "mapped-value": "1"})
    SubElement(root, "qti-outcome-declaration", {
        "identifier": "SCORE", "cardinality": "single", "base-type": "float"})
    body = SubElement(root, "qti-item-body")
    if item.language == "ar":
        body.set("dir", "rtl")
    SubElement(body, "p").text = item.stem
    if item.interaction == "choice":
        inter = SubElement(body, "qti-choice-interaction", {
            "response-identifier": "RESPONSE", "shuffle": "false", "max-choices": "1"})
        for oid, text in item.options:
            SubElement(inter, "qti-simple-choice", {"identifier": oid}).text = text
        template = MATCH_CORRECT
    else:
        para = SubElement(body, "p")
        SubElement(para, "qti-text-entry-interaction", {"response-identifier": "RESPONSE"})
        template = MAP_RESPONSE
    SubElement(root, "qti-response-processing", {"template": template})
    return _serialise(root)


def manifest_xml(items: Sequence[QtiItemData]) -> bytes:
    root = Element("manifest", {"xmlns": CP_NS, "identifier": "rasikh-qti-export"})
    SubElement(root, "organizations")
    resources = SubElement(root, "resources")
    for item in items:
        res = SubElement(resources, "resource", {
            "identifier": item.identifier, "type": RESOURCE_TYPE,
            "href": f"items/{item.identifier}.xml"})
        if item.standard_codes:
            meta = SubElement(res, "metadata")
            lom = SubElement(meta, "lom", {"xmlns": LOM_NS})
            cls = SubElement(lom, "classification")
            purpose = SubElement(cls, "purpose")
            SubElement(purpose, "value").text = "educational objective"
            path = SubElement(cls, "taxonPath")
            src = SubElement(path, "source")
            SubElement(src, "string").text = item.framework_code or ""
            for code in item.standard_codes:
                SubElement(SubElement(path, "taxon"), "id").text = code
        SubElement(res, "file", {"href": f"items/{item.identifier}.xml"})
    return _serialise(root)


def package(items: Sequence[QtiItemData]) -> bytes:
    """A QTI 3 content package (zip) with a manifest and one file per item. Deterministic:
    fixed file times, so the same items give the same bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name: str, data: bytes) -> None:
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
        put("imsmanifest.xml", manifest_xml(items))
        for item in items:
            put(f"items/{item.identifier}.xml", item_xml(item))
    return buf.getvalue()


# ---- reading ---------------------------------------------------------------------------------

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el: Element, name: str) -> Element | None:
    for child in el.iter():
        if _local(child.tag) == name:
            return child
    return None


def _all(el: Element, name: str) -> list[Element]:
    return [c for c in el.iter() if _local(c.tag) == name]


def _text(raw: str) -> str:
    text = " ".join(raw.split())
    if len(text) > MAX_TEXT:
        raise QtiError("a text is longer than Rasikh accepts")
    return text


def _flat(el: Element, skip: Iterable[str] = ()) -> str:
    skipped = set(skip)

    def walk(e: Element) -> Iterable[str]:
        if _local(e.tag) in skipped:
            if e.tail:
                yield e.tail
            return
        if e.text:
            yield e.text
        for c in e:
            yield from walk(c)
        if e.tail:
            yield e.tail
    parts = [el.text or ""] + [p for c in el for p in walk(c)]
    return _text(" ".join(parts))


def _safe_id(raw: str) -> str:
    if not _ID_RE.match(raw):
        raise QtiError(f"identifier {raw[:40]!r} is not a valid QTI identifier")
    return raw


def parse_item(data: bytes, standard_codes: Sequence[str] = (),
               framework_code: str | None = None) -> QtiItemData:
    try:
        root = SafeET.fromstring(data)
    except Exception as exc:  # defusedxml raises several types; all mean "not acceptable"
        raise QtiError(f"not well-formed or unsafe XML ({type(exc).__name__})") from None
    if _local(root.tag) != "qti-assessment-item":
        raise QtiError("not a QTI 3 assessment item")
    ident = _safe_id(root.get("identifier") or "")
    title = _text(root.get("title") or ident)[:200]
    lang = root.get("{http://www.w3.org/XML/1998/namespace}lang")
    body = _find(root, "qti-item-body")
    if body is None:
        raise QtiError(f"{ident}: no item body")
    interactions = [c for c in body.iter() if _local(c.tag).endswith("-interaction")]
    if len(interactions) != 1:
        raise QtiError(f"{ident}: Rasikh reads items with exactly one interaction")
    inter = interactions[0]
    kind = _local(inter.tag)
    decl = _find(root, "qti-response-declaration")
    values = [(v.text or "").strip() for v in _all(decl, "qti-value")] if decl is not None else []
    mapped = [e.get("map-key", "").strip() for e in _all(decl, "qti-map-entry")
              if float(e.get("mapped-value") or 0) > 0] if decl is not None else []
    prompt = _find(inter, "qti-prompt")
    stem_parts = [_flat(body, skip=("qti-choice-interaction", "qti-text-entry-interaction"))]
    if prompt is not None:
        stem_parts.append(_flat(prompt))
    stem = _text(" ".join(p for p in stem_parts if p))
    if not stem:
        raise QtiError(f"{ident}: the stem is empty")
    if kind == "qti-choice-interaction":
        if (inter.get("max-choices") or "1") != "1" or len(values) != 1:
            raise QtiError(f"{ident}: only single-answer choice items are supported")
        options = tuple((_safe_id(c.get("identifier") or ""), _flat(c))
                        for c in _all(inter, "qti-simple-choice"))
        if len(options) < 2 or values[0] not in {o[0] for o in options}:
            raise QtiError(f"{ident}: the correct response is not one of the choices")
        return QtiItemData(ident, title, lang, "choice", stem, options, (values[0],),
                           tuple(standard_codes), framework_code)
    if kind == "qti-text-entry-interaction":
        accepted = tuple(dict.fromkeys(a for a in [*values, *mapped] if a))
        if not accepted:
            raise QtiError(f"{ident}: no correct response")
        return QtiItemData(ident, title, lang, "text_entry", stem, (), accepted,
                           tuple(standard_codes), framework_code)
    raise QtiError(f"{ident}: {kind} is not supported yet")


def _manifest_standards(data: bytes) -> dict[str, tuple[str | None, tuple[str, ...]]]:
    root = SafeET.fromstring(data)
    out: dict[str, tuple[str | None, tuple[str, ...]]] = {}
    for res in _all(root, "resource"):
        href = res.get("href") or next((f.get("href") for f in _all(res, "file")), None)
        if not href:
            continue
        source = _find(res, "source")
        fw = None
        if source is not None:
            s = _find(source, "string")
            fw = (s.text or "").strip() if s is not None else (source.text or "").strip()
        codes = tuple((t.text or "").strip() for t in _all(res, "id") if (t.text or "").strip())
        out[href] = (fw or None, codes)
    return out


def read(filename: str, data: bytes) -> ReadResult:
    """Items from one XML file or a zip package. Never raises for a bad item: each problem is
    an entry in `errors`, so a reviewer sees the whole picture."""
    result = ReadResult()
    if not zipfile.is_zipfile(io.BytesIO(data)):
        try:
            result.items.append(parse_item(data))
        except QtiError as exc:
            result.errors.append({"file": filename[:100], "error": str(exc)})
        return result
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES:
            raise QtiError(f"the package has more than {MAX_FILES} files")
        if sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
            raise QtiError("the package is too large once unpacked")
        names = {i.filename for i in infos}
        meta: dict[str, tuple[str | None, tuple[str, ...]]] = {}
        if "imsmanifest.xml" in names:
            try:
                meta = _manifest_standards(z.read("imsmanifest.xml"))
            except Exception:  # noqa: BLE001 - a bad manifest only loses the standards
                result.errors.append({"file": "imsmanifest.xml", "error": "unreadable manifest"})
        for info in infos:
            if info.filename == "imsmanifest.xml" or not info.filename.endswith(".xml"):
                continue
            if info.file_size > MAX_FILE_BYTES:
                result.errors.append({"file": info.filename[:100], "error": "file too large"})
                continue
            fw, codes = meta.get(info.filename, (None, ()))
            try:
                result.items.append(parse_item(z.read(info), codes, fw))
            except QtiError as exc:
                result.errors.append({"file": info.filename[:100], "error": str(exc)})
    return result
