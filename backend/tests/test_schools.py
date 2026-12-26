"""Rasikh WS3: schools, classes, pupils, memberships, policy setting storage and calendars.

The point of most of these tests is invariant 7: school A can never read or change school B, a
teacher sees only their classes, a pupil only their own work, an authority only aggregates."""

import json
import re
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.modules.admin_audit.models import AuditEvent
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.schools import retention
from app.modules.schools import service as schools_service
from app.modules.schools.models import Pupil, PupilConsent, SettingAudit

API = "/api/v1/schools"
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password


def _user(session: Session, email: str, role: str = "guardian") -> User:
    u = User(email=email, password_hash=security.hash_password(PASSWORD), role=role,
             account_type="parent", status="active", email_verified_at=schools_service._now())
    session.add(u)
    session.flush()
    return u


def login(client: TestClient, email: str) -> dict[str, str]:
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def pupil_login(client: TestClient, username: str, secret: str) -> dict[str, str]:
    client.cookies.clear()
    r = client.post(f"{API}/pupil-sign-in", json={"username": username, "secret": secret})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def idem(h: dict[str, str]) -> dict[str, str]:
    return {**h, "Idempotency-Key": uuid.uuid4().hex}


@dataclass
class World:
    nation: str
    region: str
    other_region: str
    a: str  # school A (in region)
    b: str  # school B (in other region)
    class_a1: str
    class_a2: str
    class_b1: str
    pupils_a1: list[dict[str, Any]]
    pupils_b1: list[dict[str, Any]]


@pytest.fixture
def world(client: TestClient, session: Session) -> World:
    people = [("staff@rasikh.example.com", "admin"), ("admin.a@a.example.com", "guardian"),
              ("admin.b@b.example.com", "guardian"), ("teacher1@a.example.com", "guardian"),
              ("teacher2@a.example.com", "guardian"), ("leader@a.example.com", "guardian"),
              ("ministry@gov.example.com", "guardian"), ("region@gov.example.com", "guardian"),
              ("parent@a.example.com", "guardian")]
    for email, role in people:
        _user(session, email, role)
    h = login(client, "staff@rasikh.example.com")
    nation = client.post(f"{API}/admin/authorities", headers=idem(h), json={
        "level": "nation", "kind": "nation", "name": "Qatar", "name_ar": "قطر"}).json()["id"]
    region, other = (client.post(f"{API}/admin/authorities", headers=idem(h), json={
        "level": "region", "kind": "region", "name": n, "parent_id": nation}).json()["id"]
        for n in ("Doha", "Al Rayyan"))
    a = client.post(f"{API}/admin/organisations", headers=idem(h), json={
        "name": "School A", "nation_id": nation, "region_id": region,
        "curriculum_type": "british", "voucher": True,
        "controller_name": "School A LLC"}).json()["id"]
    b = client.post(f"{API}/admin/organisations", headers=idem(h), json={
        "name": "School B", "nation_id": nation, "region_id": other,
        "curriculum_type": "national", "controller_name": "School B LLC"}).json()["id"]
    assert client.put(f"{API}/orgs/{a}/staff", headers=h, json={
        "email": "admin.a@a.example.com", "role": "school_admin"}).status_code == 200
    assert client.put(f"{API}/orgs/{b}/staff", headers=h, json={
        "email": "admin.b@b.example.com", "role": "school_admin"}).status_code == 200
    client.put(f"{API}/admin/authorities/{nation}/admins", headers=h,
               json={"email": "ministry@gov.example.com"})
    client.put(f"{API}/admin/authorities/{region}/admins", headers=h,
               json={"email": "region@gov.example.com"})

    h = login(client, "admin.a@a.example.com")
    staff = [("teacher1@a.example.com", "teacher"), ("teacher2@a.example.com", "teacher"),
             ("leader@a.example.com", "school_leader")]
    for email, role in staff:
        assert client.put(f"{API}/orgs/{a}/staff", headers=h,
                          json={"email": email, "role": role}).status_code == 200
    a1, a2 = (client.post(f"{API}/orgs/{a}/classes", headers=idem(h), json={
        "name": n, "grade": 4, "academic_year": "2026-2027"}).json()["id"] for n in ("4A", "4B"))
    assert client.put(f"{API}/classes/{a1}/teachers", headers=h,
                      json={"email": "teacher1@a.example.com"}).status_code == 200
    assert client.put(f"{API}/classes/{a2}/teachers", headers=h,
                      json={"email": "teacher2@a.example.com"}).status_code == 200
    pupils_a1 = client.post(f"{API}/classes/{a1}/generated-pupils", headers=idem(h),
                            json={"count": 3}).json()["sign_ins"]

    h = login(client, "admin.b@b.example.com")
    b1 = client.post(f"{API}/orgs/{b}/classes", headers=idem(h), json={
        "name": "5A", "grade": 5, "academic_year": "2026-2027"}).json()["id"]
    pupils_b1 = client.post(f"{API}/classes/{b1}/generated-pupils", headers=idem(h),
                            json={"count": 2}).json()["sign_ins"]
    client.cookies.clear()
    return World(nation, region, other, a, b, a1, a2, b1, pupils_a1, pupils_b1)


# ---- invariant 7: who sees what --------------------------------------------------------------

