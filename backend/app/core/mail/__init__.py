"""Branded email templates: one layout, one catalogue, HTML and plain text from the same spec.

See docs/product/EMAILS.md. Nothing here sends mail; `catalog` builds `EmailMessage` objects and
the sender in `app.core.email` delivers them.
"""

from app.core.mail.catalog import CATALOG, MailContext, build
from app.core.mail.layout import Button, ExamInfo, Spec, render_html, render_text

__all__ = ["CATALOG", "Button", "ExamInfo", "MailContext", "Spec", "build", "render_html",
           "render_text"]
