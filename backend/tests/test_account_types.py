"""Sign up as a learner or as a parent, own study profiles, and per-exam enrolments."""

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.curriculum import exams
from tests.test_accounts import GOOD, link_token, sign_in

KEY = {"Idempotency-Key": "account-types-once"}  # an Idempotency-Key value, not a credential


def register(client: TestClient, mail: FakeEmailSender, **extra: object) -> None:
    body = {"email": "me@example.com", "password": GOOD, "accepted_terms": True,
            "is_adult": True, **extra}
    r = client.post("/api/v1/auth/register", json=body)
    assert r.status_code == 202, r.text
    assert client.post("/api/v1/auth/verify-email",
                       json={"token": link_token(mail)}).status_code == 200


def test_learner_sign_up_gets_a_ready_study_profile(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    register(client, mail, account_type="learner", nickname="Ali")
    sign_in(client, "me@example.com")
    me = client.get("/api/v1/me").json()
    assert me["account_type"] == "learner"
    [own] = me["students"]
    assert own["nickname"] == "Ali" and own["age_band"] == "18+" and own["is_self"]
    assert own["consents"]["guardian_consent"] and own["exams"] == ["sat"]
    # consent recorded once, in the app, marked as self-consent; no consent email was sent
    rows = session.execute(text(
        "select method, detail from identity_consent_records where kind = 'guardian_consent'"
    )).all()
    assert [(r.method, r.detail) for r in rows] == [("in_app", {"self": True})]
    assert not any("consent" in m.subject.lower() for m in mail.sent)


def test_learner_profile_has_no_consent_before_the_email_is_confirmed(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    client.post("/api/v1/auth/register", json={
        "email": "me@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True,
        "account_type": "learner", "nickname": "Ali"})
    n = session.execute(text("select count(*) from identity_consent_records "
                             "where kind = 'guardian_consent'")).scalar_one()
    assert n == 0


def test_learner_sign_up_rules(client: TestClient) -> None:
    base = {"email": "me@example.com", "password": GOOD, "accepted_terms": True,
            "is_adult": True, "account_type": "learner", "nickname": "Ali"}
    for bad in ({"is_adult": False}, {"nickname": ""}, {"nickname": None},
                {"exam": "cfa-l1"}, {"exam": "nope"}, {"account_type": "teacher"}):
        assert client.post("/api/v1/auth/register", json={**base, **bad}).status_code == 422


def test_parent_sign_up_is_the_default_and_starts_empty(
    client: TestClient, mail: FakeEmailSender
) -> None:
    register(client, mail)
    sign_in(client, "me@example.com")
    me = client.get("/api/v1/me").json()
    assert me["account_type"] == "parent" and me["students"] == []


def test_parent_can_add_their_own_study_profile_once(
    client: TestClient, mail: FakeEmailSender
) -> None:
    register(client, mail, account_type="parent")
    csrf = sign_in(client, "me@example.com")
    body = {"nickname": "Mum", "age_band": "18+", "for_self": True}
    r = client.post("/api/v1/students", json=body, headers={**KEY, **csrf})
    assert r.status_code == 201, r.text
    assert r.json()["is_self"] and r.json()["consents"]["guardian_consent"]
    again = client.post("/api/v1/students", json=body,
                        headers={"Idempotency-Key": "account-types-twice", **csrf})
    assert again.status_code == 422
    teen_self = client.post("/api/v1/students", json={**body, "age_band": "16-17"},
                            headers={"Idempotency-Key": "account-types-thrice", **csrf})
    assert teen_self.status_code == 422


def test_child_added_by_a_learner_still_needs_the_consent_email(
    client: TestClient, mail: FakeEmailSender
) -> None:
    register(client, mail, account_type="learner", nickname="Ali")
    csrf = sign_in(client, "me@example.com")
    r = client.post("/api/v1/students", json={"nickname": "Sam", "age_band": "13-15"},
                    headers={**KEY, **csrf})
    assert r.status_code == 201
    child = r.json()
    assert not child["is_self"] and not child["consents"]["guardian_consent"]
    assert "consent" in mail.sent[-1].subject.lower()


def test_enrolment_is_idempotent_and_only_for_live_exams(
    client: TestClient, mail: FakeEmailSender
) -> None:
    register(client, mail, account_type="learner", nickname="Ali")
    csrf = sign_in(client, "me@example.com")
    sid = client.get("/api/v1/me").json()["students"][0]["id"]
    for _ in range(2):
        r = client.put(f"/api/v1/students/{sid}/enrolments", json={"exam": "sat"}, headers=csrf)
        assert r.status_code == 200 and r.json() == {"exams": ["sat"]}
    planned = client.put(f"/api/v1/students/{sid}/enrolments", json={"exam": "cfa-l1"},
                         headers=csrf)
    assert planned.status_code == 422


def test_enrolment_needs_ownership(client: TestClient, mail: FakeEmailSender) -> None:
    register(client, mail, account_type="learner", nickname="Ali")
    sign_in(client, "me@example.com")
    sid = client.get("/api/v1/me").json()["students"][0]["id"]
    client.post("/api/v1/auth/register", json={
        "email": "other@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True})
    assert client.post("/api/v1/auth/verify-email",
                       json={"token": link_token(mail)}).status_code == 200
    csrf = sign_in(client, "other@example.com")
    r = client.put(f"/api/v1/students/{sid}/enrolments", json={"exam": "sat"}, headers=csrf)
    assert r.status_code == 404


def test_exam_registry_points_at_existing_content() -> None:
    ids = [e.id for e in exams.all_exams()]
    assert ids[0] == "sat" and len(ids) == len(set(ids))
    for e in exams.all_exams():
        assert e.status in ("live", "planned")
        if e.status == "live":
            folder = exams.content_dir(e.id)
            for sub in ("blueprint/skills.json", "blueprint/test_structure.json", "items",
                        "lessons"):  # plans and traps are SAT-only for now (ADDING_AN_EXAM.md)
                assert (folder / sub).exists(), f"{e.id}: missing {sub}"
