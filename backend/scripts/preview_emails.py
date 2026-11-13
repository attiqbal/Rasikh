"""Writes every email template (sample data) to a folder as HTML and text, plus an index page.

    uv run python scripts/preview_emails.py /tmp/email-previews

Images load from web/public/email via file:// links so the previews work offline. Nothing is
sent. Screenshots: node ../scripts/email/shoot.mjs /tmp/email-previews
"""

import sys
from html import escape
from pathlib import Path

from app.config import Settings
from app.core.mail import CATALOG, MailContext, build
from app.core.mail.samples import SAMPLES

PUBLIC = Path(__file__).resolve().parents[2] / "web" / "public"


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    ctx = MailContext.from_settings(Settings(
        public_base_url="https://examutor.com",
        legal_entity="Maiz AI Ltd", company_number="17579512",
        legal_address="20 Wenlock Road, London, N1 7GU, England",
        terms_url="https://examutor.com/terms", privacy_url="https://examutor.com/privacy"))
    # Point images at the local files so previews render offline.
    brand = ctx.brand.__class__(**{**ctx.brand.__dict__, "asset_base": PUBLIC.as_uri()})
    local = MailContext(brand)
    rows = []
    for kind, variant, data in SAMPLES:
        name = f"{kind}-{variant}" if variant else kind
        msg = build(local, kind, "learner@example.com", **data)
        (out / f"{name}.html").write_text(msg.html or "", encoding="utf-8")
        (out / f"{name}.txt").write_text(msg.text, encoding="utf-8")
        t = CATALOG[kind]
        rows.append(f'<tr><td><a href="{name}.html">{escape(name)}</a></td>'
                    f"<td>{escape(msg.subject)}</td><td>{t.status}</td>"
                    f"<td>{escape(t.when)}</td><td><a href=\"{name}.txt\">text</a></td></tr>")
    (out / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Examutor emails</title>"
        "<style>body{font:15px system-ui;background:#141414;color:#e9e5dc;padding:24px}"
        "td,th{padding:8px 14px;border-bottom:1px solid #34322f;text-align:left}"
        "a{color:#c7ff69}</style><h1>Examutor email templates</h1>"
        "<table><tr><th>Template</th><th>Subject</th><th>Status</th><th>Sent when</th><th></th>"
        f"</tr>{''.join(rows)}</table>", encoding="utf-8")
    print(f"wrote {len(rows)} previews to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "email-previews"))
