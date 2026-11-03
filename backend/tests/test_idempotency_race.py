"""Two copies of the same request at the same moment run the action once (invariant 6)."""

import threading
import uuid
from typing import Any

from sqlalchemy import delete
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.idempotency import run_once
from app.core.models import IdempotencyKey
from app.modules.identity.models import User


def test_concurrent_duplicates_run_the_action_once(engine: Engine) -> None:
    with Session(engine) as setup:
        user = User(email=f"race-{uuid.uuid4().hex[:8]}@example.com", role="guardian")
        setup.add(user)
        setup.commit()
        user_id = user.id

    calls: list[int] = []
    first_running = threading.Event()
    release_first = threading.Event()
    results: list[tuple[int, dict[str, Any]]] = []
    errors: list[BaseException] = []

    def action() -> tuple[int, dict[str, Any]]:
        calls.append(1)
        if len(calls) == 1:
            first_running.set()
            release_first.wait(5)  # hold the first transaction open while the second arrives
        return 201, {"made": len(calls)}

    def request() -> None:
        try:
            with Session(engine) as db:
                results.append(run_once(db, user_id, "same-key", "POST", "/x", {"a": 1}, action))
                db.commit()
        except BaseException as exc:  # noqa: BLE001 - surfaced by the asserts below
            errors.append(exc)

    first = threading.Thread(target=request)
    first.start()
    assert first_running.wait(5)
    second = threading.Thread(target=request)
    second.start()
    second.join(0.5)
    assert second.is_alive(), "the duplicate should wait for the first request to finish"
    release_first.set()
    first.join(5)
    second.join(5)

    try:
        assert errors == []
        assert len(calls) == 1
        assert results == [(201, {"made": 1}), (201, {"made": 1})]
    finally:
        with Session(engine) as cleanup:
            cleanup.execute(delete(IdempotencyKey).where(IdempotencyKey.user_id == user_id))
            cleanup.execute(delete(User).where(User.id == user_id))
            cleanup.commit()


def test_a_failed_action_releases_the_key(session: Session) -> None:
    """A request that fails can be retried with the same key and a corrected body."""
    user = User(email=f"retry-{uuid.uuid4().hex[:8]}@example.com", role="guardian")
    session.add(user)
    session.flush()

    def fails() -> tuple[int, dict[str, Any]]:
        raise ValueError("invalid input")

    try:
        run_once(session, user.id, "k", "POST", "/x", {"a": 1}, fails)
    except ValueError:
        pass
    assert session.get(IdempotencyKey, (user.id, "k")) is None
    assert run_once(session, user.id, "k", "POST", "/x", {"a": 2},
                    lambda: (201, {"ok": True})) == (201, {"ok": True})