def test_school_a_can_never_read_or_change_school_b(client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    b_pupil = world.pupils_b1[0]["pupil_id"]
    attempts = [
        client.get(f"{API}/orgs/{world.b}"),
        client.get(f"{API}/orgs/{world.b}/staff"),
        client.get(f"{API}/orgs/{world.b}/classes"),
        client.get(f"{API}/classes/{world.class_b1}"),
        client.put(f"{API}/orgs/{world.b}/staff", headers=h,
                   json={"email": "teacher1@a.example.com", "role": "teacher"}),
        client.post(f"{API}/orgs/{world.b}/classes", headers=idem(h),
                    json={"name": "x", "grade": 1, "academic_year": "2026-2027"}),
        client.put(f"{API}/classes/{world.class_b1}/teachers", headers=h,
                   json={"email": "teacher1@a.example.com"}),
        client.post(f"{API}/classes/{world.class_b1}/generated-pupils", headers=idem(h),
                    json={"count": 1}),
        client.post(f"{API}/classes/{world.class_b1}/join-codes", headers=idem(h)),
        client.post(f"{API}/pupils/{b_pupil}/reset-sign-in", headers=idem(h)),
        client.put(f"{API}/orgs/{world.a}/parent-links", headers=h,
                   json={"email": "parent@a.example.com", "pupil_id": b_pupil}),
        client.get(f"{API}/settings/school/{world.b}"),
        client.put(f"{API}/settings/school/{world.b}/schools.join_code_days", headers=h,
                   json={"value": 3}),
        client.put(f"{API}/calendars/school/{world.b}/2026-2027", headers=h, json={
            "structure": "custom", "terms": [
                {"name": "T", "starts_on": "2026-09-01", "ends_on": "2026-12-01"}]}),
    ]
    assert [r.status_code for r in attempts] == [404] * len(attempts), [
        (r.request.method, r.request.url.path, r.status_code) for r in attempts]


def test_a_teacher_sees_only_their_own_classes(client: TestClient, world: World) -> None:
    login(client, "teacher1@a.example.com")
    classes = client.get(f"{API}/orgs/{world.a}/classes").json()["classes"]
    assert [c["id"] for c in classes] == [world.class_a1]
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 200
    assert client.get(f"{API}/classes/{world.class_a2}").status_code == 404
    # Teachers cannot run the school.
    h = login(client, "teacher1@a.example.com")
    assert client.put(f"{API}/orgs/{world.a}/staff", headers=h, json={
        "email": "teacher2@a.example.com", "role": "school_admin"}).status_code == 404
    # Leaders see every class.
    login(client, "leader@a.example.com")
    assert len(client.get(f"{API}/orgs/{world.a}/classes").json()["classes"]) == 2


def test_a_pupil_signs_in_without_email_and_sees_only_their_own(
        client: TestClient, world: World) -> None:
    p = world.pupils_a1[0]
    pupil_login(client, p["username"], p["secret"])
    me = client.get(f"{API}/me").json()
    assert me["pupil"]["id"] == p["pupil_id"] and me["pupil"]["grade"] == 4
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    assert client.get(f"{API}/orgs/{world.a}/staff").status_code == 404
    # The ordinary email sign-in does not accept a pupil's made-up address.
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={
        "email": f"{p['username']}@{schools_service.PUPIL_EMAIL_DOMAIN}",
        "password": p["secret"]})
    assert r.status_code in (401, 403)


def test_wrong_pupil_secret_is_refused(client: TestClient, world: World) -> None:
    r = client.post(f"{API}/pupil-sign-in", json={
        "username": world.pupils_a1[0]["username"], "secret": "wrong-one"})
    assert r.status_code == 403


def test_teacher_reset_issues_a_new_secret_signs_out_and_is_audited(
        client: TestClient, world: World, session: Session) -> None:
    p = world.pupils_a1[1]
    pupil_login(client, p["username"], p["secret"])
    pupil_cookie = dict(client.cookies)
    h = login(client, "teacher1@a.example.com")
    r = client.post(f"{API}/pupils/{p['pupil_id']}/reset-sign-in", headers=idem(h))
    assert r.status_code == 200
    new = r.json()
    assert new["username"] == p["username"] and new["secret"] != p["secret"]
    assert session.scalar(select(AuditEvent).where(
        AuditEvent.action == "pupil_sign_in_reset", AuditEvent.target_id == p["pupil_id"]))
    # The old session is revoked and the old secret no longer works.
    client.cookies.clear()
    client.cookies.update(pupil_cookie)
    assert client.get(f"{API}/me").status_code == 401
    assert client.post(f"{API}/pupil-sign-in", json={
        "username": p["username"], "secret": p["secret"]}).status_code == 403
    pupil_login(client, p["username"], new["secret"])
    # A teacher of another class cannot reset this pupil.
    h = login(client, "teacher2@a.example.com")
    assert client.post(f"{API}/pupils/{p['pupil_id']}/reset-sign-in",
                       headers=idem(h)).status_code == 404


def test_only_rasikh_staff_create_schools_and_authority_admins(
        client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    assert client.post(f"{API}/admin/authorities", headers=idem(h), json={
        "level": "nation", "kind": "nation", "name": "X"}).status_code == 403
    assert client.post(f"{API}/admin/organisations", headers=idem(h), json={
        "name": "Mine", "nation_id": world.nation, "curriculum_type": "ib",
        "controller_name": "Me"}).status_code == 403
    assert client.put(f"{API}/admin/authorities/{world.nation}/admins", headers=h,
                      json={"email": "admin.a@a.example.com"}).status_code == 403
    # Schools cannot grant authority or parent roles through staff grants.
    r = client.put(f"{API}/orgs/{world.a}/staff", headers=h,
                   json={"email": "parent@a.example.com", "role": "authority_admin"})
    assert r.status_code == 422


def test_only_rasikh_staff_list_every_authority_and_school(
        client: TestClient, world: World) -> None:
    for email in ("admin.a@a.example.com", "ministry@gov.example.com"):
        login(client, email)
        assert client.get(f"{API}/admin/directory").status_code == 403
    login(client, "staff@rasikh.example.com")
    out = client.get(f"{API}/admin/directory").json()
    nation = next(a for a in out["authorities"] if a["id"] == world.nation)
    assert nation["level"] == "nation" and nation["admins"] == ["ministry@gov.example.com"]
    school = next(s for s in out["schools"] if s["id"] == world.a)
    assert school["admins"] == ["admin.a@a.example.com"] and school["nation_id"] == world.nation
    assert "pupils" not in school


def test_rasikh_staff_cannot_see_a_schools_pupils(client: TestClient, world: World) -> None:
    login(client, "staff@rasikh.example.com")
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    assert client.get(f"{API}/orgs/{world.a}/classes").status_code == 404


def test_school_reference_data_is_recorded_and_changed_only_by_staff(
        client: TestClient, world: World, session: Session) -> None:
    login(client, "admin.a@a.example.com")
    org = client.get(f"{API}/orgs/{world.a}").json()
    assert org["curriculum_type"] == "british" and org["voucher"] is True
    assert org["school_type"] == "private" and org["data_controller"] == "School A LLC"
    assert org["region_id"] == world.region and org["my_roles"] == ["school_admin"]
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/admin/organisations/{world.a}/reference", headers=h,
                      json={"voucher": False}).status_code == 403
    h = login(client, "staff@rasikh.example.com")
    r = client.put(f"{API}/admin/organisations/{world.a}/reference", headers=h,
                   json={"voucher": False, "curriculum_type": "ib"})
    assert r.status_code == 200 and r.json()["voucher"] is False
    assert session.scalar(select(AuditEvent).where(AuditEvent.action == "school_reference_data"))
    bad = client.put(f"{API}/admin/organisations/{world.a}/reference", headers=h,
                     json={"curriculum_type": "martian"})
    assert bad.status_code == 422


