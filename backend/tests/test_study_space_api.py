# ruff: noqa: F811  (fixtures are imported)
"""The study space over HTTP: a teacher builds a notebook from a released lesson and a note and
shares it; a pupil finds it, reads a source and asks a question (AI off by default, so the
closest passages come back); other people get 404."""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.main import app
from app.modules.library.api import get_clock
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_learner_profile_service import world  # noqa: F401
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
LES, ST = "/api/v1/lessons", "/api/v1/study"


@pytest.fixture
def clock() -> Iterator[None]:
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    yield
    app.dependency_overrides.pop(get_clock, None)


def test_teacher_builds_and_pupil_studies(b2: B2, client: TestClient, session: Session,
                                          clock: None) -> None:
    w = b2.w
    h = _staff_login(client, session, w.teacher)
    lid = client.post(f"{LES}/schools/{base.SCHOOL}", headers=_idem(h), json={
        "subject": "science", "grade": 5, "title": "النباتات", "language": "ar",
        "draft": {"title": "النباتات", "language": "ar",
                  "standard_ids": [str(w.standards[0])],
                  "sections": [
                      {"code": "worked_example",
                       "pupil_text": {"ar": "تصنع النباتات غذاءها بوجود ضوء الشمس."}},
                      {"code": "check_everyone", "teacher_notes": {"ar": "سبورات"},
                       "checks": [{"ar": "سؤال التحقق السري"}]},
                      {"code": "independent_practice",
                       "pupil_text": {"ar": "ارسم ورقة نبات."}}]}}).json()["lesson_id"]
    pub = client.post(f"{LES}/{lid}/publish", headers=h)
    assert pub.status_code == 200, pub.text
    plan = client.post(f"{LES}/classes/{base.CLASS}/plans", headers=_idem(h),
                       json={"lesson_id": lid, "planned_for": "2026-09-07"})
    assert plan.status_code == 201, plan.text

    nb = client.post(f"{ST}/classes/{base.CLASS}/notebooks", headers=_idem(h),
                     json={"title": "دفتر النباتات", "language": "ar"})
    assert nb.status_code == 201, nb.text
    nid = nb.json()["id"]
    src = client.post(f"{ST}/notebooks/{nid}/sources", headers=_idem(h),
                      json={"kind": "lesson", "ref_id": lid})
    assert src.status_code == 201, src.text
    note = client.post(f"{ST}/notebooks/{nid}/sources", headers=_idem(h),
                       json={"kind": "note", "title": "ملاحظة", "body": "الأوراق خضراء."})
    assert note.status_code == 201, note.text
    # Study tools need the copilot, which is off by default.
    tool = client.post(f"{ST}/notebooks/{nid}/outputs", headers=_idem(h),
                       json={"kind": "flashcards", "language": "ar"})
    assert tool.status_code == 422 and tool.json()["detail"] == "not_permitted"

    p = _pupil_login(client, w, w.pupils[0])
    assert client.get(f"{ST}/classes/{base.CLASS}/notebooks", headers=p).json() == []
    assert client.get(f"{ST}/notebooks/{nid}", headers=p).status_code == 404
    h = _staff_login(client, session, w.teacher)  # one session per client: sign back in
    assert client.patch(f"{ST}/notebooks/{nid}", headers=h,
                        json={"shared": True}).status_code == 200
    p = _pupil_login(client, w, w.pupils[0])
    listed = client.get(f"{ST}/classes/{base.CLASS}/notebooks", headers=p).json()
    assert [n["id"] for n in listed] == [nid] and listed[0]["sources"] == 2
    view = client.get(f"{ST}/notebooks/{nid}", headers=p, params={"lang": "ar"}).json()
    assert view["can_edit"] is False and view["ai"]["available"] is False
    read = client.get(f"{ST}/notebooks/{nid}/sources/{src.json()['id']}", headers=p)
    assert read.status_code == 200
    assert "سبورات" not in read.text and "السري" not in read.text  # pupil text only
    ans = client.post(f"{ST}/notebooks/{nid}/ask", headers=_idem(p),
                      json={"question": "كيف تصنع النباتات غذاءها؟", "language": "ar"})
    assert ans.status_code == 200, ans.text
    body = ans.json()
    assert body["outcome"] == "refused" and body["question"] is None
    assert "ضوء الشمس" in body["closest"][0]["text"]
    found = client.get(f"{ST}/notebooks/{nid}/find", headers=p, params={"q": "خضراء"}).json()
    assert found and found[0]["source_title"] == "ملاحظة"
    # A pupil never edits; an outsider never sees the notebook.
    assert client.patch(f"{ST}/notebooks/{nid}", headers=p,
                        json={"shared": False}).status_code == 404
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{ST}/notebooks/{nid}", headers=o).status_code == 404
    assert client.get(f"{ST}/classes/{base.CLASS}/notebooks", headers=o).status_code == 404
