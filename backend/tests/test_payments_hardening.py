"""Payment edge cases from the 2026-12-03 audit (S5-02, 04, 05, 06, 11, 14, 15, 16, 17, 34)."""

import uuid
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.billing import housekeeping, usage
from app.modules.billing import service as bs
from app.modules.billing.models import Grant, Order, StripeEvent, Voucher
from app.modules.identity.models import User
from tests.test_billing import ADMIN, admin_csrf, make_code
from tests.test_payments import FakeStripe, buy, completed, make_order, send, stripe  # noqa: F401
from tests.test_practice import consented_student


def subjects(mail: FakeEmailSender) -> list[str]:
    return [m.subject for m in mail.sent]


# ----------------------------------------------------------------------------- S5-02
def test_a_second_click_returns_the_same_order_and_stripe_page(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf = consented_student(client, mail, "parent@example.com")
    first = buy(client, sid, csrf).json()
    second = buy(client, sid, csrf).json()
    assert first["order_id"] == second["order_id"] and first["url"] == second["url"]
    assert len(stripe.created) == 1 and len(session.scalars(select(Order)).all()) == 1


def test_two_payments_for_one_package_do_not_give_two_grants(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900, pi="pi_a"))
    # A second order for the same package (made after the reuse window) that is also paid.
    session.execute(update(Order).values(created_at=bs.now() - timedelta(hours=1)))
    buy(client, sid, csrf)
    second = session.scalars(select(Order).where(Order.status == "pending")).one()
    assert send(client, completed(second.stripe_session_id or "", str(second.id), 9900,
                                  pi="pi_b")).json() == {"received": "duplicate"}
    session.refresh(second)
    assert second.status == "paid_unfulfilled" and "Refund" in (second.note or "")
    assert len(session.scalars(select(Grant).where(Grant.source == "payment")).all()) == 1


def test_buying_a_package_again_extends_it_instead_of_overlapping(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900, pi="pi_a"))
    first = session.scalars(select(Grant)).one()
    session.execute(update(Order).values(created_at=bs.now() - timedelta(hours=1),
                                         paid_at=bs.now() - timedelta(hours=1)))
    buy(client, sid, csrf)
    o2 = session.scalars(select(Order).where(Order.status == "pending")).one()
    send(client, completed(o2.stripe_session_id or "", str(o2.id), 9900, pi="pi_b"))
    grants = session.scalars(select(Grant).order_by(Grant.starts_at)).all()
    assert len(grants) == 2 and grants[1].starts_at == first.ends_at


# ----------------------------------------------------------------------------- S5-04
def test_a_payment_for_a_deleted_student_is_kept_for_the_owner_and_emailed(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    session.execute(update(Order).values(student_profile_id=None))
    session.add(User(email="owner@example.com", role="admin", status="active"))
    session.flush()
    assert send(client, completed(cs, order_id, 9900)).json() == {"received": "no_student"}
    o = session.scalars(select(Order)).one()
    assert o.status == "paid_unfulfilled" and "deleted" in (o.note or "")
    assert any("needs your attention" in s for s in subjects(mail))
    assert not session.scalars(select(Grant).where(Grant.source == "payment")).all()


def test_the_owner_can_fix_a_paid_order_and_refund_it(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 100, pi="pi_x"))  # wrong amount
    client.post("/api/v1/auth/logout", headers=csrf)
    acsrf = admin_csrf(client, mail, session)
    rows = client.get("/api/v1/admin/orders?status=paid_unfulfilled").json()["orders"]
    assert len(rows) == 1 and rows[0]["can_fulfil"] and rows[0]["can_refund"]
    assert client.post(f"/api/v1/admin/orders/{order_id}/fulfil", headers=acsrf).status_code == 200
    assert client.post(f"/api/v1/admin/orders/{order_id}/fulfil", headers=acsrf).json()[
        "status"] == "paid"  # again: nothing more happens
    assert len(session.scalars(select(Grant).where(Grant.source == "payment")).all()) == 1
    key = {**acsrf, "Idempotency-Key": "refund-key-1"}
    assert client.post(f"/api/v1/admin/orders/{order_id}/refund", headers=key).json() == {
        "status": "refunded"}
    assert client.post(f"/api/v1/admin/orders/{order_id}/refund", headers=key).json() == {
        "status": "refunded"}
    assert stripe.refunds == ["pi_x"]
    assert session.scalars(select(Order)).one().status == "refunded"
    assert not [g for g in session.scalars(select(Grant)) if g.revoked_at is None]
    assert any("refund" in s.lower() for s in subjects(mail))


def test_orders_and_refunds_are_for_the_owner_only(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    assert client.get("/api/v1/admin/orders").status_code == 403
    r = client.post(f"/api/v1/admin/orders/{order_id}/refund",
                    headers={**csrf, "Idempotency-Key": "refund-key-2"})
    assert r.status_code == 403
    assert stripe.refunds == []


# ----------------------------------------------------------------------------- S5-05/06
def test_admin_overview_shows_real_revenue_and_a_receipt_is_emailed(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900))
    assert any("receipt" in s.lower() for s in subjects(mail))
    client.post("/api/v1/auth/logout", headers=csrf)
    admin_csrf(client, mail, session)
    ov = client.get("/api/v1/admin/overview").json()
    assert ov["revenue_cents"] == 9900 and ov["paid"] == 1