def test_authorities_see_counts_only_and_only_within_their_area(
        client: TestClient, world: World) -> None:
    login(client, "ministry@gov.example.com")
    schools = client.get(f"{API}/authorities/{world.nation}/schools").json()["schools"]
    assert {s["name"] for s in schools} == {"School A", "School B"}
    assert all(set(s) == {"id", "name", "name_ar", "region_id", "curriculum_type", "voucher",
                          "classes"} for s in schools)
    # No pupil, roster or staff route is open to an authority.
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    assert client.get(f"{API}/orgs/{world.a}/staff").status_code == 404
    login(client, "region@gov.example.com")
    assert [s["name"] for s in client.get(
        f"{API}/authorities/{world.region}/schools").json()["schools"]] == ["School A"]
    assert client.get(f"{API}/authorities/{world.other_region}/schools").status_code == 404
    assert client.get(f"{API}/authorities/{world.nation}/schools").status_code == 404


def test_school_admin_revokes_staff_and_a_departing_teacher_leaves_their_classes(
        client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    staff = client.get(f"{API}/orgs/{world.a}/staff").json()["staff"]
    t1 = next(s for s in staff if s["email"] == "teacher1@a.example.com")
    r = client.delete(f"{API}/orgs/{world.a}/staff/{t1['membership_id']}", headers=h)
    assert r.status_code == 200
    login(client, "teacher1@a.example.com")
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    # Admins cannot remove their own admin role (the school would lock itself out).
    h = login(client, "admin.a@a.example.com")
    me = next(s for s in client.get(f"{API}/orgs/{world.a}/staff").json()["staff"]
              if s["email"] == "admin.a@a.example.com")
    assert client.delete(f"{API}/orgs/{world.a}/staff/{me['membership_id']}",
                         headers=h).status_code == 422


def test_granting_the_same_role_twice_is_idempotent(client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    body = {"email": "teacher1@a.example.com", "role": "teacher"}
    first = client.put(f"{API}/orgs/{world.a}/staff", headers=h, json=body).json()
    again = client.put(f"{API}/orgs/{world.a}/staff", headers=h, json=body).json()
    assert first == again


def test_teachers_must_be_school_staff_before_joining_a_class(
        client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    r = client.put(f"{API}/classes/{world.class_a1}/teachers", headers=h,
                   json={"email": "parent@a.example.com"})
    assert r.status_code == 422


def test_parents_are_linked_by_the_school_and_see_only_their_children(
        client: TestClient, world: World) -> None:
    child = world.pupils_a1[0]
    h = login(client, "admin.a@a.example.com")
    r = client.put(f"{API}/orgs/{world.a}/parent-links", headers=h,
                   json={"email": "parent@a.example.com", "pupil_id": child["pupil_id"]})
    assert r.status_code == 200
    again = client.put(f"{API}/orgs/{world.a}/parent-links", headers=h,
                       json={"email": "parent@a.example.com", "pupil_id": child["pupil_id"]})
    assert again.json() == r.json()
    login(client, "parent@a.example.com")
    me = client.get(f"{API}/me").json()
    assert [c["id"] for c in me["children"]] == [child["pupil_id"]]
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    # Parents cannot link themselves.
    h = login(client, "parent@a.example.com")
    other = world.pupils_a1[1]["pupil_id"]
    assert client.put(f"{API}/orgs/{world.a}/parent-links", headers=h, json={
        "email": "parent@a.example.com", "pupil_id": other}).status_code == 404


# ---- joining with a class code ---------------------------------------------------------------

def test_real_pupils_cannot_join_until_their_authority_permits_it(
        client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    code = client.post(f"{API}/classes/{world.class_a1}/join-codes",
                       headers=idem(h)).json()["code"]
    client.cookies.clear()
    r = client.post(f"{API}/join", json={"code": code, "display_name": "Mariam A."})
    assert r.status_code == 409


@pytest.fixture
def real_pupils(client: TestClient, world: World) -> None:
    """The ministry permits real pupils (children's-data permission in place) and School A
    switches them on. B0: Rasikh staff first record the NCSA special-nature permit."""
    h = login(client, "staff@rasikh.example.com")
    assert client.post("/api/v1/privacy/permits", headers=idem(h), json={
        "reference": "NCSA-TEST-1", "holder": "Ministry pilot", "granted_on": "2026-01-01",
        "authority_id": str(world.nation)}).status_code == 201
    h = login(client, "ministry@gov.example.com")
    assert client.put(f"{API}/settings/nation/{world.nation}/pupils.real_pupils_permitted",
                      headers=h, json={"value": True, "reason": "PDPPL permission"}
                      ).status_code == 200
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/settings/school/{world.a}/pupils.real_pupils_enabled", headers=h,
                      json={"value": True}).status_code == 200
    client.cookies.clear()


def link_and_consent(client: TestClient, world: World, pupil_id: str) -> None:
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/orgs/{world.a}/parent-links", headers=h, json={
        "email": "parent@a.example.com", "pupil_id": pupil_id}).status_code == 200
    h = login(client, "parent@a.example.com")
    r = client.put(f"{API}/children/{pupil_id}/consent", headers=h, json={"give": True})
    assert r.json() == {"consent_status": "given"}
    client.cookies.clear()


@pytest.mark.usefixtures("real_pupils")
def test_join_with_code_waits_for_the_teacher_and_the_sign_in_is_collected_once(
        client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    code = client.post(f"{API}/classes/{world.class_a1}/join-codes",
                       headers=idem(h)).json()["code"]
    client.cookies.clear()
    r = client.post(f"{API}/join", json={"code": code.lower(), "display_name": "Mariam A."})
    assert r.status_code == 200 and r.json()["status"] == "pending"
    ticket = r.json()["ticket"]
    assert client.post(f"{API}/join/collect", json={"ticket": ticket}).json() == {
        "status": "pending", "sign_in": None}

    # Another class's teacher cannot see or decide it.
    login(client, "teacher2@a.example.com")
    assert client.get(f"{API}/classes/{world.class_a1}").status_code == 404
    h = login(client, "teacher1@a.example.com")
    reqs = client.get(f"{API}/classes/{world.class_a1}").json()["join_requests"]
    assert [q["display_name"] for q in reqs] == ["Mariam A."]
    url = f"{API}/classes/{world.class_a1}/join-requests/{reqs[0]['id']}"
    assert client.put(url, headers=h, json={"approve": True}).json() == {"status": "approved"}
    assert client.put(url, headers=h, json={"approve": True}).json() == {"status": "approved"}

    client.cookies.clear()
    got = client.post(f"{API}/join/collect", json={"ticket": ticket}).json()
    assert got["status"] == "collected" and got["sign_in"]["display_name"] == "Mariam A."
    again = client.post(f"{API}/join/collect", json={"ticket": ticket}).json()
    assert again == {"status": "collected", "sign_in": None}
    # No sign-in until a parent consents.
    r = client.post(f"{API}/pupil-sign-in", json={
        "username": got["sign_in"]["username"], "secret": got["sign_in"]["secret"]})
    assert r.status_code == 403 and "consent" in r.json()["detail"]
    link_and_consent(client, world, got["sign_in"]["pupil_id"])
    pupil_login(client, got["sign_in"]["username"], got["sign_in"]["secret"])
    assert client.get(f"{API}/me").json()["pupil"]["display_name"] == "Mariam A."
    assert client.get(f"{API}/me").json()["name"] == "Mariam A."  # not the school username


@pytest.mark.usefixtures("real_pupils")
def test_a_roster_match_is_approved_without_waiting(client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    client.post(f"{API}/classes/{world.class_a1}/expected-pupils", headers=idem(h),
                json={"names": ["Mariam  Al-Thani"]})
    code = client.post(f"{API}/classes/{world.class_a1}/join-codes",
                       headers=idem(h)).json()["code"]
    client.cookies.clear()
    r = client.post(f"{API}/join", json={"code": code, "display_name": "mariam al-thani"})
    assert r.json()["status"] == "approved"
    # The match is used up: a second joiner with the same name waits for the teacher.
    r2 = client.post(f"{API}/join", json={"code": code, "display_name": "Mariam Al-Thani"})
    assert r2.json()["status"] == "pending"


@pytest.mark.usefixtures("real_pupils")
def test_revoked_and_unknown_codes_are_refused(client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    code = client.post(f"{API}/classes/{world.class_a1}/join-codes",
                       headers=idem(h)).json()["code"]
    assert client.delete(f"{API}/classes/{world.class_a1}/join-codes",
                         headers=h).json() == {"revoked": 1}
    client.cookies.clear()
    assert client.post(f"{API}/join", json={"code": code, "display_name": "A"}
                       ).status_code == 403
    assert client.post(f"{API}/join", json={"code": "NOPE2345", "display_name": "A"}
                       ).status_code == 403


# ---- policy settings: storage, locks, audit --------------------------------------------------

def test_a_national_lock_binds_schools_and_every_change_is_audited(
        client: TestClient, world: World, session: Session) -> None:
    key = "language.pupils_can_switch"
    h = login(client, "admin.a@a.example.com")
    ok = client.put(f"{API}/settings/school/{world.a}/{key}", headers=h, json={"value": True})
    assert ok.status_code == 200 and ok.json()["changed"] is True

    h = login(client, "ministry@gov.example.com")
    r = client.put(f"{API}/settings/nation/{world.nation}/{key}", headers=h,
                   json={"value": False, "locked": True, "reason": "Arabic-first pilot"})
    assert r.status_code == 200
    # Idempotent: the same write again changes nothing and adds no audit entry.
    again = client.put(f"{API}/settings/nation/{world.nation}/{key}", headers=h,
                       json={"value": False, "locked": True, "reason": "Arabic-first pilot"})
    assert again.json()["changed"] is False
    hist = client.get(f"{API}/settings/nation/{world.nation}/{key}/history").json()["history"]
    assert len(hist) == 1 and hist[0]["new"]["locked"] is True
    assert hist[0]["reason"] == "Arabic-first pilot"
    assert hist[0]["by"] == "ministry@gov.example.com"

    h = login(client, "admin.a@a.example.com")
    view = {s["key"]: s for s in client.get(f"{API}/settings/school/{world.a}").json()[
        "settings"]}
    assert view[key]["value"] is False and view[key]["locked_at"] == "nation"
    assert view[key]["this_level_may_set"] is False
    refused = client.put(f"{API}/settings/school/{world.a}/{key}", headers=h,
                         json={"value": True})
    assert refused.status_code == 422 and "locked" in refused.json()["detail"]
    # The audit trail cannot be rewritten.
    with pytest.raises(DBAPIError):
        with session.begin_nested():
            session.execute(text("delete from schools_setting_audit"))
    assert session.scalar(select(SettingAudit).where(SettingAudit.key == key)) is not None


def test_every_setting_has_plain_names_in_both_languages(
        client: TestClient, world: World) -> None:
    """Policy is set from a screen, so no setting may reach it as a bare key or a code."""
    from app.modules.policy.labels import PATH, group_order
    from app.modules.policy.registry import REGISTRY

    stored = json.loads(PATH.read_text(encoding="utf-8"))
    keys = {d.key for d in REGISTRY}
    assert set(stored["settings"]) == keys, "add or remove the label in policy/labels.json"
    arabic = re.compile("[\u0600-\u06ff]")
    for d in REGISTRY:
        words = stored["settings"][d.key]
        assert d.key.split(".")[0] in group_order(), d.key
        assert words["name"] and arabic.search(words["name_ar"]), d.key
        assert arabic.search(words["description_ar"]), d.key
        if d.type is str and d.choices:
            assert set(words["choices"]) == set(d.choices), d.key
    login(client, "admin.a@a.example.com")
    view = {s["key"]: s for s in client.get(f"{API}/settings/school/{world.a}").json()[
        "settings"]}
    row = view["timetable.school_days"]
    assert row["name"] == "Teaching days" and row["group"]["key"] == "timetable"
    assert row["choice_labels"]["sun_thu"]["name"] == "Sunday to Thursday"


def test_ranges_narrowed_above_hold_below(client: TestClient, world: World) -> None:
    key = "schools.join_code_days"
    h = login(client, "region@gov.example.com")
    assert client.put(f"{API}/settings/region/{world.region}/{key}", headers=h,
                      json={"maximum": 7}).status_code == 200
    # A region admin cannot touch the nation or another region.
    assert client.put(f"{API}/settings/nation/{world.nation}/{key}", headers=h,
                      json={"value": 3}).status_code == 404
    assert client.put(f"{API}/settings/region/{world.other_region}/{key}", headers=h,
                      json={"value": 3}).status_code == 404
    h = login(client, "leader@a.example.com")
    assert client.put(f"{API}/settings/school/{world.a}/{key}", headers=h,
                      json={"value": 14}).status_code == 422
    assert client.put(f"{API}/settings/school/{world.a}/{key}", headers=h,
                      json={"value": 3}).status_code == 200
    # Teachers may read the school's settings but not change them.
    h = login(client, "teacher1@a.example.com")
    assert client.get(f"{API}/settings/school/{world.a}").status_code == 200
    assert client.put(f"{API}/settings/school/{world.a}/{key}", headers=h,
                      json={"value": 5}).status_code == 404
    # The join code a teacher makes now lasts 3 days.
    r = client.post(f"{API}/classes/{world.class_a1}/join-codes", headers=idem(h)).json()
    days = (date.fromisoformat(r["expires_at"][:10]) - schools_service._now().date()).days
    assert days == 3


def test_settings_reject_unknown_keys_wrong_types_and_class_locks(
        client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/settings/school/{world.a}/nope.nothing", headers=h,
                      json={"value": 1}).status_code == 404
    assert client.put(f"{API}/settings/school/{world.a}/schools.join_code_days", headers=h,
                      json={"value": "seven"}).status_code == 422
    h = login(client, "teacher1@a.example.com")
    r = client.put(f"{API}/settings/class/{world.class_a1}/wellbeing.practice_session_cap_minutes",
                   headers=h, json={"value": 20, "locked": True})
    assert r.status_code == 422
    ok = client.put(f"{API}/settings/class/{world.class_a1}/"
                    "wellbeing.practice_session_cap_minutes", headers=h, json={"value": 20})
    assert ok.status_code == 200
    # Clearing returns the class to what the school says.
    cleared = client.put(f"{API}/settings/class/{world.class_a1}/"
                         "wellbeing.practice_session_cap_minutes", headers=h, json={})
    assert cleared.json()["new"] is None


def test_the_wellbeing_check_in_needs_authority_permission(
        client: TestClient, world: World) -> None:
    key = "wellbeing.checkin_enabled"
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/{key}", headers=h, json={"value": True})
    view = {s["key"]: s for s in client.get(f"{API}/settings/school/{world.a}").json()[
        "settings"]}
    assert view[key]["value"] is False
    h = login(client, "region@gov.example.com")
    client.put(f"{API}/settings/region/{world.region}/wellbeing.checkin_permitted", headers=h,
               json={"value": True})
    login(client, "admin.a@a.example.com")
    view = {s["key"]: s for s in client.get(f"{API}/settings/school/{world.a}").json()[
        "settings"]}
    assert view[key]["value"] is True


# ---- language switch (WS1 left this to WS3) --------------------------------------------------

def test_pupils_cannot_switch_language_when_their_school_says_so(
        client: TestClient, world: World) -> None:
    p = world.pupils_a1[2]
    h = pupil_login(client, p["username"], p["secret"])
    assert client.put("/api/v1/me/locale", headers=h, json={"locale": "en"}).status_code == 200
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/language.pupils_can_switch", headers=h,
               json={"value": False})
    # Staff can still switch.
    assert client.put("/api/v1/me/locale", headers=h, json={"locale": "ar"}).status_code == 200
    h = pupil_login(client, p["username"], p["secret"])
    assert client.put("/api/v1/me/locale", headers=h, json={"locale": "ar"}).status_code == 403
    # Setting the language they already have is not a switch.
    assert client.put("/api/v1/me/locale", headers=h, json={"locale": "en"}).status_code == 200
    # School B's pupils are not affected.
    q = world.pupils_b1[0]
    h = pupil_login(client, q["username"], q["secret"])
    assert client.put("/api/v1/me/locale", headers=h, json={"locale": "ar"}).status_code == 200


# ---- calendars -------------------------------------------------------------------------------

SEMESTERS = {"structure": "two_semesters", "terms": [
    {"name": "Semester 1", "name_ar": "الفصل الأول", "starts_on": "2026-08-30",
     "ends_on": "2026-12-31"},
    {"name": "Semester 2", "name_ar": "الفصل الثاني", "starts_on": "2027-01-10",
     "ends_on": "2027-06-15"}]}
TERMS = {"structure": "three_terms", "terms": [
    {"name": "Autumn", "starts_on": "2026-08-25", "ends_on": "2026-12-15"},
    {"name": "Spring", "starts_on": "2027-01-05", "ends_on": "2027-03-25"},
    {"name": "Summer", "starts_on": "2027-04-10", "ends_on": "2027-06-30"}]}


def test_schools_follow_the_national_calendar_unless_they_set_their_own(
        client: TestClient, world: World, session: Session) -> None:
    url_n = f"{API}/calendars/nation/{world.nation}/2026-2027"
    url_a = f"{API}/calendars/school/{world.a}/2026-2027"
    h = login(client, "ministry@gov.example.com")
    r = client.put(url_n, headers=h, json=SEMESTERS)
    assert r.status_code == 200 and r.json()["changed"] is True
    assert client.put(url_n, headers=h, json=SEMESTERS).json()["changed"] is False

    h = login(client, "admin.a@a.example.com")
    cal = client.get(url_a).json()["calendar"]
    assert cal["source"] == "nation" and cal["structure"] == "two_semesters"
    assert cal["terms"][1]["name_ar"] == "الفصل الثاني"
    # A British-curriculum school runs three terms.
    assert client.put(url_a, headers=h, json=TERMS).status_code == 200
    cal = client.get(url_a).json()["calendar"]
    assert cal["source"] == "school" and [t["name"] for t in cal["terms"]] == [
        "Autumn", "Spring", "Summer"]
    svc = schools_service.Schools(session, None)  # type: ignore[arg-type]
    term = svc.term_on(uuid.UUID(world.a), date(2027, 2, 1))
    assert term is not None and term.name == "Spring"
    assert svc.term_on(uuid.UUID(world.a), date(2027, 7, 20)) is None
    # Teachers and pupils can read their school's calendar.
    login(client, "teacher1@a.example.com")
    assert client.get(url_a).status_code == 200
    p = world.pupils_a1[0]
    pupil_login(client, p["username"], p["secret"])
    assert client.get(url_a).json()["calendar"]["source"] == "school"

    # Once the ministry locks its calendar, every school follows it and cannot change it.
    h = login(client, "ministry@gov.example.com")
    client.put(url_n, headers=h, json={**SEMESTERS, "locked": True})
    h = login(client, "admin.a@a.example.com")
    cal = client.get(url_a).json()["calendar"]
    assert cal["source"] == "nation" and cal["locked_at"] == "nation"
    assert client.put(url_a, headers=h, json=TERMS).status_code == 409


@pytest.mark.parametrize("body", [
    {"structure": "two_semesters", "terms": TERMS["terms"]},  # wrong count
    {"structure": "custom", "terms": [  # overlap
        {"name": "A", "starts_on": "2026-09-01", "ends_on": "2026-12-01"},
        {"name": "B", "starts_on": "2026-11-01", "ends_on": "2027-03-01"}]},
    {"structure": "custom", "terms": [  # outside the year
        {"name": "A", "starts_on": "2025-09-01", "ends_on": "2025-12-01"}]},
    {"structure": "custom", "terms": [  # ends before it starts
        {"name": "A", "starts_on": "2026-12-01", "ends_on": "2026-09-01"}]},
])
def test_calendars_are_validated(client: TestClient, world: World, body: dict[str, Any]) -> None:
    h = login(client, "admin.a@a.example.com")
    r = client.put(f"{API}/calendars/school/{world.a}/2026-2027", headers=h, json=body)
    assert r.status_code == 422, r.text


def test_a_bad_school_year_is_refused(client: TestClient, world: World) -> None:
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/calendars/school/{world.a}/2026-2028", headers=h,
                      json=SEMESTERS).status_code == 422
    assert client.post(f"{API}/orgs/{world.a}/classes", headers=idem(h), json={
        "name": "x", "grade": 4, "academic_year": "2026-2028"}).status_code == 422


# ---- real pupils, including under-13s: authority permission, parental consent, retention -----

def test_real_pupils_need_a_recorded_ncsa_permit(client: TestClient, world: World) -> None:
    """B0 hard gate (PDPPL Art. 16): the settings alone are not enough."""
    h = login(client, "ministry@gov.example.com")
    client.put(f"{API}/settings/nation/{world.nation}/pupils.real_pupils_permitted", headers=h,
               json={"value": True, "reason": "PDPPL permission"})
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/pupils.real_pupils_enabled", headers=h,
               json={"value": True})
    h = login(client, "teacher1@a.example.com")
    url = f"{API}/classes/{world.class_a1}/pupils"
    r = client.post(url, headers=idem(h), json={"names": ["Noor K."]})
    assert r.status_code == 409 and "NCSA" in r.json()["detail"]
    # Only Rasikh staff can record a permit.
    h = login(client, "admin.a@a.example.com")
    assert client.post("/api/v1/privacy/permits", headers=idem(h), json={
        "reference": "NCSA-1", "holder": "School A", "granted_on": "2026-01-01"}
        ).status_code == 404


def test_real_pupils_need_the_authority_and_the_school(client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    url = f"{API}/classes/{world.class_a1}/pupils"
    assert client.post(url, headers=idem(h), json={"names": ["Noor K."]}).status_code == 409
    # The school switching on alone is not enough: its authority must permit it first.
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/pupils.real_pupils_enabled", headers=h,
               json={"value": True})
    h = login(client, "teacher1@a.example.com")
    assert client.post(url, headers=idem(h), json={"names": ["Noor K."]}).status_code == 409
    # Schools cannot grant themselves the permission.
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/settings/school/{world.a}/pupils.real_pupils_permitted",
                      headers=h, json={"value": True}).status_code == 422


