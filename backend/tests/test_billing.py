"""Packages, voucher codes and Admin: the server decides prices, discounts and access
(invariant 1), on server time (5), once per code per student (6), for owned students only (7)."""

import uuid
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core import entitlements
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.admin_audit.models import AuditEvent
from app.modules.identity.models import User
from tests.test_accounts import sign_in, signup
from tests.test_practice import consented_student

ADMIN = "owner@example.com"


@pytest.fixture
def plans_off() -> Iterator[None]:
    s = Settings(serve_unreviewed_items=True, study_plan_access="off", ai_tutor_access="off")
    app.dependency_overrides[get_settings] = lambda: s
    yield
    app.dependency_overrides.pop(get_settings, None)


def admin_csrf(client: TestClient, mail: FakeEmailSender, session: Session) -> dict[str, str]:
    signup(client, mail, ADMIN)
    session.execute(update(User).where(User.email == ADMIN).values(role="admin"))
    return sign_in(client, ADMIN)


def make_code(client: TestClient, csrf: dict[str, str], **body: Any) -> dict[str, Any]:
    r = client.post("/api/v1/admin/vouchers", json={"kind": "percent", "value": 100, **body},
                    headers=csrf)
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def test_packages_are_public_and_match_the_approved_prices(client: TestClient) -> None:
    r = client.get("/api/v1/packages")
    assert r.status_code == 200
    prices = {p["id"]: p["price_cents"] for p in r.json()["packages"]}
    assert prices["sprint"] == 3900 and prices["prep"] == 9900 and prices["mastery"] == 15900
    assert prices["ai_month"] == 900
    assert "mock_pack" not in prices  # switched off packages are not shown
    assert not any("founding" in p["name"].lower() for p in r.json()["packages"])


def test_admin_pages_are_for_admins_only(client: TestClient, mail: FakeEmailSender) -> None:
    _, csrf = consented_student(client, mail)
    for path in ("overview", "packages", "vouchers", "students", "codes-used"):
        assert client.get(f"/api/v1/admin/{path}").status_code == 403
    r = client.post("/api/v1/admin/vouchers", json={"kind": "percent", "value": 100},
                    headers=csrf)
    assert r.status_code == 403


