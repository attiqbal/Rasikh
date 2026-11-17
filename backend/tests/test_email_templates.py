"""Branded email templates: every kind renders, escapes input, keeps the policy lines."""

import re
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.email import FakeEmailSender
from app.core.mail import CATALOG, MailContext, build
from app.core.mail.layout import Button, Spec, render_html, render_text
from app.core.mail.samples import GMAT, SAMPLES, SAT
from tests.test_accounts import signup

CTX = MailContext.from_settings(Settings(public_base_url="https://examutor.test"))
ALL = [pytest.param(k, d, id=f"{k}-{v}" if v else k) for k, v, d in SAMPLES]


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self.imgs: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "a":
            self.hrefs.append(a.get("href") or "")
        if tag == "img":
            self.imgs.append(a)


def test_every_catalogue_kind_has_a_sample() -> None:
    assert {k for k, _, _ in SAMPLES} == set(CATALOG)


@pytest.mark.parametrize(("kind", "data"), ALL)
def test_each_template_renders_html_and_text(kind: str, data: dict[str, object]) -> None:
    msg = build(CTX, kind, "a@x.test", **data)
    assert msg.html and msg.text and msg.subject
    assert "\n" not in msg.subject
    parser = _Links()
    parser.feed(msg.html)
    assert all(h.startswith("https://") for h in parser.hrefs), parser.hrefs
    assert parser.imgs and all(i.get("alt") is not None for i in parser.imgs)
    assert all(str(i["src"]).startswith("https://examutor.test/email/") for i in parser.imgs)
    assert "<script" not in msg.html.lower()
    # every link in the button is also readable in the text twin
    for h in parser.hrefs:
        if "token=" in h or h.endswith(("/app", "/sign-in")):
            assert h.split("&amp;")[0] in msg.text or h in msg.text
    # the text twin shows the independence line and a contact
    assert ("not affiliated" in msg.text or "does not endorse" in msg.text)
    assert CTX.brand.support_email in msg.text
    assert "support@examutor.com" in msg.html


@pytest.mark.parametrize(("kind", "data"), ALL)
def test_templates_never_ask_for_official_scores(kind: str, data: dict[str, object]) -> None:
    text = build(CTX, kind, "a@x.test", **data).text.lower()
    for bad in ("send us your score", "your official score", "enter your sat score"):
        assert bad not in text.replace("never ask you for your official score", "")


def test_mock_report_email_labels_the_estimate_and_carries_no_number() -> None:
    msg = build(CTX, "mock_report_ready", "a@x.test", name="Ali", exam=SAT, mock_name="Mock 1",
                link="https://examutor.test/app/exam/1")
    assert "estimate" in msg.text and "never official scores" in msg.text
    assert "never ask you for your official score" in msg.text
    assert not re.search(r"\b\d{3,4}\b", msg.text.replace("examutor", ""))  # no score in the body


def test_user_supplied_text_is_escaped_and_subjects_stay_one_line() -> None:
    evil = 'Sam <script>alert(1)</script>\r\nBcc: x@y.z'
    msg = build(CTX, "guardian_consent", "a@x.test", student=evil, link="https://examutor.test/c",
                exam=SAT)
    assert "<script>alert" not in msg.html and "&lt;script&gt;" in msg.html
    assert "\n" not in msg.subject and "\r" not in msg.subject
    msg = build(CTX, "child_joined", "a@x.test", student=evil)
    assert "\n" not in msg.subject


def test_link_with_quotes_cannot_break_out_of_the_attribute() -> None:
    spec = Spec(kind="t", subject="s", preheader="p", heading="h", category="account",
                button=Button("Go", 'https://x.test/?a="><script>1</script>'))
    html = render_html(spec, CTX.brand)
    assert '"><script>' not in html and "&quot;&gt;&lt;script&gt;" in html


def test_exam_specific_disclaimer_replaces_the_general_one() -> None:
    sat = build(CTX, "guardian_consent", "a@x.test", student="Sam", link="https://x.test/c",
                exam=SAT)
    assert "College Board" in sat.text and "ETS" not in sat.text
    none = build(CTX, "account_exists", "a@x.test")
    assert "College Board, ETS, GMAC or CFA Institute" in none.text
    gmat = build(CTX, "purchase_receipt", "a@x.test", name="A", plan="Prep", amount="USD 99.00",
                 order_ref="EX-1", paid_on="1 Jan", ends="1 Apr", exam=GMAT)
    assert "GMAC" in gmat.text


def test_security_email_without_token_has_no_token_and_account_exists_links_sign_in() -> None:
    msg = build(CTX, "account_exists", "a@x.test")
    assert "token=" not in msg.text and "https://examutor.test/sign-in" in msg.text


def test_footer_links_the_sites_legal_pages_unless_configured_otherwise() -> None:
    plain = build(CTX, "deletion_complete", "a@x.test")
    assert "Terms: https://examutor.test/legal/terms" in plain.text
    assert "https://examutor.test/legal/privacy" in plain.text
    assert ("Examutor is a trading name of Maiz AI Ltd, a company registered in England and Wales "
            "(company number 17579512)") in plain.text
    assert "Maiz AI Ltd" in plain.html
    full = MailContext.from_settings(Settings(
        public_base_url="https://examutor.test", legal_entity="Example Ltd", company_number="",
        legal_address="1 High Street, London", terms_url="https://examutor.test/terms",
        privacy_url="https://examutor.test/privacy"))
    msg = build(full, "deletion_complete", "a@x.test")
    assert "Example Ltd · 1 High Street, London" in msg.text
    assert "https://examutor.test/privacy" in msg.text and "/terms" in msg.html


def test_study_emails_use_the_broadcast_stream_and_others_do_not() -> None:
    assert build(CTX, "study_reminder", "a@x.test", name="A", exam=SAT, minutes=20,
                 focus="Algebra").stream == "broadcast"
    assert build(CTX, "reset_password", "a@x.test", link="https://x.test/r").stream == "outbound"


def test_html_has_preheader_dark_mode_and_phone_width() -> None:
    html = build(CTX, "verify_email", "a@x.test", link="https://x.test/v").html or ""
    assert "prefers-color-scheme:dark" in html and "max-width:620px" in html
    assert 'name="color-scheme"' in html and "Confirm your email" in html
    assert render_text(SAMPLE_SPEC, CTX.brand).endswith("\n")


SAMPLE_SPEC = Spec(kind="t", subject="s", preheader="p", heading="h", category="learning")


def test_live_emails_are_branded_html_with_text_twin(client: TestClient,
                                                      mail: FakeEmailSender) -> None:
    """Sign-up goes out through the new templates (HTML plus plain text)."""
    signup(client, mail, "brand@example.com")  # asserts the 202 and the token link
    msg = mail.sent[0]
    assert msg.subject == "Confirm your Examutor email"
    assert msg.html and "Confirm my email" in msg.html and "/verify-email?token=" in msg.text
    assert "College Board, ETS, GMAC or CFA Institute" in msg.text
    assert 'alt="Examutor"' in msg.html
