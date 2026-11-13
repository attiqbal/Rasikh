"""The shared email layout. Pure functions: a `Spec` in, HTML and plain text out.

Rules this file keeps (so every template inherits them):
- Everything is escaped. Names and links from the database never reach the page unescaped.
- Layout uses tables and inline CSS, the only thing every mail client supports. A small <style>
  block adds dark mode and phone width for clients that read it; the email is already readable
  without it.
- The button is a table cell with a background colour, so it still shows as a button in Outlook.
- Images are hosted PNGs with alt text (clients block SVG). The wordmark is also real text, so the
  brand shows even when images are off.
- No tracking pixels and no tracked links (invariant 8: no unnecessary personal data).
- Every email carries a plain-text twin made from the same spec, so the two cannot drift.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

# Brand colours: the "Poster" palette from web/app/globals.css.
BLACK = "#141414"
CHARCOAL = "#232323"
CREAM = "#fdf9f0"
LIME = "#c7ff69"
ORANGE = "#ff6d38"
INK = "#232323"
INK_SOFT = "#57534b"  # 7.3:1 on cream
MUTED_ON_DARK = "#aaa59b"  # 7.2:1 on black
HAIRLINE = "#e4dfd3"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
DISPLAY = "'Arial Black','Archivo Black',Impact,Helvetica,Arial,sans-serif"

# Categories decide the footer reason line and whether the email can be turned off.
CATEGORIES = {
    "security": "You are getting this because of a security-related action on your account. "
    "We send these even if you turn other emails off.",
    "account": "You are getting this because of something you did on Examutor, such as "
    "creating an account or adding a student.",
    "billing": "You are getting this because of a purchase, code or refund on your account.",
    "learning": "You are getting this study email because you have an Examutor account. "
    "You can change which study emails you get in your account.",
}
NO_OFFICIAL_SCORE = (
    "Mock results are Examutor estimates, never official scores. We will never ask you for your "
    "official score."
)
GENERAL_DISCLAIMER = (
    "Examutor is an independent practice service. It is not affiliated with or endorsed by "
    "College Board, ETS, GMAC or CFA Institute."
)


@dataclass(frozen=True)
class Button:
    label: str
    url: str


@dataclass(frozen=True)
class ExamInfo:
    """What an email needs to say about an exam. Built by the caller from content/exams.json."""

    id: str
    name: str
    short: str
    disclaimer: str


@dataclass(frozen=True)
class Brand:
    """Where the images live and what the footer says. Built from Settings by `MailContext`."""

    base_url: str
    support_email: str
    privacy_email: str
    legal_entity: str = ""
    company_number: str = ""
    legal_address: str = ""
    terms_url: str = ""
    privacy_url: str = ""
    preferences_url: str = ""
    asset_base: str = ""  # where /email/* images live; defaults to base_url (previews override)

    def asset(self, name: str) -> str:
        return f"{(self.asset_base or self.base_url).rstrip('/')}/email/{name}"


@dataclass(frozen=True)
class Spec:
    kind: str
    subject: str
    preheader: str
    heading: str
    category: str  # a key of CATEGORIES
    icon: str = "mail"  # file stem in web/public/email/icons
    greeting: str = ""  # e.g. "Hi Ali," (empty = none)
    paragraphs: tuple[str, ...] = ()
    steps: tuple[str, ...] = ()
    facts: tuple[tuple[str, str], ...] = ()
    button: Button | None = None
    after: tuple[str, ...] = ()  # paragraphs below the button
    note: tuple[str, str] | None = None  # (title, body) callout
    exam: ExamInfo | None = None
    estimate_notice: bool = False  # add the "estimates, never official" line
    extra: dict[str, str] = field(default_factory=dict)  # reserved; never rendered unescaped


def _p(text: str, style: str = "") -> str:
    return (
        f'<p class="ink" style="margin:0 0 16px;font:400 16px/1.6 {FONT};color:{INK};{style}">'
        f"{escape(text)}</p>"
    )


def _button(b: Button) -> str:
    url = escape(b.url, quote=True)
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'style="margin:8px 0 20px"><tr>'
        f'<td align="center" bgcolor="{LIME}" style="background:{LIME};border-radius:999px;">'
        f'<a href="{url}" target="_blank" style="display:inline-block;padding:15px 30px;'
        f"font:700 16px/1 {FONT};color:{BLACK};text-decoration:none;border-radius:999px;"
        f'border:2px solid {BLACK};">{escape(b.label)}</a></td></tr></table>'
        f'<p class="soft" style="margin:0 0 20px;font:400 13px/1.5 {FONT};color:{INK_SOFT};">'
        f'Button not working? Copy this link into your browser:<br>'
        f'<a href="{url}" style="color:{INK};word-break:break-all;">{escape(b.url)}</a></p>'
    )


def _steps(steps: tuple[str, ...]) -> str:
    rows = []
    for i, s in enumerate(steps, 1):
        rows.append(
            "<tr>"
            f'<td valign="top" width="36" style="padding:0 0 12px">'
            f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td align="center" width="28" height="28" bgcolor="{BLACK}" '
            f'style="background:{BLACK};border-radius:14px;font:700 14px/28px {FONT};'
            f'color:{LIME};">{i}</td></tr></table></td>'
            f'<td valign="top" class="ink" style="padding:3px 0 12px;font:400 16px/1.5 {FONT};'
            f'color:{INK};">{escape(s)}</td></tr>'
        )
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" '
        f'style="margin:0 0 8px">{"".join(rows)}</table>'
    )


def _facts(facts: tuple[tuple[str, str], ...]) -> str:
    rows = "".join(
        "<tr>"
        f'<td class="soft rule" valign="top" style="padding:10px 12px 10px 0;'
        f"border-top:1px solid {HAIRLINE};font:400 14px/1.4 {FONT};color:{INK_SOFT};"
        f'width:38%">{escape(k)}</td>'
        f'<td class="ink rule" valign="top" style="padding:10px 0;border-top:1px solid {HAIRLINE};'
        f'font:600 14px/1.4 {FONT};color:{INK};">{escape(v)}</td></tr>'
        for k, v in facts
    )
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" '
        f'style="margin:4px 0 20px;border-bottom:1px solid {HAIRLINE}">{rows}</table>'
    )


def _note(title: str, body: str) -> str:
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" '
        'style="margin:4px 0 20px"><tr>'
        f'<td width="4" bgcolor="{ORANGE}" style="background:{ORANGE};font-size:0;'
        'line-height:0;">&nbsp;</td>'
        f'<td class="note" bgcolor="#f4efe3" style="background:#f4efe3;padding:14px 16px;">'
        f'<p class="ink" style="margin:0 0 4px;font:700 14px/1.4 {FONT};color:{INK};">'
        f"{escape(title)}</p>"
        f'<p class="ink" style="margin:0;font:400 14px/1.55 {FONT};color:{INK};">'
        f"{escape(body)}</p></td></tr></table>"
    )


def footer_lines(spec: Spec, brand: Brand) -> list[str]:
    lines = [CATEGORIES[spec.category]]
    if spec.category == "learning" and brand.preferences_url:
        lines.append(f"Email preferences: {brand.preferences_url}")
    lines.append(spec.exam.disclaimer if spec.exam and spec.exam.disclaimer else GENERAL_DISCLAIMER)
    if spec.estimate_notice:
        lines.append(NO_OFFICIAL_SCORE)
    lines.append(f"Questions? Write to {brand.support_email}. Privacy: {brand.privacy_email}.")
    entity = brand.legal_entity
    if entity and brand.company_number:
        entity = (f"Examutor is a trading name of {entity}, a company registered in England and "
                  f"Wales (company number {brand.company_number})")
    legal = " · ".join(x for x in (entity, brand.legal_address) if x)
    if legal:
        lines.append(legal)
    links = [f"{n}: {u}" for n, u in (("Terms", brand.terms_url),
                                       ("Privacy policy", brand.privacy_url)) if u]
    if links:
        lines.append(" · ".join(links))
    return lines


def render_text(spec: Spec, brand: Brand) -> str:
    out: list[str] = [spec.heading.upper(), ""]
    if spec.greeting:
        out += [spec.greeting, ""]
    for p in spec.paragraphs:
        out += [p, ""]
    for i, s in enumerate(spec.steps, 1):
        out.append(f"{i}. {s}")
    if spec.steps:
        out.append("")
    for k, v in spec.facts:
        out.append(f"{k}: {v}")
    if spec.facts:
        out.append("")
    if spec.button:
        out += [f"{spec.button.label}:", spec.button.url, ""]
    for p in spec.after:
        out += [p, ""]
    if spec.note:
        out += [f"{spec.note[0]}: {spec.note[1]}", ""]
    out += ["--", "Examutor", *footer_lines(spec, brand)]
    return "\n".join(out) + "\n"


def render_html(spec: Spec, brand: Brand) -> str:
    logo = escape(brand.asset("logo-mark.png"), quote=True)
    icon = escape(brand.asset(f"icons/{spec.icon}.png"), quote=True)
    body: list[str] = []
    if spec.greeting:
        body.append(_p(spec.greeting, "font-weight:600;"))
    body += [_p(t) for t in spec.paragraphs]
    if spec.steps:
        body.append(_steps(spec.steps))
    if spec.facts:
        body.append(_facts(spec.facts))
    if spec.button:
        body.append(_button(spec.button))
    body += [_p(t) for t in spec.after]
    if spec.note:
        body.append(_note(*spec.note))

    def small(text: str) -> str:
        return (
            f'<p class="muted" style="margin:0 0 10px;font:400 12px/1.6 {FONT};'
            f'color:{MUTED_ON_DARK};">{escape(text)}</p>'
        )

    foot = [small(x) for x in footer_lines(spec, brand) if not x.startswith(("Terms", "Privacy policy"))]
    links = [(n, u) for n, u in (("Terms", brand.terms_url),
                                 ("Privacy policy", brand.privacy_url)) if u]
    if links:
        anchors = " · ".join(
            f'<a href="{escape(u, quote=True)}" style="color:{LIME};">{escape(n)}</a>'
            for n, u in links
        )
        foot.append(
            f'<p style="margin:0 0 10px;font:400 12px/1.6 {FONT};color:{MUTED_ON_DARK};">'
            f"{anchors}</p>"
        )
    pre = escape(spec.preheader)
    return f"""<!doctype html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>{escape(spec.subject)}</title>
