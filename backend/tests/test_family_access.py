"""Age checks at sign-up (Google birthday, school email) and parents inviting a child to their
own sign-in by email. Design: docs/product/AGE_AND_FAMILY_ACCESS.md."""

import base64
import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import deps
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.identity import age
from app.modules.identity.google import (
    BIRTHDAY_SCOPE,
    GoogleError,
    GoogleIdentity,
    HttpGoogleClient,
    pick_birthday,
    read_id_token,
)
from tests.test_accounts import GOOD, link_token, sign_in, signup

TODAY = date(2026, 11, 6)
ADULT = GoogleIdentity("g-adult", "pat@gmail.com", True, None, date(1990, 5, 1))


# ---- pure age rules ---------------------------------------------------------------------
def test_age_bands_from_a_birth_date() -> None:
    assert age.age_on(date(2010, 11, 7), TODAY) == 15  # birthday tomorrow
    assert age.band_for(date(2013, 11, 6), TODAY) == "13-15"  # 13 today
    assert age.band_for(date(2010, 11, 6), TODAY) == "16-17"
    assert age.band_for(date(2008, 11, 6), TODAY) == "18+"
    with pytest.raises(age.TooYoung):
        age.band_for(date(2013, 11, 7), TODAY)
    assert age.turns_18_month(date(2010, 3, 29)) == date(2028, 3, 1)


def test_school_emails_count_as_under_18_but_universities_do_not() -> None:
    for email in ("kid@stu.district.k12.ca.us", "a@pupil.sch.uk", "x@gmail.com"):
        assert age.is_school_email(email) is (not email.endswith("gmail.com"))
    assert age.is_school_email("x@gmail.com", hosted_domain="springfield.k12.il.us")
    for email in ("a@mit.edu", "b@ox.ac.uk", "c@schoolofrock.com"):
        assert not age.is_school_email(email)


def test_self_sign_up_signals() -> None:
    assert age.check_self_sign_up("a@gmail.com", TODAY).detail() == {"source": "none",
                                                                     "band": None}
    teen = age.check_self_sign_up("a@gmail.com", TODAY, date(2010, 1, 1))
    assert teen.is_minor and teen.source == "google_birthday"
    assert age.check_self_sign_up("a@x.k12.ny.us", TODAY).is_minor
    # a known adult birthday wins over a school address (teachers have them too)
    assert not age.check_self_sign_up("t@x.k12.ny.us", TODAY, date(1980, 1, 1)).is_minor
    with pytest.raises(age.TooYoung):
        age.check_self_sign_up("a@gmail.com", TODAY, date(2015, 1, 1))


# ---- the Google client, without the network ---------------------------------------------
def _jwt(claims: dict[str, object]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"e30.{body}.sig"


def test_id_token_claims_are_checked() -> None:
    at = datetime(2026, 11, 6, tzinfo=UTC)
    good = {"iss": "https://accounts.google.com", "aud": "cid", "sub": "1", "email": "a@b.c",
            "exp": int((at + timedelta(minutes=5)).timestamp()), "nonce": "n"}
    assert read_id_token(_jwt(good), "cid", "n", at)["sub"] == "1"
    for bad in ({"iss": "https://evil.example"}, {"aud": "other"}, {"nonce": "x"},
                {"exp": int(at.timestamp())}, {"email": ""}):
        with pytest.raises(GoogleError):
            read_id_token(_jwt({**good, **bad}), "cid", "n", at)
    with pytest.raises(GoogleError):
        read_id_token("not-a-token", "cid", "n", at)


def test_birthday_needs_a_year_and_prefers_the_account_birthday() -> None:
    people = {"birthdays": [
        {"date": {"month": 4, "day": 2}},  # no year: says nothing about age
        {"metadata": {"source": {"type": "PROFILE"}}, "date": {"year": 1999, "month": 1, "day": 1}},
        {"metadata": {"source": {"type": "ACCOUNT"}}, "date": {"year": 2009, "month": 6, "day": 3}},
    ]}
    assert pick_birthday(people) == date(2009, 6, 3)
    assert pick_birthday({"birthdays": [{"date": {"month": 4, "day": 2}}]}) is None
    assert pick_birthday({}) is None


def test_auth_url_uses_pkce_and_only_asks_for_the_birthday_when_switched_on() -> None:
    client = HttpGoogleClient("cid", "secret")
    plain = client.auth_url("st", "no", "verifier", "https://e/auth/google", False)
    assert "code_challenge_method=S256" in plain and "verifier" not in plain
    assert "birthday" not in plain and "secret" not in plain
    assert "user.birthday.read" in client.auth_url("st", "no", "v", "https://e/x", True)
    assert BIRTHDAY_SCOPE.endswith("user.birthday.read")


# ---- Continue with Google through the API -----------------------------------------------
class FakeGoogle:
    """Stands in for Google: `who` is the account that comes back from the next round trip."""

    def __init__(self) -> None:
        self.who = ADULT
        self.nonce = ""

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str,
                 ask_birthday: bool) -> str:
        self.nonce = nonce
        return f"https://google.test/auth?state={state}"

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str,
               ask_birthday: bool) -> GoogleIdentity:
        if code != "good-code" or nonce != self.nonce or not verifier:
            raise GoogleError("bad code")
        return self.who