@pytest.mark.usefixtures("plans_off")
def test_free_code_unlocks_the_plan_once_and_is_audited(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    code = make_code(client, acsrf, code="scholar-1", package_ids=["prep"], max_uses=5)
    assert code["code"] == "SCHOLAR-1" and code["status"] == "live"
    sid, csrf = consented_student(client, mail, "parent@example.com")
    r = client.post(f"/api/v1/students/{sid}/study-plan", json={"plan_id": "prep"},
                    headers=csrf)
    assert r.status_code == 402

    body = {"code": " scholar-1 ", "package_id": "prep"}
    first = client.post(f"/api/v1/students/{sid}/redeem", json=body, headers=csrf)
    assert first.status_code == 201, first.text
    again = client.post(f"/api/v1/students/{sid}/redeem", json=body, headers=csrf)
    assert again.status_code == 200 and again.json()["id"] == first.json()["id"]
    mine = client.get(f"/api/v1/students/{sid}/packages").json()
    assert [g["package_id"] for g in mine["current"]] == ["prep"]
    assert mine["features"] == ["study_plan:prep"]
    # Prep lasts 120 days from the server's clock.
    ends = date.fromisoformat(mine["current"][0]["ends_at"][:10])
    assert ends - date.fromisoformat(mine["current"][0]["starts_at"][:10]) == timedelta(days=120)

    r = client.post(f"/api/v1/students/{sid}/study-plan", json={"plan_id": "prep"},
                    headers=csrf)
    assert r.status_code in (200, 201), r.text
    # Only Prep: the code gives nothing else.
    r = client.post(f"/api/v1/students/{sid}/study-plan", json={"plan_id": "mastery"},
                    headers=csrf)
    assert r.status_code != 201
    sign_in(client, ADMIN)
    assert client.get("/api/v1/admin/vouchers").json()["vouchers"][0]["uses"] == 1
    used = client.get("/api/v1/admin/codes-used").json()["codes_used"]
    assert [(u["code"], u["package_id"], u["discount_cents"]) for u in used] == [
        ("SCHOLAR-1", "prep", 9900)]
    actions = set(session.scalars(select(AuditEvent.action)))
    assert {"billing.voucher_created", "billing.voucher_redeemed"} <= actions


def test_codes_follow_their_dates_limits_and_packages(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    make_code(client, acsrf, code="LATER", starts_on=tomorrow)
    make_code(client, acsrf, code="SPRINTONLY", package_ids=["sprint"])
    make_code(client, acsrf, code="ONCE", max_uses=1)
    make_code(client, acsrf, code="HALF", kind="percent", value=50)
    make_code(client, acsrf, code="TENOFF", kind="amount", value=1000)
    off = make_code(client, acsrf, code="OFFNOW")
    client.put(f"/api/v1/admin/vouchers/{off['id']}",
               json={"kind": "percent", "value": 100, "active": False}, headers=acsrf)

    sid, csrf = consented_student(client, mail, "p1@example.com")

    def redeem(code: str, pkg: str = "prep", s: str = sid,
               h: dict[str, str] = csrf) -> Any:
        return client.post(f"/api/v1/students/{s}/redeem", json={"code": code, "package_id": pkg},
                           headers=h)

    assert "starts on" in redeem("LATER").json()["detail"]
    assert "works on Sprint" in redeem("SPRINTONLY").json()["detail"]
    assert "switched off" in redeem("OFFNOW").json()["detail"]
    assert "know that code" in redeem("NOPE").json()["detail"]
    # Part-price codes are checked, and wait for checkout.
    check = client.post("/api/v1/packages/check-code", json={"code": "half", "package_id": "prep"},
                        headers=csrf).json()
    assert check["discount_cents"] == 4950 and check["to_pay_cents"] == 4950
    assert "Payments open at launch" in redeem("HALF").json()["detail"]
    assert client.post("/api/v1/packages/check-code",
                       json={"code": "TENOFF", "package_id": "sprint"},
                       headers=csrf).json()["to_pay_cents"] == 2900
    assert redeem("ONCE").status_code == 201
    sid2, csrf2 = consented_student(client, mail, "p2@example.com")
    assert "used as many times" in redeem("ONCE", s=sid2, h=csrf2).json()["detail"]


def test_a_code_cannot_be_used_for_someone_elses_student(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    make_code(client, acsrf, code="FREEPLAN")
    other_sid, _ = consented_student(client, mail, "other@example.com")
    _, csrf = consented_student(client, mail, "me@example.com")
    r = client.post(f"/api/v1/students/{other_sid}/redeem",
                    json={"code": "FREEPLAN", "package_id": "prep"}, headers=csrf)
    assert r.status_code == 404
    assert client.get(f"/api/v1/students/{other_sid}/packages").status_code == 404


def test_used_codes_keep_their_discount_and_are_not_deleted(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    v = make_code(client, acsrf, code="KEEP")
    unused = make_code(client, acsrf, code="GONE")
    sid, csrf = consented_student(client, mail, "p@example.com")
    client.post(f"/api/v1/students/{sid}/redeem", json={"code": "KEEP", "package_id": "sprint"},
                headers=csrf)
    sign_in(client, ADMIN)
    acsrf = sign_in(client, ADMIN)
    r = client.put(f"/api/v1/admin/vouchers/{v['id']}", json={"kind": "percent", "value": 50},
                   headers=acsrf)
    assert r.status_code == 409 and "Duplicate it" in r.json()["detail"]
    r = client.put(f"/api/v1/admin/vouchers/{v['id']}",
                   json={"kind": "percent", "value": 100, "active": False, "note": "done"},
                   headers=acsrf)
    assert r.json()["status"] == "off"
    assert client.delete(f"/api/v1/admin/vouchers/{v['id']}", headers=acsrf).status_code == 409
    assert client.delete(f"/api/v1/admin/vouchers/{unused['id']}",
                         headers=acsrf).status_code == 204
    assert client.delete(f"/api/v1/admin/vouchers/{unused['id']}",
                         headers=acsrf).status_code == 204
    dup = client.post("/api/v1/admin/vouchers", json={"code": "keep", "kind": "percent",
                                                      "value": 10}, headers=acsrf)
    assert dup.status_code == 409


def test_admin_edits_packages_without_changing_what_students_have(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    acsrf = admin_csrf(client, mail, session)
    sid, _ = consented_student(client, mail, "fam@example.com")
    acsrf = sign_in(client, ADMIN)
    give = client.post(f"/api/v1/admin/students/{sid}/packages", json={"package_id": "ai_month"},
                       headers={**acsrf, "Idempotency-Key": "give-ai-1"})
    assert give.status_code == 201
    again = client.post(f"/api/v1/admin/students/{sid}/packages",
                        json={"package_id": "ai_month"},
                        headers={**acsrf, "Idempotency-Key": "give-ai-1"})
    assert again.json()["id"] == give.json()["id"]
    assert entitlements.has_ai_tutor(Settings(ai_tutor_access="off"),
                                     uuid.UUID(sid), session)

    pkgs = client.get("/api/v1/admin/packages").json()
    assert "ai_tutor" in pkgs["features"]
    rows = pkgs["packages"]
    for p in rows:
        if p["id"] == "ai_month":
            p["price_cents"], p["access_days"], p["features"] = 1100, 60, ["ai_tutor"]
    rows.append({"id": "summer", "kind": "plan", "name": "Summer", "price_cents": 4900,
                 "access_days": 60, "features": ["study_plan:sprint"], "sort": 5})
    r = client.put("/api/v1/admin/packages", json={"packages": rows}, headers=acsrf)
    assert r.status_code == 200, r.text
    assert client.put("/api/v1/admin/packages", json={"packages": rows},
                      headers=acsrf).json() == r.json()  # saving twice changes nothing
    public = {p["id"]: p for p in client.get("/api/v1/packages").json()["packages"]}
    assert public["ai_month"]["price_cents"] == 1100 and "summer" in public
    # The grant kept its own end date (30 days), not the new 60.
    accounts = client.get("/api/v1/admin/students", params={"q": "fam@"}).json()["accounts"]
    g = accounts[0]["students"][0]["packages"][0]
    assert (date.fromisoformat(g["ends_at"][:10])
            - date.fromisoformat(g["starts_at"][:10])) == timedelta(days=30)
    bad = [*rows, {"id": "x1", "kind": "addon", "name": "X", "price_cents": 1,
                   "features": ["everything"]}]
    assert client.put("/api/v1/admin/packages", json={"packages": bad},
                      headers=acsrf).status_code == 409
    assert client.delete(f"/api/v1/admin/grants/{g['id']}", headers=acsrf).status_code == 204
    assert not entitlements.has_ai_tutor(Settings(ai_tutor_access="off"),
                                         uuid.UUID(sid), session)
    ov = client.get("/api/v1/admin/overview").json()
    assert ov["payments"] == "off" and ov["revenue_cents"] == 0 and ov["students"] >= 1
