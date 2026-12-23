"""Readiness over HTTP (WS6): who may call each endpoint, names for staff only, tracks and
interests, and that parents see nothing until the education authority allows it. Also the staff
reads of a pupil's focus and Arabic track, and the public AI register's wording."""

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.modules.copilot import features
from app.modules.learning_loop.api import get_clock
from tests import test_readiness_service as ws6
from tests.test_learning_loop_api import _pupil_login, _staff_login
from tests.test_readiness_service import World, world  # noqa: F401

R, L = "/api/v1/readiness", "/api/v1/loop"


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr("app.modules.readiness.api.SqlStandardsScope", ws6.MathsScope)
    app.dependency_overrides[get_clock] = lambda: (lambda: ws6.NOW + timedelta(minutes=1))
    yield
    app.dependency_overrides.pop(get_clock, None)


def test_the_teacher_sees_names_tracks_and_what_the_class_needs(
        client: TestClient, session: Session, world: World) -> None:  # noqa: F811
    w = world
    ws6._scientific(w)
    h = _staff_login(client, session, w.teacher)
    view = client.get(f"{R}/classes/{ws6.G12}").json()
    names = [p["name"] for p in view["pupils"]]
    assert all(names) and names == sorted(names)  # name order: never by how anyone is doing
    top = view["class_focus"][0]
    assert view["labels"][top["standard_id"]]["code"] == top["code"]
    r = client.put(f"{R}/classes/{ws6.G12}/pupils/{w.pupils[0]}/track", headers=h,
                   json={"track": "humanities", "reason": "The family changed its mind"})
    assert r.json() == {"track": "humanities"}
    tracks = {t["pupil_id"]: t["track"] for t in
              client.get(f"{R}/classes/{ws6.G12}/tracks").json()}
    assert tracks[str(w.pupils[0])] == "humanities" and tracks[str(w.pupils[1])] == "scientific"
    assert client.get(f"{R}/classes/{ws6.G8}/tracks").status_code in (404, 422)
    _staff_login(client, session, w.outsider)
    for path in ("", "/tracks"):
        assert client.get(f"{R}/classes/{ws6.G12}{path}").status_code == 404


def test_a_pupil_reads_their_own_and_a_parent_only_when_allowed(
        client: TestClient, session: Session, world: World) -> None:  # noqa: F811
    w = world
    ws6._scientific(w)
    h = _pupil_login(client, w, w.pupils[1])
    r = client.put(f"{R}/classes/{ws6.G12}/mine/interests", headers=h,
                   json={"pathway_ids": ["computing"]})
    assert r.status_code == 200, r.text
    mine = client.get(f"{R}/classes/{ws6.G12}/mine").json()
    assert [i["pathway"]["id"] for i in mine["interests"]] == ["computing"]
    steps = [s for x in mine["subjects"] for s in x["next_steps"]]
    assert steps and all(s["standard_id"] in mine["labels"] for s in steps)
    assert client.get(f"{R}/classes/{ws6.G12}").status_code == 404  # staff only
    assert client.get(f"{R}/classes/{ws6.G12}/mine/stem").status_code == 200
    _staff_login(client, session, w.parent)
    assert client.get(f"{R}/children/{w.pupils[0]}/classes/{ws6.G12}").status_code == 404


def test_staff_read_a_pupils_focus_and_arabic_track(
        client: TestClient, session: Session, world: World) -> None:  # noqa: F811
    w = world
    h = _staff_login(client, session, w.teacher)
    at = f"{L}/classes/{ws6.G12}/pupils/{w.pupils[0]}"
    assert client.get(f"{at}/focus?subject=maths").json() == []
    std = str(w.std[ws6.SCI[0]])
    client.put(f"{at}/focus", headers=h, json={"standard_ids": [std], "subject": "maths"})
    assert [f["standard_id"] for f in client.get(f"{at}/focus?subject=maths").json()] == [std]
    assert client.get(f"{at}/track").json() == {
        "offered": "both", "track": None, "reason": None, "set_at": None}
    client.put(f"{at}/track", headers=h, json={"track": "additional", "reason": "New arrival"})
    assert client.get(f"{at}/track").json()["track"] == "additional"
    _staff_login(client, session, w.outsider)
    assert client.get(f"{at}/focus?subject=maths").status_code == 404
    assert client.get(f"{at}/track").status_code == 404


def test_every_ai_feature_is_explained_in_both_languages() -> None:
    root = Path(__file__).resolve().parents[2] / "web" / "messages"
    for lang in ("en", "ar"):
        said = json.loads((root / f"{lang}.json").read_text(encoding="utf-8"))["aiUse"]["feature"]
        for f in features.public_register():
            first, *rest = str(f["key"]).split("_")
            words = said[first + "".join(x.capitalize() for x in rest)]
            assert set(words) == {"name", "what", "who", "sent", "control"} and all(words.values())