<style>
  body {{ margin:0; padding:0; background:{BLACK}; }}
  a {{ color:inherit; }}
  @media (max-width:620px) {{
    .wrap {{ width:100% !important; }}
    .pad {{ padding:24px 20px !important; }}
    .h1 {{ font-size:26px !important; }}
  }}
  @media (prefers-color-scheme:dark) {{
    .card {{ background:{CHARCOAL} !important; }}
    .ink, .h1 {{ color:#e9e5dc !important; }}
    .soft {{ color:#bdb8ad !important; }}
    .rule {{ border-color:#3a3835 !important; }}
    .note {{ background:#2e2c28 !important; }}
  }}
</style>
</head>
<body style="margin:0;padding:0;background:{BLACK};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{BLACK};font-size:1px;">{pre}&#847;&zwnj;&nbsp;&#847;&zwnj;&nbsp;&#847;&zwnj;&nbsp;</div>
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" bgcolor="{BLACK}" style="background:{BLACK};">
<tr><td align="center" style="padding:28px 12px 36px;">
<table role="presentation" class="wrap" cellpadding="0" cellspacing="0" border="0" width="600" style="width:600px;max-width:600px;">
  <tr><td style="padding:0 4px 20px;">
    <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
      <td valign="middle"><img src="{logo}" width="44" height="44" alt="Examutor" style="display:block;border:0;border-radius:11px;"></td>
      <td valign="middle" style="padding-left:12px;font:400 20px/1 {DISPLAY};letter-spacing:-0.02em;color:{CREAM};text-transform:uppercase;">Examutor</td>
    </tr></table>
  </td></tr>
  <tr><td class="card" bgcolor="{CREAM}" style="background:{CREAM};border-radius:20px;overflow:hidden;">
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%"><tr>
      <td width="60%" height="6" bgcolor="{LIME}" style="background:{LIME};font-size:0;line-height:0;">&nbsp;</td>
      <td width="40%" height="6" bgcolor="{ORANGE}" style="background:{ORANGE};font-size:0;line-height:0;">&nbsp;</td>
    </tr></table>
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%"><tr>
      <td class="pad" style="padding:36px 40px 28px;">
        <img src="{icon}" width="56" height="56" alt="" style="display:block;border:0;margin:0 0 20px;">
        <h1 class="h1" style="margin:0 0 20px;font:400 30px/1.15 {DISPLAY};letter-spacing:-0.02em;color:{BLACK};">{escape(spec.heading)}</h1>
        {"".join(body)}
      </td>
    </tr></table>
  </td></tr>
  <tr><td style="padding:24px 8px 0;">
    {"".join(foot)}
  </td></tr>
</table>
</td></tr></table>
</body>
</html>
"""