@pytest.mark.usefixtures("real_pupils")
def test_real_pupil_names_are_minimal(client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    url = f"{API}/classes/{world.class_a1}/pupils"
    for bad in ["Noor 55512345", "noor@example.com", "A" * 31]:
        assert client.post(url, headers=idem(h), json={"names": [bad]}).status_code == 422, bad


@pytest.mark.usefixtures("real_pupils")
def test_a_real_pupil_signs_in_only_after_a_linked_parent_consents(
        client: TestClient, world: World, session: Session) -> None:
    h = login(client, "teacher1@a.example.com")
    r = client.post(f"{API}/classes/{world.class_a1}/pupils", headers=idem(h),
                    json={"names": ["Noor K."]})
    assert r.status_code == 201
    p = r.json()["sign_ins"][0]
    roster = client.get(f"{API}/classes/{world.class_a1}").json()["pupils"]
    assert next(x for x in roster if x["id"] == p["pupil_id"])["consent_status"] == "pending"
    assert client.post(f"{API}/pupil-sign-in", json={
        "username": p["username"], "secret": p["secret"]}).status_code == 403
    # A parent the school has not linked cannot consent.
    h = login(client, "teacher2@a.example.com")
    assert client.put(f"{API}/children/{p['pupil_id']}/consent", headers=h,
                      json={"give": True}).status_code == 404
    # By default the school cannot stand in for the parent.
    h = login(client, "admin.a@a.example.com")
    assert client.put(f"{API}/pupils/{p['pupil_id']}/consent", headers=h,
                      json={"give": True, "reference": "F-1"}).status_code == 422
    link_and_consent(client, world, p["pupil_id"])
    pupil_login(client, p["username"], p["secret"])
    assert session.scalar(select(PupilConsent).where(
        PupilConsent.pupil_id == uuid.UUID(p["pupil_id"]))).method == "parent_in_app"

    # Withdrawing stops sign-in at once and the data goes at the next nightly run.
    pupil_cookie = dict(client.cookies)
    h = login(client, "parent@a.example.com")
    assert client.put(f"{API}/children/{p['pupil_id']}/consent", headers=h,
                      json={"give": False}).json() == {"consent_status": "withdrawn"}
    client.cookies.clear()
    client.cookies.update(pupil_cookie)
    assert client.get(f"{API}/me").status_code == 401
    out = retention.purge_pupils(session, schools_service._now())
    assert out["consent_withdrawn"] == 1
    assert session.get(Pupil, uuid.UUID(p["pupil_id"])) is None
    # The consent evidence is kept (ids only) and cannot be rewritten.
    assert len(session.scalars(select(PupilConsent).where(
        PupilConsent.pupil_id == uuid.UUID(p["pupil_id"]))).all()) == 2
    with pytest.raises(DBAPIError):
        with session.begin_nested():
            session.execute(text("delete from schools_pupil_consents"))


@pytest.mark.usefixtures("real_pupils")
def test_a_school_records_a_signed_form_only_where_forms_are_allowed(
        client: TestClient, world: World) -> None:
    h = login(client, "teacher1@a.example.com")
    p = client.post(f"{API}/classes/{world.class_a1}/pupils", headers=idem(h),
                    json={"names": ["Omar S."]}).json()["sign_ins"][0]
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/pupils.consent_method", headers=h,
               json={"value": "school_form"})
    url = f"{API}/pupils/{p['pupil_id']}/consent"
    assert client.put(url, headers=h, json={"give": True}).status_code == 422  # no reference
    assert client.put(url, headers=h, json={"give": True, "reference": "Form 2026/014"}
                      ).json() == {"consent_status": "given"}
    # A teacher cannot record consent.
    h = login(client, "teacher1@a.example.com")
    assert client.put(url, headers=h, json={"give": True, "reference": "x"}).status_code == 404
    pupil_login(client, p["username"], p["secret"])


