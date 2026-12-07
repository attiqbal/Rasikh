# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""WS12 thinking skills over HTTP: a pupil signs in through WS3, plans and reviews, and sees their
own thinking page; a teacher plans a routine; other pupils and other schools get 404."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.main import app
from app.modules.learning_loop.api import get_clock
from tests.test_learner_profile_service import World, world  # noqa: F401
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login

API = "/api/v1/thinking"
NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)


@pytest.fixture
def clock() -> Iterator[None]:
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    yield
    app.dependency_overrides.pop(get_clock, None)


def test_pupil_and_teacher_flows_over_http(world: World, client: TestClient,  # noqa: F811
                                           session: Session, clock: None) -> None:
    w = world
    h = _pupil_login(client, w, w.pupils[0])  # type: ignore[arg-type]
    me = client.get(f"{API}/classes/{base.CLASS}/me", headers=h)
    assert me.status_code == 200, me.text
    assert me.json()["prompts"]["offer_plan"] is True
    assert me.json()["recall"]["due"] == []
    r = client.post(f"{API}/classes/{base.CLASS}/me/plans", headers=_idem(h),
                    json={"goal": "explain_steps", "strategy": "explain_to_myself"})
    assert r.status_code == 201, r.text
    plan_id = r.json()["id"]
    r = client.post(f"{API}/classes/{base.CLASS}/me/plans/{plan_id}/review", headers=_idem(h),
                    json={"outcome": "partly", "next": "new_strategy"})
    assert r.status_code == 201, r.text
    r = client.post(f"{API}/classes/{base.CLASS}/me/plans", headers=_idem(h),
                    json={"goal": "explain_steps", "strategy": "explain_to_myself",
                          "note": "typed"})
    assert r.status_code == 422  # grade 5: tapped choices only
    assert client.get(f"{API}/classes/{base.CLASS}/reflections", headers=h).status_code == 404
    assert client.get(f"{API}/framework?grade=5", headers=h).json()["band"] == "4-6"

    h2 = _pupil_login(client, w, w.pupils[1])  # type: ignore[arg-type]
    r = client.post(f"{API}/classes/{base.CLASS}/me/plans/{plan_id}/review", headers=_idem(h2),
                    json={"outcome": "worked"})
    assert r.status_code == 404  # someone else's plan
    assert client.get(f"{API}/classes/{base.CLASS}/me/reflections", headers=h2).json() == []

    t = _staff_login(client, session, w.teacher)
    view = client.get(f"{API}/classes/{base.CLASS}/reflections", headers=t).json()
    assert view["strategy_outcomes"] == {"explain_to_myself": {"partly": 1}}
    assert {c["code"] for c in view["choices"]["strategies"]} >= {"explain_to_myself"}
    r = client.post(f"{API}/classes/{base.CLASS}/routines", headers=_idem(t),
                    json={"routine": "logic_puzzle", "planned_for": "2026-09-09"})
    assert r.status_code == 201, r.text
    r = client.post(f"{API}/classes/{base.CLASS}/routines/{r.json()['id']}/close", headers=t,
                    json={"status": "done"})
    assert r.status_code == 200 and r.json()["status"] == "done"
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{API}/classes/{base.CLASS}/routines", headers=o).status_code == 404
    assert client.get(f"{API}/classes/{uuid.uuid4()}/routines", headers=t).status_code == 404