@pytest.fixture
def google(client: TestClient) -> Iterator[FakeGoogle]:
    fake = FakeGoogle()
    app.dependency_overrides[deps.get_google] = lambda: fake
    yield fake


def google_round_trip(client: TestClient, code: str = "good-code",
                      **start: object) -> tuple[int, dict[str, object]]:
    r = client.post("/api/v1/auth/google/start", json=start)
    assert r.status_code == 200, r.text
    state = str(r.json()["url"]).split("state=")[1]
    done = client.post("/api/v1/auth/google/finish", json={"state": state, "code": code})
    return done.status_code, done.json()


SIGN_UP = {"intent": "sign_up", "account_type": "parent", "accepted_terms": True,
           "is_adult": True}


def test_google_is_hidden_until_configured(client: TestClient) -> None:
    assert client.get("/api/v1/auth/google").json() == {"enabled": False}
    assert client.post("/api/v1/auth/google/start", json={"intent": "sign_in"}).status_code == 404


def test_google_sign_up_creates_a_verified_account_and_records_the_age_check(
    client: TestClient, google: FakeGoogle, session: Session
) -> None:
    assert client.get("/api/v1/auth/google").json() == {"enabled": True}
    code, body = google_round_trip(client, **SIGN_UP)
    assert code == 200, body
    me = client.get("/api/v1/me").json()
    assert me["email"] == "pat@gmail.com" and me["account_type"] == "parent"
    rows = session.execute(text("select kind, detail from identity_consent_records")).all()
    assert {r.kind for r in rows} == {"terms", "privacy"}
    assert rows[0].detail["age_check"] == {"source": "google_birthday", "band": "18+"}
    # no birth date stored anywhere
    dump = session.execute(text("select row_to_json(u)::text from identity_users u")).scalar()
    assert "1990" not in str(dump)


def test_google_learner_sign_up_gets_their_own_profile(
    client: TestClient, google: FakeGoogle
) -> None:
    code, _ = google_round_trip(client, **{**SIGN_UP, "account_type": "learner",
                                           "nickname": "Pat"})
    assert code == 200
    [own] = client.get("/api/v1/me").json()["students"]
    assert own["is_self"] and own["consents"]["guardian_consent"] and own["signs_in_here"]


def test_google_sign_up_refuses_teens_children_and_school_accounts(
    client: TestClient, google: FakeGoogle
) -> None:
    google.who = replace(ADULT, birth_date=date(2010, 1, 1))
    code, body = google_round_trip(client, **SIGN_UP)
    assert code == 422 and body["detail"]["error"] == "ask_a_parent"
    google.who = replace(ADULT, birth_date=date(2016, 1, 1))
    code, body = google_round_trip(client, **SIGN_UP)
    assert code == 422 and "13" in str(body["detail"])
    google.who = replace(ADULT, birth_date=None, hosted_domain="springfield.k12.il.us")
    code, body = google_round_trip(client, **SIGN_UP)
    assert code == 422 and body["detail"]["error"] == "ask_a_parent"
    google.who = replace(ADULT, email_verified=False)
    assert google_round_trip(client, **SIGN_UP)[0] == 422
    assert client.get("/api/v1/me").status_code == 401  # nobody was signed in


def test_google_start_needs_terms_and_the_adult_box_for_sign_up(
    client: TestClient, google: FakeGoogle
) -> None:
    r = client.post("/api/v1/auth/google/start", json={**SIGN_UP, "is_adult": False})
    assert r.status_code == 422


def test_google_state_is_single_use_and_a_bad_code_fails(
    client: TestClient, google: FakeGoogle
) -> None:
    assert google_round_trip(client, code="wrong", **SIGN_UP)[0] == 401
    r = client.post("/api/v1/auth/google/start", json=SIGN_UP)
    state = str(r.json()["url"]).split("state=")[1]
    finish = {"state": state, "code": "good-code"}
    assert client.post("/api/v1/auth/google/finish", json=finish).status_code == 200
    assert client.post("/api/v1/auth/google/finish", json=finish).status_code == 400


