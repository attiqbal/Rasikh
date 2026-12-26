"""B4 part 2: picture and QR sign-in for the youngest pupils, on a classroom device.

What these tests pin down: only a teacher of the class sets up a device or issues pictures; the
pictures work only on a device of that pupil's class; five wrong tries lock them until the
teacher reissues; older classes, an "off" school and QR cards (off by default) are refused; a
pupil who has left cannot sign in; staff viewing the cards is logged (B0 log_access)."""

from collections.abc import Iterator
from datetime import timedelta
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.testing import LoggedAccess, fake_access_log
from app.modules.identity.class_sign_in import DEVICE_COOKIE, PICTURES
from app.modules.identity.class_sign_in_models import PictureSecret
from app.modules.identity.models import AuthSession
from tests.test_b4_sso_mfa import (
    API,
    World,
    _set,
    build_world,
    plain_login,
)


@pytest.fixture
def world(client: TestClient, session: Session) -> World:
    return build_world(client, session)

S = f"{API}/schools"
_n = iter(range(10_000))


def idem(h: dict[str, str]) -> dict[str, str]:
    return {**h, "Idempotency-Key": f"class-sign-in-{next(_n):06d}"}


@pytest.fixture(autouse=True)
def seen() -> Iterator[list[LoggedAccess]]:
    """The B0 access log is bound by the privacy module; until then, the contract's fake."""
    with fake_access_log() as entries:
        yield entries


def _class(client: TestClient, h: dict[str, str], org: str, grade: int, n: int = 3
           ) -> tuple[str, list[dict[str, Any]]]:
    r = client.post(f"{S}/orgs/{org}/classes", headers=idem(h), json={
        "name": f"Grade {grade}", "grade": grade, "academic_year": "2026-2027"})
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    slips = client.post(f"{S}/classes/{cid}/generated-pupils", headers=idem(h),
                        json={"count": n}).json()["sign_ins"]
    return cid, slips


def wrong(pictures: list[int]) -> list[int]:
    return [(pictures[0] + 1) % len(PICTURES), *pictures[1:]]


def test_kg_class_signs_in_with_pictures_on_its_own_device(
        client: TestClient, world: World, session: Session, seen: list[LoggedAccess]) -> None:
    h = plain_login(client, "admin.a@a.example.com")
    kg, slips = _class(client, h, world.a, 0)
    other, _ = _class(client, h, world.a, 1, 1)

    r = client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h, json={})
    assert r.status_code == 200, r.text
    cards = {c["pupil_id"]: c for c in r.json()["cards"]}
    assert len(cards) == 3 and all(len(set(c["pictures"])) == 3 and c["qr"] is None
                                   for c in cards.values())
    assert [e.what for e in seen] == ["b4.picture_sign_in_cards"]
    row = session.scalar(select(PictureSecret))
    assert row is not None and "-" not in row.secret_hash[:3]  # a password hash, not the pictures
    # Second call: everyone already has pictures, nothing new is issued.
    assert client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h,
                       json={}).json()["cards"] == []

    # Without a set-up device there is nothing to try pictures against.
    client.cookies.clear()
    pupil = slips[0]["pupil_id"]
    assert client.get(f"{API}/auth/class-device").status_code == 404
    assert client.post(f"{API}/auth/class-device/pictures", json={
        "pupil_id": pupil, "pictures": cards[pupil]["pictures"]}).status_code == 404

    h = plain_login(client, "admin.a@a.example.com")
    r = client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h,
                    json={"label": "KG iPad 1"})
    assert r.status_code == 200, r.text
    assert client.cookies.get(DEVICE_COOKIE)
    view = client.get(f"{API}/auth/class-device").json()
    assert view["class_name"] == "Grade 0" and len(view["pupils"]) == 3
    assert set(view["pupils"][0]) == {"id", "name", "locked"}

    r = client.post(f"{API}/auth/class-device/pictures", json={
        "pupil_id": pupil, "pictures": cards[pupil]["pictures"]})
    assert r.status_code == 200, r.text
    me = client.get(f"{API}/me").json()
    assert me["role"] == "student"
    # The class shares this device and young pupils do not sign out: the session ends after one
    # school day, not after weeks (26 Dec 2026 audit), and so does its cookie.
    mine = session.scalars(select(AuthSession).where(
        AuthSession.user_id == UUID(r.json()["user"]["id"]))).all()
    assert len(mine) == 1
    assert mine[0].expires_at - mine[0].created_at <= timedelta(hours=10, minutes=1)
    cookie = next(c for c in r.headers.get_list("set-cookie") if c.startswith("examutor_session="))
    assert int(cookie.split("Max-Age=")[1].split(";")[0]) <= 10 * 3600

    # Pictures of a pupil from another class do not work on this device.
    h = plain_login(client, "admin.a@a.example.com")
    client.cookies.set(DEVICE_COOKIE, "")  # this browser is not the device any more
    other_cards = client.post(f"{S}/classes/{other}/picture-sign-in/cards", headers=h,
                              json={}).json()["cards"]
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    assert client.post(f"{API}/auth/class-device/pictures", json={
        "pupil_id": other_cards[0]["pupil_id"],
        "pictures": other_cards[0]["pictures"]}).status_code == 401