@pytest.mark.usefixtures("real_pupils")
def test_departed_and_unconsented_pupils_are_erased_on_time(
        client: TestClient, world: World, session: Session) -> None:
    h = login(client, "teacher1@a.example.com")
    issued = client.post(f"{API}/classes/{world.class_a1}/pupils", headers=idem(h),
                         json={"names": ["Leaves L.", "Never C."]}).json()["sign_ins"]
    leaver, never = (uuid.UUID(x["pupil_id"]) for x in issued)
    link_and_consent(client, world, str(leaver))
    h = login(client, "admin.a@a.example.com")
    assert client.post(f"{API}/pupils/{leaver}/leave", headers=h).status_code == 200
    assert client.post(f"{API}/pupil-sign-in", json={
        "username": issued[0]["username"], "secret": issued[0]["secret"]}).status_code == 403
    now = schools_service._now()
    kept = retention.purge_pupils(session, now + timedelta(days=29))
    assert kept["left"] == 0 and kept["consent_never_given"] == 0
    assert session.get(Pupil, leaver) is not None
    out = retention.purge_pupils(session, now + timedelta(days=31))
    assert out["consent_never_given"] == 1 and session.get(Pupil, never) is None
    assert out["left"] == 0  # default 90 days after leaving
    # An authority can shorten it for its schools.
    h = login(client, "ministry@gov.example.com")
    client.put(f"{API}/settings/nation/{world.nation}/privacy.pupil_retention_days_after_leaving",
               headers=h, json={"value": 30, "locked": True})
    out = retention.purge_pupils(session, now + timedelta(days=31))
    assert out["left"] == 1 and session.get(Pupil, leaver) is None
    # Generated pupils are untouched.
    assert len(session.scalars(select(Pupil).where(Pupil.generated.is_(True))).all()) == 5


