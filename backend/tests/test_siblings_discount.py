"""The siblings discount: the server decides it at checkout (invariant 1), the rule version is
stored on the order (invariant 3), it never stacks with a code, only an admin can change the
percent, and saving the same percent twice changes nothing (invariant 6)."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.admin_audit.models import AuditEvent
from app.modules.billing import siblings
from app.modules.billing.models import Order, Voucher
from tests.test_accounts import link_token, sign_in
from tests.test_billing import ADMIN, admin_csrf, make_code
from tests.test_payments import FakeStripe, buy, completed, send, stripe
from tests.test_practice import consented_student

__all__ = ["stripe"]  # the fixture


def add_child(client: TestClient, mail: FakeEmailSender, csrf: dict[str, str],
              nickname: str) -> str:
    r = client.post("/api/v1/students", json={"nickname": nickname, "age_band": "13-15"},
                    headers={"Idempotency-Key": f"student-{nickname}", **csrf})
    assert r.status_code == 201, r.text
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    return r.json()["id"]  # type: ignore[no-any-return]


def pay(client: TestClient, stripe: FakeStripe, sid: str, csrf: dict[str, str],
        package: str = "prep", code: str = "") -> dict[str, Any]:
    r = buy(client, sid, csrf, package, code)
    assert r.status_code == 200, r.text
    body = r.json()
    cs = f"cs_test_{len(stripe.created)}"
    assert send(client, completed(cs, body["order_id"], body["amount_cents"],
                                  pi=f"pi_{cs}")).json() == {"received": "paid"}
    return body  # type: ignore[no-any-return]


def unit_amount(stripe: FakeStripe) -> int:
    return stripe.created[-1]["line_items"][0]["price_data"]["unit_amount"]  # type: ignore[no-any-return]


def test_the_second_student_pays_less_and_the_first_never_does(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    first, csrf = consented_student(client, mail, "parent@example.com")
    second = add_child(client, mail, csrf, "Noor")
    offer = client.get(f"/api/v1/students/{second}/packages").json()["siblings_discount"]
    assert offer == {"percent": 30, "applies": False, "rule": "siblings-discount-v2",
                     "prices": {}}  # nobody in the family has paid yet

    paid = pay(client, stripe, first, csrf, "prep")
    assert paid["amount_cents"] == 9900 and paid["discount_kind"] is None

    offer = client.get(f"/api/v1/students/{second}/packages").json()["siblings_discount"]
    assert offer["applies"] is True
    assert offer["prices"]["prep"] == {"discount_cents": 2970, "to_pay_cents": 6930}
    assert offer["prices"]["ai_month"] == {"discount_cents": 270, "to_pay_cents": 630}
    assert client.get(f"/api/v1/students/{first}/packages").json()[
        "siblings_discount"]["applies"] is False

    body = pay(client, stripe, second, csrf, "mastery")
    assert unit_amount(stripe) == 15900 - 4770 == body["amount_cents"]
    order = session.scalars(select(Order).where(Order.id == body["order_id"])).one()
    assert (order.discount_kind, order.discount_rule, order.discount_cents, order.voucher_id) == (
        "siblings", "siblings-discount-v2", 4770, None)

    # The first student's later purchases stay at the list price, whoever else has paid.
    again = buy(client, first, csrf, "ai_month").json()
    assert again["amount_cents"] == 900 and again["discount_kind"] is None
    # A third student gets it too.
    third = add_child(client, mail, csrf, "Ali")
    assert buy(client, third, csrf, "sprint").json()["amount_cents"] == 3900 - 1170


def test_another_family_and_a_refunded_first_order_do_not_count(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    first, csrf = consented_student(client, mail, "parent@example.com")
    second = add_child(client, mail, csrf, "Noor")
    pay(client, stripe, first, csrf, "prep")
    client.post("/api/v1/auth/logout", headers=csrf)

    other, ocsrf = consented_student(client, mail, "other@example.com")
    assert buy(client, other, ocsrf, "prep").json()["amount_cents"] == 9900
    # Someone else's student is not found, so its prices and discounts cannot be read or used.
    assert client.get(f"/api/v1/students/{second}/packages").status_code == 404
    assert buy(client, second, ocsrf, "prep").status_code == 404
    client.post("/api/v1/auth/logout", headers=ocsrf)

    csrf = sign_in(client, "parent@example.com")
    assert buy(client, second, csrf, "prep").json()["amount_cents"] == 6930
    refund = {"id": "evt_refund", "type": "charge.refunded",
              "data": {"object": {"payment_intent": "pi_cs_test_1", "amount": 9900,
                                  "amount_refunded": 9900}}}
    assert send(client, refund).json() == {"received": "refunded"}
    assert buy(client, second, csrf, "prep").json()["amount_cents"] == 9900


def test_a_code_and_the_siblings_discount_never_stack_the_bigger_one_applies(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="TEN-OFF", kind="percent", value=10)
    make_code(client, acsrf, code="HALF", kind="percent", value=50)
    client.post("/api/v1/auth/logout", headers=acsrf)
    first, csrf = consented_student(client, mail, "parent@example.com")
    second = add_child(client, mail, csrf, "Noor")
    pay(client, stripe, first, csrf, "prep")

    small = pay(client, stripe, second, csrf, "prep", "TEN-OFF")  # 30% beats the 10% code
    assert (small["amount_cents"], small["discount_kind"]) == (6930, "siblings")
    assert session.scalars(select(Voucher).where(Voucher.code == "TEN-OFF")).one().uses == 0

    big = pay(client, stripe, second, csrf, "ai_prep", "HALF")  # the 50% code beats 30%
    assert (big["amount_cents"], big["discount_kind"]) == (1450, "voucher")
    assert session.scalars(select(Voucher).where(Voucher.code == "HALF")).one().uses == 1
    order = session.scalars(select(Order).where(Order.id == big["order_id"])).one()
    assert order.discount_rule is None and order.voucher_id is not None


def test_only_plans_and_the_ai_tutor_take_the_discount() -> None:
    from app.modules.billing.models import Package
    plan = Package(id="p", kind="plan", price_cents=9900, features=["study_plan:prep"],
                   active=True)
    ai = Package(id="a", kind="addon", price_cents=901, features=["ai_tutor"], active=True)
    calc = Package(id="c", kind="addon", price_cents=500, features=["graphing_calculator"],
                   active=True)
    assert siblings.discount_cents(plan, 30) == 2970
    assert siblings.discount_cents(ai, 30) == 271  # rounded up, like a percent code
    assert siblings.discount_cents(calc, 30) == 0
    assert siblings.discount_cents(plan, 0) == 0


def test_the_owner_sets_the_percent_in_admin_and_zero_switches_it_off(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    first, csrf = consented_student(client, mail, "parent@example.com")
    second = add_child(client, mail, csrf, "Noor")
    pay(client, stripe, first, csrf, "prep")
    # A parent cannot read or change the setting.
    assert client.get("/api/v1/admin/siblings-discount").status_code == 403
    assert client.put("/api/v1/admin/siblings-discount", json={"percent": 90},
                      headers=csrf).status_code == 403
    client.post("/api/v1/auth/logout", headers=csrf)

    acsrf = admin_csrf(client, mail, session)
    assert client.get("/api/v1/admin/siblings-discount").json() == {
        "percent": 30, "rule": "siblings-discount-v2", "max_percent": 90}
    assert client.put("/api/v1/admin/siblings-discount", json={"percent": 91},
                      headers=acsrf).status_code == 422
    for _ in range(2):  # saving twice is one change
        r = client.put("/api/v1/admin/siblings-discount", json={"percent": 20}, headers=acsrf)
        assert r.status_code == 200 and r.json()["percent"] == 20
    assert session.scalar(select(func.count()).select_from(AuditEvent).where(
        AuditEvent.action == "billing.siblings_discount_set")) == 1
    assert client.get("/api/v1/packages").json()["siblings_discount_percent"] == 20
    client.post("/api/v1/auth/logout", headers=acsrf)

    csrf = sign_in(client, "parent@example.com")
    assert buy(client, second, csrf, "prep").json()["amount_cents"] == 7920
    client.post("/api/v1/auth/logout", headers=csrf)
    acsrf = sign_in(client, ADMIN)
    client.put("/api/v1/admin/siblings-discount", json={"percent": 0}, headers=acsrf)
    client.post("/api/v1/auth/logout", headers=acsrf)
    csrf = sign_in(client, "parent@example.com")
    assert buy(client, second, csrf, "prep").json()["amount_cents"] == 9900
    assert client.get(f"/api/v1/students/{second}/packages").json()[
        "siblings_discount"]["applies"] is False