def test_five_wrong_tries_lock_until_the_teacher_reissues(client: TestClient,
                                                          world: World) -> None:
    h = plain_login(client, "admin.a@a.example.com")
    kg, slips = _class(client, h, world.a, 0, 1)
    card = client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h,
                       json={}).json()["cards"][0]
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    body = {"pupil_id": card["pupil_id"], "pictures": wrong(card["pictures"])}
    codes = [client.post(f"{API}/auth/class-device/pictures", json=body).status_code
             for _ in range(5)]
    assert codes == [401, 401, 401, 401, 423]
    assert client.post(f"{API}/auth/class-device/pictures", json={
        "pupil_id": card["pupil_id"], "pictures": card["pictures"]}).status_code == 423
    assert client.get(f"{API}/auth/class-device").json()["pupils"][0]["locked"] is True

    h = plain_login(client, "admin.a@a.example.com")
    overview = client.get(f"{S}/classes/{kg}/picture-sign-in").json()
    assert overview["pupils"][0]["locked"] is True and len(overview["devices"]) == 1
    new = client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h,
                      json={"pupil_ids": [card["pupil_id"]]}).json()["cards"][0]
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    assert client.post(f"{API}/auth/class-device/pictures", json={
        "pupil_id": card["pupil_id"], "pictures": new["pictures"]}).status_code == 200


def test_older_classes_other_schools_and_off_schools_are_refused(client: TestClient,
                                                                 world: World) -> None:
    h = plain_login(client, "admin.a@a.example.com")
    g3, _ = _class(client, h, world.a, 3, 1)
    kg, _ = _class(client, h, world.a, 0, 1)
    assert client.post(f"{S}/classes/{g3}/picture-sign-in/cards", headers=h,
                       json={}).status_code == 422
    assert client.post(f"{S}/classes/{g3}/picture-sign-in/device", headers=h,
                       json={}).status_code == 422
    # Another school's admin cannot see or touch this class (invariant 7).
    hb = plain_login(client, "admin.b@b.example.com")
    assert client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=hb,
                       json={}).status_code == 404
    assert client.get(f"{S}/classes/{kg}/picture-sign-in").status_code == 404
    # A teacher of the school who does not teach this class cannot either.
    ht = plain_login(client, "t1@a.example.com")
    assert client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=ht,
                       json={}).status_code == 404

    h = plain_login(client, "admin.a@a.example.com")
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    assert client.get(f"{API}/auth/class-device").status_code == 200
    _set(client, h, "school", world.a, "identity.young_pupil_sign_in", "off")
    assert client.get(f"{API}/auth/class-device").status_code == 404  # stops at once


def test_qr_cards_only_when_the_school_allows_them(client: TestClient, world: World) -> None:
    h = plain_login(client, "admin.a@a.example.com")
    kg, slips = _class(client, h, world.a, 0, 1)
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    assert client.post(f"{API}/auth/class-device/qr",
                       json={"card": "x" * 30}).status_code == 401
    _set(client, h, "school", world.a, "identity.young_pupil_sign_in", "pictures_and_qr")
    card = client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h,
                       json={}).json()["cards"][0]
    assert card["qr"]
    assert client.get(f"{API}/auth/class-device").json()["qr"] is True
    assert client.post(f"{API}/auth/class-device/qr",
                       json={"card": card["qr"]}).status_code == 200
    # A reissued card replaces the old one; a pupil who left cannot sign in at all.
    h = plain_login(client, "admin.a@a.example.com")
    new = client.post(f"{S}/classes/{kg}/picture-sign-in/cards", headers=h,
                      json={"pupil_ids": [card["pupil_id"]]}).json()["cards"][0]
    client.post(f"{S}/classes/{kg}/picture-sign-in/device", headers=h, json={})
    assert client.post(f"{API}/auth/class-device/qr",
                       json={"card": card["qr"]}).status_code == 401
    assert client.post(f"{S}/pupils/{card['pupil_id']}/leave", headers=idem(h)).status_code \
        in (200, 204)
    assert client.post(f"{API}/auth/class-device/qr",
                       json={"card": new["qr"]}).status_code == 401