def test_retention_default_is_short_and_bounded(client: TestClient, world: World) -> None:
    login(client, "admin.a@a.example.com")
    view = {s["key"]: s for s in client.get(f"{API}/settings/school/{world.a}").json()[
        "settings"]}
    r = view["privacy.pupil_retention_days_after_leaving"]
    assert (r["value"], r["minimum"], r["maximum"]) == (90, 30, 730)
    assert view["pupils.real_pupils_enabled"]["value"] is False
    assert view["pupils.consent_method"]["value"] == "parent_in_app"


def test_pupils_get_no_ai_help_unless_the_school_opts_in(
        client: TestClient, world: World) -> None:
    p = world.pupils_a1[0]
    pupil_login(client, p["username"], p["secret"])
    assert client.get(f"{API}/me").json()["pupil"]["ai_help"] is False
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/pupils.ai_help_enabled", headers=h,
               json={"value": True})
    pupil_login(client, p["username"], p["secret"])
    assert client.get(f"{API}/me").json()["pupil"]["ai_help"] is True


def test_me_carries_the_display_settings_the_web_honours(
        client: TestClient, world: World) -> None:
    """Item 27: large type, handwriting, quiet hours come from the school's settings."""
    p = world.pupils_a1[0]
    pupil_login(client, p["username"], p["secret"])
    exp = client.get(f"{API}/me").json()["experience"]
    assert exp["large_type_max_grade"] == 2 and exp["handwriting_recognition"] is True
    assert exp["quiet_hours"] == {"start": 20, "end": 7, "for": "pupil"}
    assert isinstance(exp["quiet_now"], bool) and "voice_staff_cloud" not in exp
    assert exp["portfolio_max_grade"] == 6  # so an older pupil's home does not ask for one
    h = login(client, "admin.a@a.example.com")
    client.put(f"{API}/settings/school/{world.a}/experience.large_type_max_grade", headers=h,
               json={"value": 4})
    adult = client.get(f"{API}/me", headers=h).json()["experience"]
    assert adult["large_type_max_grade"] == 4 and adult["quiet_hours"]["for"] == "adult"
    assert adult["voice_staff_cloud"] is False and "portfolio_max_grade" not in adult
    pupil_login(client, p["username"], p["secret"])
    assert client.get(f"{API}/me").json()["experience"]["large_type_max_grade"] == 4


