"""The private-server account script: accounts work without email and go through normal checks."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from scripts.create_account import create, new_password, reset_password


def test_generated_passwords_meet_the_policy_and_differ() -> None:
    from app.modules.identity.security import check_password_policy

    seen = {new_password() for _ in range(50)}
    assert len(seen) == 50
    for pw in seen:
        check_password_policy(pw, "tester@example.com")


def test_created_account_can_sign_in_and_has_a_consented_student(
        client: TestClient, session: Session) -> None:
    password = create(session, get_settings(), "Tester@Example.com", "Sam", "16-17")
    session.flush()
    r = client.post("/api/v1/auth/login",
                    json={"email": "tester@example.com", "password": password})
    assert r.status_code == 200, r.text
    me = client.get("/api/v1/me").json()
    assert [s["nickname"] for s in me["students"]] == ["Sam"]
    with pytest.raises(SystemExit):
        create(session, get_settings(), "tester@example.com", "Sam")


def test_reset_password_replaces_the_old_one(client: TestClient, session: Session) -> None:
    old = create(session, get_settings(), "reset@example.com", "Ali", "18+")
    new = reset_password(session, get_settings(), "reset@example.com")
    session.flush()
    assert client.post("/api/v1/auth/login",
                       json={"email": "reset@example.com", "password": old}).status_code == 401
    assert client.post("/api/v1/auth/login",
                       json={"email": "reset@example.com", "password": new}).status_code == 200
    with pytest.raises(SystemExit):
        reset_password(session, get_settings(), "nobody@example.com")
