# ruff: noqa: F811  (fixtures are imported)
"""PDFs as study notebook sources: the text is read on the server by deterministic code, kept as
passages with page numbers, masked like a teacher's note; the file itself is not kept. Scans,
locked or broken files are refused with a reason a teacher can act on."""
from __future__ import annotations

import io

import pytest
from pypdf import PdfWriter

from app.modules.study_space import pdf_text
from app.modules.study_space.service import Refused
from tests.test_study_space import NOW, World, _notebook, world  # noqa: F401


def make_pdf(pages: list[str]) -> bytes:
    """A small real PDF with one line of Helvetica text per page (offsets computed)."""
    objs: list[bytes] = []
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    font = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        body = "".join(f"BT /F1 12 Tf 72 {720 - 16 * j} Td ({line}) Tj ET\n"
                       for j, line in enumerate(text.split("\n"))).encode()
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + 2 * i}"
                    f" 0 R /Resources << /Font << /F1 {font} 0 R >> >> >>".encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(body) + body + b"endstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for n, o in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % n + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
              % (len(objs) + 1, xref))
    return out.getvalue()


def test_pdf_text_is_read_per_page_and_cleaned() -> None:
    pages = pdf_text.pdf_pages(make_pdf(["Plants make glu-", "", "Oxygen is released."]))
    assert [(p.number, p.text) for p in pages] == [(1, "Plants make glu-"),
                                                   (3, "Oxygen is released.")]
    # Arabic presentation forms (common in PDFs) fold to ordinary letters; line-end hyphens join.
    assert pdf_text._clean("\ufe8d\ufedf\ufee8\ufe92\ufe8e\ufe97") == "النبات"
    assert pdf_text._clean("photo-\nsynthesis uses\nlight\n\nNew para") == (
        "photosynthesis uses light\n\nNew para")


def test_unusable_pdfs_are_refused_with_a_reason() -> None:
    with pytest.raises(pdf_text.PdfRefused, match="not_a_pdf"):
        pdf_text.pdf_pages(b"hello")
    with pytest.raises(pdf_text.PdfRefused, match="pdf_no_text"):
        pdf_text.pdf_pages(make_pdf(["", ""]))
    with pytest.raises(pdf_text.PdfRefused, match="pdf_unreadable"):
        pdf_text.pdf_pages(b"%PDF-1.4\n garbage")
    with pytest.raises(pdf_text.PdfRefused, match="pdf_too_large"):
        pdf_text.pdf_pages(b"%PDF-" + b"0" * pdf_text.MAX_PDF_BYTES)
    w = PdfWriter()
    w.add_blank_page(100, 100)
    w.encrypt("secret")
    buf = io.BytesIO()
    w.write(buf)
    with pytest.raises(pdf_text.PdfRefused, match="pdf_locked"):
        pdf_text.pdf_pages(buf.getvalue())


def test_a_teacher_adds_a_pdf_to_a_notebook_and_citations_know_the_page(world: World) -> None:
    w = world
    nid = _notebook(w)
    data = make_pdf(["Chlorophyll absorbs light.", "Write to t@school.qa for help."])
    src = w.svc.add_source(w.teacher, nid, kind="pdf", pdf=data, title="Worksheet",
                           client_key="s-pdf", now=NOW)
    assert src.kind == "pdf" and src.title == "Worksheet" and src.ref_version == 2
    assert [(p["page"], p["text"]) for p in src.passages] == [
        ("1", "Chlorophyll absorbs light."), ("2", "Write to [email] for help.")]
    # Same key again: the same source, not a second copy.
    again = w.svc.add_source(w.teacher, nid, kind="pdf", pdf=data, client_key="s-pdf", now=NOW)
    assert again.id == src.id
    # Pupils find it like any other source.
    hits = w.svc.find(w.teacher, w.pupils[1], nid, "What absorbs light?")
    assert any("Chlorophyll" in h["text"] for h in hits)
    with pytest.raises(Refused, match="pdf_no_text"):
        w.svc.add_source(w.teacher, nid, kind="pdf", pdf=make_pdf([""]), client_key="s-pdf2",
                         now=NOW)
    with pytest.raises(Refused, match="pdf file needed"):
        w.svc.add_source(w.teacher, nid, kind="pdf", client_key="s-pdf3", now=NOW)


def test_the_api_takes_the_pdf_as_base64_and_refuses_anything_else() -> None:
    import base64

    from fastapi import HTTPException

    from app.modules.study_space.api import _pdf
    data = make_pdf(["x"])
    assert _pdf(base64.b64encode(data).decode()) == data and _pdf(None) is None
    with pytest.raises(HTTPException) as e:
        _pdf("not base64!")
    assert e.value.status_code == 422