def test_quiet_hours_cross_midnight_on_the_school_clock() -> None:
    from datetime import datetime

    from app.modules.schools.service import SCHOOL_TZ, in_quiet_hours

    def at(h: int) -> datetime:
        return datetime(2026, 12, 21, h, 30, tzinfo=SCHOOL_TZ)
    assert in_quiet_hours(at(21), 20, 7) and in_quiet_hours(at(3), 20, 7)
    assert not in_quiet_hours(at(12), 20, 7)
    assert in_quiet_hours(at(13), 12, 14) and not in_quiet_hours(at(15), 12, 14)


def test_a_pupil_cannot_change_or_close_the_sign_in_the_school_gave_them(
        client: TestClient, world: World) -> None:
    """The school issues and resets it. A child must not add an email address or, by closing the
    account, erase the school's records."""
    p = world.pupils_a1[0]
    h = pupil_login(client, p["username"], p["secret"])
    for path, body in (
            ("me/password", {"current_password": p["secret"],
                             "new_password": "a long new secret of my own"}),
            ("me/email", {"new_email": "me@home.example.com", "password": p["secret"]}),
            ("me/mfa/start", {}), ("me/passkeys/start", {}),
            ("account/close", {"password": p["secret"], "confirm": "CLOSE"})):
        assert client.post(f"/api/v1/{path}", headers=h, json=body).status_code == 403, path
    assert client.get("/api/v1/me").json()["school_pupil"] is True
    check = client.get("/api/v1/account/close-check").json()
    assert check["can_close"] is False and check["reason"] == "school"


