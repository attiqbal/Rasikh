"""Rasikh WS1: the account's interface language, and the language each item is written in."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.question_bank import importer
from app.modules.question_bank.models import QuestionVersion
from app.modules.question_bank.service import public_view
from tests.test_accounts import sign_in, signup


def test_locale_is_unset_until_chosen_then_saved_on_the_account(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    assert client.get("/api/v1/me").json()["locale"] is None  # the school default applies
    assert client.cookies.get("rasikh_locale") is None

    r = client.put("/api/v1/me/locale", json={"locale": "ar"}, headers=csrf)
    assert r.status_code == 200 and r.json() == {"locale": "ar"}
    assert client.cookies.get("rasikh_locale") == "ar"
    assert client.get("/api/v1/me").json()["locale"] == "ar"
    # Idempotent: the same request again changes nothing (invariant 6).
    again = client.put("/api/v1/me/locale", json={"locale": "ar"}, headers=csrf)
    assert again.status_code == 200 and again.json() == {"locale": "ar"}


def test_the_saved_locale_follows_the_person_to_a_new_sign_in(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    client.put("/api/v1/me/locale", json={"locale": "ar"}, headers=csrf)
    client.cookies.clear()
    r = client.post("/api/v1/auth/login",
                    json={"email": "g@example.com", "password": "correct horse battery staple"})
    assert r.json()["user"]["locale"] == "ar"
    assert client.cookies.get("rasikh_locale") == "ar"


def test_only_english_and_arabic_are_accepted(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    assert client.put("/api/v1/me/locale", json={"locale": "fr"}, headers=csrf).status_code == 422


def test_setting_the_locale_needs_a_signed_in_account(client: TestClient) -> None:
    assert client.put("/api/v1/me/locale", json={"locale": "ar"}).status_code in (401, 403)


def _item(**extra: Any) -> dict[str, Any]:
    return {"question_id": "RS-AR-TEST-0001", "version": 1, "section": "reading_writing",
            "domain": "Craft and Structure", "skill_id": "CAS", "provenance": "test",
            "answer_type": "multiple_choice", "difficulty_initial": 3, "status": "draft",
            "stem": "ما معنى كلمة «راسخ»؟", "options": [{"id": "A", "text": "ثابت"}],
            "correct_answer": "A", **extra}


def test_an_items_language_is_shown_and_frozen_with_its_version(session: Session) -> None:
    importer.import_items(session, [_item(lang="ar")])
    qv = session.query(QuestionVersion).filter_by(question_id="RS-AR-TEST-0001").one()
    assert qv.content["lang"] == "ar"
    view = public_view(qv)
    assert view["lang"] == "ar" and "correct_answer" not in view


def test_an_unknown_item_language_is_refused(session: Session) -> None:
    with pytest.raises(ValueError, match="lang"):
        importer.import_items(session, [_item(lang="fr")])