def test_google_sign_in_needs_an_account_and_links_an_existing_one(
    client: TestClient, google: FakeGoogle, mail: FakeEmailSender
) -> None:
    code, body = google_round_trip(client, intent="sign_in")
    assert code == 404 and body["detail"]["error"] == "no_account"
    signup(client, mail, email="pat@gmail.com")
    assert google_round_trip(client, intent="sign_in")[0] == 200
    assert client.get("/api/v1/me").json()["email"] == "pat@gmail.com"
    sign_in(client, "pat@gmail.com")  # the password still works too


def test_google_takes_over_an_unverified_account_without_its_password(
    client: TestClient, google: FakeGoogle
) -> None:
    """Someone registered pat@gmail.com without owning it. Google proves Pat does: the stranger's
    password must stop working (account pre-hijacking)."""
    client.post("/api/v1/auth/register", json={"email": "pat@gmail.com", "password": GOOD,
                                               "accepted_terms": True, "is_adult": True})
    assert google_round_trip(client, intent="sign_in")[0] == 200
    r = client.post("/api/v1/auth/login", json={"email": "pat@gmail.com", "password": GOOD})
    assert r.status_code == 401


def test_password_sign_up_with_a_school_email_asks_for_a_parent(client: TestClient) -> None:
    r = client.post("/api/v1/auth/register", json={
        "email": "kid@stu.district.k12.ca.us", "password": GOOD, "accepted_terms": True,
        "is_adult": True})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "ask_a_parent"


# ---- parents add a child by email -------------------------------------------------------
KID = "sam@example.com"


def add_child(client: TestClient, csrf: dict[str, str], **extra: object) -> dict[str, object]:
    body = {"nickname": "Sam", "age_band": "16-17", "email": KID, **extra}
    r = client.post("/api/v1/students", json=body,
                    headers={"Idempotency-Key": "family-access-add", **csrf})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def parent_with_child(client: TestClient, mail: FakeEmailSender, **extra: object
                      ) -> tuple[dict[str, str], dict[str, object]]:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf, **extra)
    assert child["sign_in"] == {"status": "after_consent", "email": KID}
    assert all(m.to != KID for m in mail.sent)  # nothing goes to the child before consent
    consent = link_token(mail)
    assert client.post("/api/v1/students/consent/confirm",
                       json={"token": consent}).status_code == 200
    assert mail.sent[-1].to == KID and "/join?token=" in mail.sent[-1].text
    return csrf, child


