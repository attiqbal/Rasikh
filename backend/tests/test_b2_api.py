# ruff: noqa: F811  (fixtures are imported)
"""B2 over HTTP: a teacher adds resources and a lesson, plans it for the class and a pupil reads
the pupil view; a leader records an exemption without a reason; other people get 404."""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.main import app
from app.modules.learning_loop.api import get_clock
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_learner_profile_service import world  # noqa: F401
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
LIB, LES, EX = "/api/v1/library", "/api/v1/lessons", "/api/v1/exemptions"


@pytest.fixture
def clock() -> Iterator[None]:
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    yield
    app.dependency_overrides.pop(get_clock, None)


def test_teacher_to_pupil_over_http(b2: B2, client: TestClient, session: Session,
                                    clock: None) -> None:
    w = b2.w
    h = _staff_login(client, session, w.teacher)
    tags = client.get(f"{LIB}/cross-tags", headers=h).json()
    assert {"numeracy", "ai_engaging", "data_science"} <= {
        c["code"] for g in tags["groups"] for c in g["tags"]}

    folder = client.post(f"{LIB}/schools/{base.SCHOOL}/folders", headers=_idem(h),
                         json={"scope": "class", "class_id": str(base.CLASS),
                               "name": "الكسور"})
    assert folder.status_code == 201, folder.text
    fid = folder.json()["id"]
    up = client.post(f"{LIB}/folders/{fid}/files", headers=_idem(h) | {
        "Content-Type": "application/pdf", "X-File-Name": "worksheet.pdf"},
        params={"title": "ورقة عمل الكسور", "language": "ar", "pupil_visible": "true"},
        content=b"%PDF-1.4 test")
    assert up.status_code == 201, up.text
    rid = up.json()["id"]
    put = client.put(f"{LIB}/resources/{rid}/details", headers=h, json={
        "title": "ورقة عمل الكسور", "language": "ar", "subject": "arabic", "grade_min": 5,
        "grade_max": 5, "standard_ids": [str(w.standards[0])], "cross_tags": ["numeracy"],
        "pupil_visible": True})
    assert put.status_code == 200, put.text
    found = client.get(f"{LIB}/schools/{base.SCHOOL}/resources", headers=h,
                       params={"q": "الكسور", "cross_tag": "numeracy"}).json()
    assert [r["id"] for r in found] == [rid]
    bad = client.put(f"{LIB}/resources/{rid}/details", headers=h, json={
        "title": "x", "language": "ar", "cross_tags": ["leaderboard"]})
    assert bad.status_code == 422

    created = client.post(f"{LES}/schools/{base.SCHOOL}", headers=_idem(h), json={
        "subject": "arabic", "grade": 5, "title": "جمع الكسور", "language": "ar",
        "draft": {"title": "جمع الكسور", "language": "ar",
                  "standard_ids": [str(w.standards[0])], "cross_tags": ["numeracy"],
                  "sections": [
                      {"code": "worked_example", "pupil_text": {"ar": "مثال محلول"}},
                      {"code": "check_everyone", "teacher_notes": {"ar": "سبورات"},
                       "checks": [{"ar": "ما ناتج ١/٢ + ١/٢؟"}]},
                      {"code": "independent_practice", "pupil_text": {"ar": "حل ١-٥"},
                       "resource_ids": [rid]}]}})
    assert created.status_code == 201, created.text
    lid = created.json()["lesson_id"]
    pub = client.post(f"{LES}/{lid}/publish", headers=h)
    assert pub.status_code == 200, pub.text
    plan = client.post(f"{LES}/classes/{base.CLASS}/plans", headers=_idem(h),
                       json={"lesson_id": lid, "planned_for": "2026-09-07"})
    assert plan.status_code == 201, plan.text
    pid = plan.json()["id"]

    p = _pupil_login(client, w, w.pupils[0])
    mine = client.get(f"{LES}/classes/{base.CLASS}/me", headers=p).json()
    assert [m["id"] for m in mine] == [pid]
    view = client.get(f"{LES}/classes/{base.CLASS}/me/{pid}", headers=p)
    assert view.status_code == 200
    text = view.text
    assert "سبورات" not in text and "١/٢" not in text  # no teacher notes, no check answers
    opened = client.get(f"{LES}/classes/{base.CLASS}/me/{pid}/resources/{rid}", headers=p)
    assert opened.status_code == 200 and opened.json()["kind"] == "file"
    # A pupil never reaches staff endpoints.
    assert client.get(f"{LES}/{lid}", headers=p).status_code == 404
    assert client.get(f"{LIB}/resources/{rid}", headers=p).status_code == 404


def test_outsiders_get_404(b2: B2, client: TestClient, session: Session, clock: None) -> None:
    w = b2.w
    h = _staff_login(client, session, w.teacher)
    lid = client.post(f"{LES}/schools/{base.SCHOOL}", headers=_idem(h), json={
        "subject": "arabic", "grade": 5, "title": "درس", "language": "ar"}).json()["lesson_id"]
    o = _staff_login(client, session, w.outsider)
    assert client.get(f"{LES}/{lid}", headers=o).status_code == 404
    assert client.get(f"{LES}/schools/{base.SCHOOL}", headers=o).status_code == 404
    assert client.get(f"{LIB}/schools/{base.SCHOOL}/folders", headers=o).status_code == 404
    assert client.get(f"{EX}/schools/{base.SCHOOL}", headers=o).status_code == 404


def test_exemptions_over_http_have_no_reason(b2: B2, client: TestClient, session: Session,
                                             clock: None) -> None:
    w = b2.w
    h = _staff_login(client, session, b2.leader)
    body = {"subject": "islamic", "academic_year": "2026-2027", "ministry_reference": "EX-1"}
    leaky = client.post(f"{EX}/pupils/{w.pupils[0]}", headers=_idem(h),
                        json=body | {"reason": "x"})
    assert leaky.status_code == 422  # a reason is never accepted
    r = client.post(f"{EX}/pupils/{w.pupils[0]}", headers=_idem(h), json=body)
    assert r.status_code == 201, r.text
    assert "reason" not in r.json()
    listed = client.get(f"{EX}/schools/{base.SCHOOL}", headers=h).json()
    assert [x["id"] for x in listed] == [r.json()["id"]]
    t = _staff_login(client, session, w.teacher)
    assert client.post(f"{EX}/pupils/{w.pupils[1]}", headers=_idem(t),
                       json=body).status_code == 404  # teachers cannot record
    seen = client.get(f"{EX}/classes/{base.CLASS}", headers=t)
    assert seen.status_code == 200 and len(seen.json()) == 1
    assert b2.access_log  # staff views of pupil data are logged
    eid = r.json()["id"]
    assert client.post(f"{EX}/{eid}/withdraw", headers=t).status_code == 404
    h = _staff_login(client, session, b2.leader)
    assert client.post(f"{EX}/{eid}/withdraw", headers=h).json()["status"] == "withdrawn"
