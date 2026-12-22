"""Text from a PDF a teacher adds to a study notebook (deterministic code, no AI).

The PDF is read once, on the server, and only its text is kept: the notebook stores a snapshot
of the words, page by page, so a citation can say which page it came from. The file itself is
not stored. Scanned pages (pictures of text) have no text to read; a PDF with none is refused
rather than guessed at. Arabic presentation forms are folded to ordinary letters (NFKC), so
search and citations work on the same letters a pupil types.
"""
from __future__ import annotations

import io
import logging
import re
import unicodedata
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 200


log = logging.getLogger(__name__)


class PdfRefused(ValueError):
    """The PDF cannot be used; the message is safe to show to the teacher."""


@dataclass(frozen=True)
class PdfPage:
    number: int  # 1-based, as printed in a PDF viewer
    text: str


def _clean(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw).replace("\r\n", "\n").replace("\x00", "")
    # Words split across a line end with a hyphen are joined; single line breaks inside a
    # paragraph become spaces; blank lines stay paragraph breaks.
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    return "\n\n".join(p for p in paras if p)


def pdf_pages(data: bytes) -> list[PdfPage]:
    """The text of each page that has any. Raises PdfRefused with a reason a teacher can act on."""
    if len(data) > MAX_PDF_BYTES:
        raise PdfRefused(f"pdf_too_large: at most {MAX_PDF_BYTES // (1024 * 1024)} MB")
    if not data.startswith(b"%PDF-"):
        raise PdfRefused("not_a_pdf")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise PdfRefused("pdf_locked: remove the password and add it again")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise PdfRefused(f"pdf_too_long: at most {MAX_PDF_PAGES} pages")
        pages = []
        for i, page in enumerate(reader.pages):
            text = _clean(page.extract_text() or "")
            if text:
                pages.append(PdfPage(i + 1, text))
    except PdfRefused:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError, RecursionError) as exc:
        log.info("pdf source unreadable: %s", type(exc).__name__)  # no content in logs
        raise PdfRefused("pdf_unreadable") from None
    if not pages:
        raise PdfRefused("pdf_no_text: the pages look like pictures (a scan); add a PDF with text")
    return pages