def test_birth_date_becomes_a_band_and_is_not_kept(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    born = date.today().replace(year=date.today().year - 14) - timedelta(days=1)
    child = add_child(client, csrf, age_band="18+", birth_date=born.isoformat())
    assert child["age_band"] == "13-15"
    row = session.execute(text("select turns_18_on from identity_student_profiles")).one()
    assert row.turns_18_on == date(born.year + 18, born.month, 1)
    too_young = date.today().replace(year=date.today().year - 12)
    r = client.post("/api/v1/students", json={"nickname": "Tiny", "age_band": "13-15",
                                              "birth_date": too_young.isoformat()},
                    headers={"Idempotency-Key": "family-access-young", **csrf})
    assert r.status_code == 422


def test_child_email_must_not_be_the_parents_own(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    r = client.post("/api/v1/students", json={"nickname": "Sam", "age_band": "16-17",
                                              "email": "G@example.com"},
                    headers={"Idempotency-Key": "family-access-same", **csrf})
    assert r.status_code == 422


def test_child_accepts_with_a_password_and_lands_in_their_own_profile(
    client: TestClient, mail: FakeEmailSender
) -> None:
    _, child = parent_with_child(client, mail)
    invite = link_token(mail)
    with TestClient(app) as kid:
        peek = kid.post("/api/v1/invites/peek", json={"token": invite}).json()
        assert peek == {"nickname": "Sam", "email": KID, "has_account": False}
        weak = kid.post("/api/v1/invites/accept",
                        json={"token": invite, "password": "short", "accepted_terms": True})
        assert weak.status_code == 422  # a weak password does not use up the link
        r = kid.post("/api/v1/invites/accept",
                     json={"token": invite, "password": OTHER_PW, "accepted_terms": True})
        assert r.status_code == 200, r.text
        me = kid.get("/api/v1/me").json()
        assert me["role"] == "student" and me["account_type"] == "learner"
        [mine] = me["students"]
        assert mine["id"] == child["id"] and mine["signs_in_here"] and not mine["managed_by_me"]
        assert "sign_in" not in mine
        again = kid.post("/api/v1/invites/accept",
                         json={"token": invite, "password": OTHER_PW, "accepted_terms": True})
        assert again.status_code == 400
        sign_in(kid, KID, OTHER_PW)
    parent_view = client.get("/api/v1/me").json()["students"][0]
    assert parent_view["sign_in"] == {"status": "active", "email": KID}


OTHER_PW = "a long passphrase for sam"


def test_signed_in_child_cannot_do_the_parents_jobs(
    client: TestClient, mail: FakeEmailSender
) -> None:
    _, child = parent_with_child(client, mail)
    invite = link_token(mail)
    sid = child["id"]
    with TestClient(app) as kid:
        kid.post("/api/v1/invites/accept",
                 json={"token": invite, "password": OTHER_PW, "accepted_terms": True})
        csrf = sign_in(kid, KID, OTHER_PW)
        assert kid.put(f"/api/v1/students/{sid}/consents/ai_tutor", json={"granted": True},
                       headers=csrf).status_code == 404
        assert kid.get(f"/api/v1/students/{sid}/export").status_code == 404
        assert kid.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 404
        assert kid.put(f"/api/v1/students/{sid}/sign-in", json={"email": "x@example.com"},
                       headers=csrf).status_code == 404
        r = kid.post("/api/v1/students", json={"nickname": "Fake", "age_band": "16-17"},
                     headers={"Idempotency-Key": "family-access-kid", **csrf})
        assert r.status_code == 422  # a child cannot add students
        # but studying works: their own skills page is theirs
        assert kid.get(f"/api/v1/students/{sid}/skills").status_code != 404


def test_parent_can_end_the_childs_sign_in(client: TestClient, mail: FakeEmailSender) -> None:
    csrf, child = parent_with_child(client, mail)
    invite = link_token(mail)
    with TestClient(app) as kid:
        kid.post("/api/v1/invites/accept",
                 json={"token": invite, "password": OTHER_PW, "accepted_terms": True})
        assert kid.get("/api/v1/me").status_code == 200
        r = client.delete(f"/api/v1/students/{child['id']}/sign-in", headers=csrf)
        assert r.json()["sign_in"] == {"status": "none", "email": None}
        assert kid.get("/api/v1/me").status_code == 401  # their session is gone


def test_invite_later_and_resend_replaces_the_old_link(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    r = client.post("/api/v1/students", json={"nickname": "Sam", "age_band": "16-17"},
                    headers={"Idempotency-Key": "family-access-later", **csrf})
    sid = r.json()["id"]
    assert r.json()["sign_in"]["status"] == "none"
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    first = client.put(f"/api/v1/students/{sid}/sign-in", json={"email": KID}, headers=csrf)
    assert first.json()["sign_in"] == {"status": "invited", "email": KID}
    old = link_token(mail)
    client.put(f"/api/v1/students/{sid}/sign-in", json={"email": KID}, headers=csrf)
    new = link_token(mail)
    assert old != new
    assert client.post("/api/v1/invites/peek", json={"token": old}).status_code == 400
    assert client.post("/api/v1/invites/peek", json={"token": new}).status_code == 200


def test_child_with_an_existing_account_proves_its_password(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail, email=KID, password=OTHER_PW)  # Sam already has an account
    client.cookies.clear()
    _, child = parent_with_child_existing(client, mail)
    invite = link_token(mail)
    with TestClient(app) as kid:
        assert kid.post("/api/v1/invites/peek", json={"token": invite}).json()["has_account"]
        bad = kid.post("/api/v1/invites/accept", json={"token": invite, "password": GOOD})
        assert bad.status_code == 401
        ok = kid.post("/api/v1/invites/accept", json={"token": invite, "password": OTHER_PW})
        assert ok.status_code == 200
        ids = [s["id"] for s in kid.get("/api/v1/me").json()["students"]]
        assert child["id"] in ids


def parent_with_child_existing(client: TestClient, mail: FakeEmailSender
                               ) -> tuple[dict[str, str], dict[str, object]]:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    return csrf, child


def test_child_accepts_with_google_only_for_the_invited_email(
    client: TestClient, mail: FakeEmailSender, google: FakeGoogle
) -> None:
    _, child = parent_with_child(client, mail)
    invite = link_token(mail)
    with TestClient(app) as kid:
        google.who = GoogleIdentity("g-other", "someone@gmail.com", True)
        code, _ = google_round_trip(kid, intent="accept_invite", token=invite,
                                    accepted_terms=True)
        assert code == 422
        google.who = GoogleIdentity("g-sam", KID, True, None, date(2016, 1, 1))
        code, body = google_round_trip(kid, intent="accept_invite", token=invite,
                                       accepted_terms=True)
        assert code == 422 and "13" in str(body)  # Google says under 13
        google.who = GoogleIdentity("g-sam", KID, True, None, date(2010, 1, 1))
        code, _ = google_round_trip(kid, intent="accept_invite", token=invite,
                                    accepted_terms=True)
        assert code == 200
        [mine] = kid.get("/api/v1/me").json()["students"]
        assert mine["id"] == child["id"]
        kid.cookies.clear()
        # from now on the same Google account just signs in
        assert google_round_trip(kid, intent="sign_in")[0] == 200
