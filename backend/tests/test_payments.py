"""Stripe payments: the server sets the price, a package is granted only by a signed webhook whose
amount matches the order, every webhook step is safe to repeat, and refunds take it back."""

import hashlib
import hmac
import json
import time
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.billing import payments as pay
from app.modules.billing import payments_api
from app.modules.billing.models import Grant, Order, Voucher
from app.modules.billing.stripe_client import (
    BadSignature,
    HttpStripe,
    StripeError,
    flatten,
    verify_signature,
)
from tests.test_billing import admin_csrf, make_code
from tests.test_practice import consented_student

SECRET = "whsec_test_secret"  # noqa: S105


class FakeStripe:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.fail = False
        self.refunds: list[str] = []

    def create_refund(self, payment_intent: str, idempotency_key: str) -> dict[str, Any]:
        if self.fail:
            raise StripeError("down")
        self.refunds.append(payment_intent)
        return {"id": f"re_{len(self.refunds)}"}

    def create_checkout_session(
            self, params: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
        if self.fail:
            raise StripeError("down")
        self.created.append(params)
        sid = f"cs_test_{len(self.created)}"
        return {"id": sid, "url": f"https://checkout.stripe.com/c/pay/{sid}"}

    def retrieve_checkout_session(self, session_id: str) -> dict[str, Any]:
        return {"id": session_id}


@pytest.fixture
def stripe() -> Iterator[FakeStripe]:
    fake = FakeStripe()
    s = Settings(serve_unreviewed_items=True, stripe_secret_key="sk_test_x",  # noqa: S106
                 stripe_webhook_secret=SECRET)
    app.dependency_overrides[get_settings] = lambda: s
    app.dependency_overrides[payments_api.get_stripe] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_settings, None)
    app.dependency_overrides.pop(payments_api.get_stripe, None)


def sign(payload: bytes, secret: str = SECRET, at: float | None = None) -> str:
    t = int(at if at is not None else time.time())
    mac = hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={t},v1={mac}"


def send(client: TestClient, event: dict[str, Any], secret: str = SECRET):  # noqa: ANN201
    body = json.dumps(event).encode()
    return client.post("/api/v1/payments/stripe/webhook", content=body,
                       headers={"Stripe-Signature": sign(body, secret),
                                "Content-Type": "application/json"})


def completed(session_id: str, order_id: str, amount: int, event_id: str | None = None,
              status: str = "paid", pi: str = "pi_1", currency: str = "usd") -> dict[str, Any]:
    return {"id": event_id or f"evt_{uuid.uuid4().hex}", "type": "checkout.session.completed",
            "data": {"object": {"id": session_id, "payment_status": status, "amount_total": amount,
                                "amount_subtotal": amount,
                                "currency": currency, "payment_intent": pi,
                                "metadata": {"app": "examutor", "order_id": order_id}}}}


def buy(client: TestClient, sid: str, csrf: dict[str, str], package: str = "prep",
        code: str = "", start_now: bool = True) -> Any:
    return client.post(f"/api/v1/students/{sid}/checkout",
                       json={"package_id": package, "code": code, "start_now": start_now},
                       headers=csrf)


# ---------------------------------------------------------------- unit: the Stripe client
def test_signature_accepts_good_rejects_tampered_old_and_wrong_secret() -> None:
    body = b'{"id":"evt_1"}'
    verify_signature(body, sign(body), SECRET)
    with pytest.raises(BadSignature):
        verify_signature(body + b" ", sign(body), SECRET)
    with pytest.raises(BadSignature):
        verify_signature(body, sign(body, "whsec_other"), SECRET)
    with pytest.raises(BadSignature):
        verify_signature(body, sign(body, at=time.time() - 3600), SECRET)
    with pytest.raises(BadSignature):
        verify_signature(body, "", SECRET)
    with pytest.raises(BadSignature):
        verify_signature(body, sign(body), "")


def test_form_encoding_matches_stripes_nested_style() -> None:
    got = dict(flatten({"mode": "payment", "line_items": [{"quantity": 1, "price_data": {
        "currency": "usd", "unit_amount": 9900}}], "automatic_tax": {"enabled": True}}))
    assert got["line_items[0][price_data][unit_amount]"] == "9900"
    assert got["line_items[0][quantity]"] == "1" and got["automatic_tax[enabled]"] == "true"