# ----------------------------------------------------------------------------- S5-11
def test_code_guessing_is_shut_off(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, "parent@example.com")
    codes = [client.post("/api/v1/packages/check-code",
                         json={"code": f"NOPE{i}X", "package_id": "prep"}, headers=csrf)
             for i in range(8)]
    assert [r.status_code for r in codes[:5]] == [409] * 5 and codes[5].status_code == 429


def test_a_one_use_code_cannot_be_taken_by_two_buyers_at_once(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="ONE-USE", kind="percent", value=10, package_ids=["prep"],
              max_uses=1)
    client.post("/api/v1/auth/logout", headers=acsrf)
    sid, csrf = consented_student(client, mail, "a@example.com")
    assert buy(client, sid, csrf, "prep", "ONE-USE").status_code == 200
    client.post("/api/v1/auth/logout", headers=csrf)
    sid2, csrf2 = consented_student(client, mail, "b@example.com")
    r = buy(client, sid2, csrf2, "prep", "ONE-USE")
    assert r.status_code == 409 and "as many times" in r.json()["detail"]


def test_a_paid_code_over_its_limit_still_gives_the_package_without_going_past_the_limit(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="ONE-MORE", kind="percent", value=10, package_ids=["prep"],
              max_uses=1)
    client.post("/api/v1/auth/logout", headers=acsrf)
    sid, csrf, order_id, cs = make_order(client, mail, stripe, code="ONE-MORE")
    session.execute(update(Voucher).where(Voucher.code == "ONE-MORE").values(uses=1))
    send(client, completed(cs, order_id, 8910))
    assert session.scalars(select(Voucher).where(Voucher.code == "ONE-MORE")).one().uses == 1
    assert session.scalars(select(Order)).one().status == "paid"


# ----------------------------------------------------------------------------- S5-14/15/16
def test_nightly_job_closes_old_orders_and_reminds_before_a_pass_ends(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    session.execute(update(Order).values(created_at=bs.now() - timedelta(hours=60)))
    session.add(StripeEvent(id="evt_old", type="x"))
    session.flush()
    session.execute(update(StripeEvent).values(received_at=bs.now() - timedelta(days=90)))
    from app.config import Settings
    out = housekeeping.run(session, mail, Settings(), bs.now())
    assert out["orders_expired"] == 1 and out["bookkeeping_deleted"]["stripe_events"] == 1
    send(client, completed(cs, order_id, 9900))  # a late payment is still honoured
    assert session.scalars(select(Order)).one().status == "paid"
    grant = session.scalars(select(Grant)).one()
    grant.ends_at = bs.now() + timedelta(days=6, hours=12)
    session.flush()
    before = len(mail.sent)
    assert housekeeping.run(session, mail, Settings(), bs.now())["ending_reminders_sent"] == 1
    assert len(mail.sent) == before + 1


def test_a_won_dispute_gives_the_package_back_and_a_part_refund_is_noted(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900, pi="pi_d"))
    part = {"id": "evt_p", "type": "charge.refunded", "data": {"object": {
        "payment_intent": "pi_d", "amount": 9900, "amount_refunded": 1000}}}
    send(client, part)
    o = session.scalars(select(Order)).one()
    assert o.refunded_cents == 1000 and "Part refund" in (o.note or "")
    disp = {"id": "evt_d1", "type": "charge.dispute.created",
            "data": {"object": {"payment_intent": "pi_d"}}}
    send(client, disp)
    assert client.get(f"/api/v1/students/{sid}/packages").json()["current"] == []
    won = {"id": "evt_d2", "type": "charge.dispute.closed",
           "data": {"object": {"payment_intent": "pi_d", "status": "won"}}}
    assert send(client, won).json() == {"received": "dispute_won"}
    assert client.get(f"/api/v1/students/{sid}/packages").json()["current"]


def test_usage_follows_the_refund_rule(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe)
    send(client, completed(cs, order_id, 9900))
    g = session.scalars(select(Grant)).one()
    day = (g.ends_at - g.starts_at) / 10
    assert usage.usage(session, g, g.starts_at + day)["refundable"] is True  # 10% used
    assert usage.usage(session, g, g.starts_at + 3 * day) == {
        "percent": 30, "basis": "time", "refundable": False, "rule": usage.RULE}


# ----------------------------------------------------------------------------- S5-17/29/34
def test_ai_month_for_one_student_no_longer_unlocks_the_siblings_discount(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session  # noqa: F811
) -> None:
    sid, csrf, order_id, cs = make_order(client, mail, stripe, package="ai_month")
    send(client, completed(cs, order_id, 900))
    from app.modules.billing import siblings
    family = [uuid.UUID(sid)]
    assert siblings.first_student(session, family) is None


def test_admin_search_treats_percent_as_a_plain_character(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    admin_csrf(client, mail, session)
    assert client.get("/api/v1/admin/students?q=%25").json()["accounts"] == []
    assert any(a["email"] == ADMIN for a in client.get(
        "/api/v1/admin/students?q=owner").json()["accounts"])


def test_the_same_code_for_another_package_says_so_plainly(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="FREE-ANY")
    client.post("/api/v1/auth/logout", headers=acsrf)
    sid, csrf = consented_student(client, mail, "p@example.com")
    ok = client.post(f"/api/v1/students/{sid}/redeem",
                     json={"code": "FREE-ANY", "package_id": "sprint"}, headers=csrf)
    assert ok.status_code == 201
    other = client.post(f"/api/v1/students/{sid}/redeem",
                        json={"code": "FREE-ANY", "package_id": "prep"}, headers=csrf)
    assert other.status_code == 409 and "already been used" in other.json()["detail"]