def test_families_and_colleagues_see_the_name_the_school_gives_a_teacher(
        client: TestClient, world: World, session: Session) -> None:
    schools = schools_service.Schools(session, None)  # type: ignore[arg-type]
    body = {"email": "teacher1@a.example.com", "role": "teacher"}
    h = login(client, "teacher1@a.example.com")
    assert client.put(f"{API}/orgs/{world.a}/staff", headers=h, json={
        **body, "name": "Me"}).status_code == 404  # only the school's admin names people
    h = login(client, "admin.a@a.example.com")
    one = client.put(f"{API}/orgs/{world.a}/staff", headers=h, json={**body, "name": " Ms  Huda "})
    again = client.put(f"{API}/orgs/{world.a}/staff", headers=h, json=body)
    assert one.json() == again.json()  # the same role, and no name leaves the old one
    staff = client.get(f"{API}/orgs/{world.a}/staff").json()["staff"]
    person = next(s for s in staff if s["email"] == body["email"] and s["scope_level"] == "school")
    assert person["name"] == "Ms Huda"
    user = session.scalar(select(User).where(User.email == body["email"]))
    assert user is not None and schools.staff_labels([user.id]) == {user.id: "Ms Huda"}
    # The class page lists its teachers by that name (it listed sign-in emails).
    assert client.put(f"{API}/classes/{world.class_a1}/teachers", headers=h,
                      json={"email": "teacher2@a.example.com"}).status_code == 200
    listed = {x["email"]: x["name"]
              for x in client.get(f"{API}/classes/{world.class_a1}").json()["teachers"]}
    assert listed == {body["email"]: "Ms Huda", "teacher2@a.example.com": None}
    # Their own account badge shows that name's first letter, never the sign-in email's
    # (audit of 26 Dec 2026). An account no school has named gets no name at all.
    login(client, "teacher1@a.example.com")
    assert client.get(f"{API}/me").json()["name"] == "Ms Huda"
    login(client, "admin.a@a.example.com")
    assert "name" not in client.get(f"{API}/me").json()
