"""The national view over HTTP with real schools: a ministry's own account collects the periods its
schools closed. The rules are covered in test_national_service.py with an in-memory directory;
this file proves the schools module really feeds them."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.tenancy.scopes import Level
from tests import test_reports_service as ws5
from tests.test_learning_loop_api import _staff_login
from tests.test_reports_service import World, world  # noqa: F401

N = "/api/v1/national"


def test_a_ministry_collects_the_periods_its_schools_closed(
        world: World, client: TestClient, session: Session) -> None:  # noqa: F811
    w = world
    ws5._semester(w, ws5.S1, "s1")
    ws5._maths_check(w, session, ws5.S1)
    w.rep.take_period(w.leader, ws5.SCHOOL, school_year=2026, period_seq=1,
                      client_key="close-1", now=ws5.AFTER_S1)
    sa = w.schools.actor(ws5._user(session, "staff2", role="admin"))
    other = w.schools.create_authority(sa, level=Level.NATION, kind="nation", name="Elsewhere")
    stranger = ws5._user(session, "stranger")
    w.schools.grant_authority_admin(sa, stranger.email, other.id)

    def body(subject: str) -> dict[str, object]:
        return {"nation_id": str(ws5.NATION), "subject": subject, "school_year": 2026,
                "period_seq": 1, "client_key": f"collect-1-{subject}"}

    h = _staff_login(client, session, w.authority)
    made = {s: client.post(f"{N}/releases", headers=h, json=body(s)) for s in
            ("arabic", "maths", "science")}
    assert {s: r.status_code for s, r in made.items()} == \
        {"arabic": 201, "maths": 201, "science": 409}
    again = client.post(f"{N}/releases", headers=h, json=body("maths"))
    assert again.json()["id"] == made["maths"].json()["id"]  # invariant 6
    listed = client.get(f"{N}/releases", headers=h).json()["releases"]
    assert {r["subject"] for r in listed} == {"arabic", "maths"}
    view = client.get(f"{N}/releases/{made['maths'].json()['id']}", headers=h)
    assert view.status_code == 200 and view.json()["release"]["schools_included"] == 1

    # The nation's own settings apply, the school sees a benchmark, and nobody else sees any.
    w.schools.store.write("national.min_pupils", Level.NATION, ws5.NATION, 30, locked=False,
                          actor_id=w.authority)
    r = client.post(f"{N}/releases", headers=h, json=body("arabic") | {"client_key": "again-01"})
    assert client.get(f"{N}/releases/{r.json()['id']}", headers=h).json()["release"][
        "settings"]["national.min_pupils"] == 30
    leader = _staff_login(client, session, w.leader)
    q = "subject=maths&school_year=2026&period_seq=1"
    assert client.get(f"{N}/benchmark/{ws5.SCHOOL}?{q}", headers=leader).status_code == 200
    assert client.post(f"{N}/releases", headers=leader, json=body("arabic")).status_code == 403
    out = _staff_login(client, session, stranger.id)
    assert client.get(f"{N}/releases", headers=out).json()["releases"] == []
    assert client.get(f"{N}/releases/{uuid.UUID(r.json()['id'])}", headers=out).status_code == 404