def test_http_client_reports_stripe_errors_without_leaking_the_key() -> None:
    import httpx
    c = HttpStripe("sk_test_secretvalue", httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(401, json={"error": {"code": "api_key_invalid"}}))))
    with pytest.raises(StripeError) as exc:
        c.create_checkout_session({"mode": "payment"}, "k")
    assert "sk_test_secretvalue" not in str(exc.value)


# ----------------------------------------------------------------------------- checkout
def test_payments_closed_until_a_key_is_set(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    assert client.get("/api/v1/payments/status").json() == {"enabled": False}
    assert buy(client, sid, csrf).status_code == 503


def test_checkout_uses_the_server_price_and_returns_a_stripe_url(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, "parent@example.com")
    assert client.get("/api/v1/payments/status").json() == {"enabled": True}
    r = buy(client, sid, csrf, "prep")
    assert r.status_code == 200, r.text
    assert r.json()["url"].startswith("https://checkout.stripe.com/")
    line = stripe.created[0]["line_items"][0]["price_data"]
    assert line["unit_amount"] == 9900 and line["currency"] == "usd"
    assert stripe.created[0]["customer_email"] == "parent@example.com"
    order = session.scalars(select(Order)).one()
    assert order.status == "pending" and order.amount_cents == 9900
    assert not session.scalars(select(Grant).where(Grant.source == "payment")).all()  # nothing yet
    # The start-now and refund wording the buyer ticked is kept with the order and sent to Stripe.
    assert order.start_now_terms == pay.START_NOW_TERMS
    assert stripe.created[0]["metadata"]["start_now_terms"] == pay.START_NOW_TERMS


def test_paying_needs_the_start_now_tick_but_a_free_code_does_not(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, "parent@example.com")
    r = buy(client, sid, csrf, "prep", start_now=False)
    assert r.status_code == 409 and "Tick the box" in r.json()["detail"]
    assert not stripe.created and not session.scalars(select(Order)).all()


def test_checkout_rejects_free_unknown_and_other_peoples_students(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe
) -> None:
    sid, csrf = consented_student(client, mail, "parent@example.com")
    assert buy(client, sid, csrf, "free").status_code == 409
    assert buy(client, sid, csrf, "nope_pkg").status_code == 409
    assert buy(client, str(uuid.uuid4()), csrf).status_code == 404
    r = client.post(f"/api/v1/students/{sid}/checkout", json={"package_id": "prep"})
    assert r.status_code in (401, 403)


def test_stripe_outage_gives_a_plain_error_and_no_grant(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe
) -> None:
    sid, csrf = consented_student(client, mail)
    stripe.fail = True
    assert buy(client, sid, csrf).status_code == 503


# ----------------------------------------------------------------------------- webhook
def make_order(client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, package: str = "prep",
               code: str = "", email: str = "parent@example.com",
               ) -> tuple[str, dict[str, str], str, str]:
    sid, csrf = consented_student(client, mail, email)
    r = buy(client, sid, csrf, package, code)
    assert r.status_code == 200, r.text
    return sid, csrf, r.json()["order_id"], f"cs_test_{len(stripe.created)}"


def test_webhook_needs_a_valid_signature(client: TestClient, stripe: FakeStripe) -> None:
    body = json.dumps({"id": "evt_x", "type": "checkout.session.completed"}).encode()
    assert client.post("/api/v1/payments/stripe/webhook", content=body).status_code == 400
    assert client.post("/api/v1/payments/stripe/webhook", content=body,
                       headers={"Stripe-Signature": sign(body, "whsec_wrong")}).status_code == 400


def test_paid_webhook_grants_the_package_once(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    ev = completed(cs, order_id, 9900, event_id="evt_paid_1")
    assert send(client, ev).json() == {"received": "paid"}
    assert send(client, ev).json() == {"received": "duplicate"}  # re-delivery changes nothing
    assert send(client, completed(cs, order_id, 9900)).json() == {"received": "already_paid"}
    grants = session.scalars(select(Grant).where(Grant.source == "payment")).all()
    assert len(grants) == 1 and grants[0].paid_cents == 9900 and grants[0].package_id == "prep"
    mine = client.get(f"/api/v1/students/{sid}/packages").json()
    assert [g["package_id"] for g in mine["current"]] == ["prep"]
    assert "study_plan:prep" in mine["features"]
    assert session.scalars(select(Order)).one().status == "paid"


def test_wrong_amount_or_currency_or_unpaid_never_grants(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    assert send(client, completed(cs, order_id, 100)).json() == {"received": "mismatch"}
    bad = session.scalars(select(Order)).one()
    assert bad.status == "paid_unfulfilled" and "did not match" in (bad.note or "")
    sid2, csrf2, order2, cs2 = make_order(client, mail, stripe, email="other@example.com")
    unpaid = completed(cs2, order2, 9900, status="unpaid")
    assert send(client, unpaid).json() == {"received": "waiting"}
    euros = completed(cs2, order2, 9900, currency="eur")
    assert send(client, euros).json() == {"received": "mismatch"}
    assert not session.scalars(select(Grant).where(Grant.source == "payment")).all()


def test_events_for_other_products_on_the_same_stripe_account_are_ignored(
    client: TestClient, stripe: FakeStripe
) -> None:
    ev = completed("cs_maiz_1", str(uuid.uuid4()), 5000)
    ev["data"]["object"]["metadata"] = {"order": "maiz"}
    assert send(client, ev).json() == {"received": "ignored"}
    other = {"id": "evt_z", "type": "customer.created", "data": {"object": {}}}
    assert send(client, other).json() == {"received": "ignored"}


def test_full_refund_takes_the_package_back_but_a_part_refund_does_not(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900, pi="pi_refund"))
    part = {"id": "evt_r1", "type": "charge.refunded", "data": {"object": {
        "payment_intent": "pi_refund", "amount": 9900, "amount_refunded": 2000}}}
    assert send(client, part).json() == {"received": "partial_refund"}
    assert client.get(f"/api/v1/students/{sid}/packages").json()["current"]
    full = {"id": "evt_r2", "type": "charge.refunded", "data": {"object": {
        "payment_intent": "pi_refund", "amount": 9900, "amount_refunded": 9900}}}
    assert send(client, full).json() == {"received": "refunded"}
    assert client.get(f"/api/v1/students/{sid}/packages").json()["current"] == []
    assert session.scalars(select(Order)).one().status == "refunded"


def test_expired_checkout_closes_the_order(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    ev = completed(cs, order_id, 9900)
    ev["type"] = "checkout.session.expired"
    assert send(client, ev).json() == {"received": "expired"}
    assert session.scalars(select(Order)).one().status == "expired"


# ------------------------------------------------------------------------------- codes
def test_part_price_code_is_applied_at_checkout_and_counted_only_when_paid(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="TEN-OFF", kind="percent", value=10, package_ids=["prep"],
              max_uses=3)
    client.post("/api/v1/auth/logout", headers=acsrf)
    sid, csrf, order_id, cs = make_order(client, mail, stripe, code="ten-off")
    assert stripe.created[0]["line_items"][0]["price_data"]["unit_amount"] == 8910
    assert session.scalars(select(Voucher).where(Voucher.code == "TEN-OFF")).one().uses == 0
    send(client, completed(cs, order_id, 8910))
    assert session.scalars(select(Voucher).where(Voucher.code == "TEN-OFF")).one().uses == 1
    r = buy(client, sid, csrf, "prep", "TEN-OFF")  # the same code for the same student again
    assert r.status_code == 409


def test_full_price_code_skips_stripe_and_grants_free(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="FREE-1", package_ids=["prep"])
    client.post("/api/v1/auth/logout", headers=acsrf)
    sid, csrf = consented_student(client, mail, "parent@example.com")
    # Nothing is paid, so the start-now tick is not needed.
    r = buy(client, sid, csrf, "prep", "FREE-1", start_now=False)
    assert r.status_code == 200 and r.json()["free"] is True and not stripe.created


def test_tax_and_local_currency_do_not_block_a_real_payment(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    """Managed Payments adds tax and may charge in the customer's currency; what we sold is the
    pre-tax amount in the original currency."""
    assert stripe.created == []
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    product = stripe.created[0]["line_items"][0]["price_data"]["product_data"]
    assert product["tax_code"] == "txcd_20060158"
    ev = completed(cs, order_id, 11880, currency="gbp")  # total with VAT, in pounds
    obj = ev["data"]["object"]
    obj["amount_subtotal"] = 7900
    obj["currency_conversion"] = {"amount_subtotal": 9900, "source_currency": "usd",
                                  "fx_rate": "0.8"}
    assert send(client, ev).json() == {"received": "paid"}
    assert session.scalars(select(Order)).one().status == "paid"


def test_a_paid_student_can_still_be_deleted_and_the_order_is_kept(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900))
    r = client.delete(f"/api/v1/students/{sid}", headers=csrf)
    assert r.status_code == 204, r.text
    order = session.scalars(select(Order)).one()
    assert order.status == "paid" and order.student_profile_id is None and order.grant_id is None
