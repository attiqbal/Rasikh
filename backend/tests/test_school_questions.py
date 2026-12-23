# ruff: noqa: F811  (fixtures are imported from the learning loop tests)
"""Questions a school writes: written, checked by a second person, practised by its pupils only,
kept apart for checks, imported from a spreadsheet, and built into a check pupils can sit."""

import uuid
from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

import tests.test_learning_loop_service as base
from app.modules.interop import qti
from app.modules.question_bank.models import QuestionVersion
from app.modules.school_questions import content as qc
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_learning_loop_api import _idem, _pupil_login, _staff_login, at  # noqa: F401
from tests.test_learning_loop_service import T0, World, _set, _user, world  # noqa: F401

Q = "/api/v1/questions"
LOOP = "/api/v1/loop"


def _here() -> str:
    return f"{Q}/school/{base.SCHOOL}"


def _std(session: Session, n: int = 1) -> str:
    fw = SqlStandardsService(session).framework("test-loop-placeholder")
    assert fw is not None
    s = SqlStandardsService(session).standard(fw.id, f"TL.G05.01.0{n}")
    assert s is not None
    return str(s.id)


def _body(std: str, **over: Any) -> dict[str, Any]:
    return {"stem": "ما جمع كلمة كتاب؟", "options": ["كتب", "كاتب", "مكتبة"], "answers": ["a"],
            "language": "ar", "level": "easy", "standard_ids": [std], **over}


def _colleague(w: World, session: Session) -> uuid.UUID:
    u = _user(session)
    w.schools.grant_staff(w.schools.actor(session.get_one(base.User, w.admin)), base.SCHOOL,
                          u.email, Role.TEACHER)
    return u.id


def test_a_question_reaches_pupils_only_after_a_second_person_checks_it(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    other = _colleague(w, session)
    t = _staff_login(client, session, w.teacher)
    key = _idem(t)
    r = client.post(_here(), headers=key, json=_body(std))
    assert r.status_code == 201, r.text
    qid = r.json()["id"]
    assert r.json()["status"] == "draft" and r.json()["answers"] == ["A"]
    assert client.post(_here(), headers=key, json=_body(std)).json()["id"] == qid  # idempotent
    svc = SqlStandardsService(session)
    before = len(svc.items_for_standard(uuid.UUID(std), scopes=[base.SCHOOL]))

    r = client.post(f"{Q}/items/{qid}/submit", headers=t)
    assert r.json()["status"] == "in_review" and not r.json()["can_review"]
    r = client.post(f"{Q}/reviews", headers=t, json={"ids": [qid], "accept": True})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "own_question"

    o = _staff_login(client, session, other)
    r = client.post(f"{Q}/reviews", headers=o, json={"ids": [qid], "accept": False})
    assert r.json()["detail"]["error"] == "say_why"
    client.post(f"{Q}/reviews", headers=o,
                json={"ids": [qid], "accept": False, "note": "أضف خيارًا رابعًا"})
    mine = client.get(_here(), headers=o).json()["questions"][0]
    assert mine["status"] == "draft" and mine["note"] == "أضف خيارًا رابعًا"
    r = client.put(f"{Q}/items/{qid}", headers=o, json=_body(std))
    assert r.json()["detail"]["error"] == "not_yours"

    t = _staff_login(client, session, w.teacher)
    client.put(f"{Q}/items/{qid}", headers=t,
               json=_body(std, options=["كتب", "كاتب", "مكتبة", "مكتب"]))
    client.post(f"{Q}/items/{qid}/submit", headers=t)
    o = _staff_login(client, session, other)
    ok = client.post(f"{Q}/reviews", headers=o, json={"ids": [qid], "accept": True})
    assert ok.json() == {"changed": 1}
    assert client.post(f"{Q}/reviews", headers=o,
                       json={"ids": [qid], "accept": True}).json() == {"changed": 0}
    sid = uuid.UUID(std)
    assert len(svc.items_for_standard(sid, scopes=[base.SCHOOL])) == before + 1
    # Never another school's, and never where no school is named.
    assert len(svc.items_for_standard(sid, scopes=[base.OTHER_SCHOOL])) == before
    assert len(svc.items_for_standard(sid)) == before


def test_a_published_question_is_replaced_never_changed(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    _set(w, "questions.second_check", Level.SCHOOL, base.SCHOOL, False)
    t = _staff_login(client, session, w.teacher)
    qid = client.post(_here(), headers=_idem(t), json=_body(std)).json()["id"]
    assert client.post(f"{Q}/items/{qid}/submit", headers=t).json()["status"] == "published"
    r = client.put(f"{Q}/items/{qid}", headers=t, json=_body(std, use="check"))
    assert r.json()["detail"]["error"] == "fixed_use"
    r = client.put(f"{Q}/items/{qid}", headers=t, json=_body(std, stem="ما جمع قلم؟"))
    assert (r.json()["version"], r.json()["status"], r.json()["live"]) == (2, "draft", True)
    client.post(f"{Q}/items/{qid}/submit", headers=t)
    rows = {v.version: v.status for v in session.scalars(select(QuestionVersion).where(
        QuestionVersion.question_id == qid))}
    assert rows == {1: "retired", 2: "published"}
    assert client.delete(f"{Q}/items/{qid}", headers=t).status_code == 204
    assert client.delete(f"{Q}/items/{qid}", headers=t).status_code == 204
    assert client.get(f"{Q}/items/{qid}", headers=t).json()["status"] == "retired"


def test_strangers_and_pupils_see_no_questions(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    t = _staff_login(client, session, w.teacher)
    qid = client.post(_here(), headers=_idem(t), json=_body(std)).json()["id"]
    for sign_in in (lambda: _staff_login(client, session, w.outsider),
                    lambda: _pupil_login(client, w, w.pupils[0])):
        h = sign_in()
        assert client.get(_here(), headers=h).status_code == 404
        assert client.get(f"{Q}/items/{qid}", headers=h).status_code == 404
        assert client.post(_here(), headers=_idem(h), json=_body(std)).status_code == 404
        assert client.get(f"{_here()}/checks", headers=h).status_code == 404


def test_the_authority_writes_for_every_school_below(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    _set(w, "questions.second_check", Level.NATION, base.NATION, False)
    a = _staff_login(client, session, w.authority)
    there = f"{Q}/nation/{base.NATION}"
    r = client.post(there, headers=_idem(a), json=_body(std))
    assert r.status_code == 201, r.text
    client.post(f"{Q}/items/{r.json()['id']}/submit", headers=a)
    t = _staff_login(client, session, w.teacher)
    seen = client.get(_here(), headers=t).json()["questions"]
    assert [(q["from_above"], q["can_change"]) for q in seen] == [(True, False)]
    assert client.get(there, headers=t).status_code == 404


def test_a_spreadsheet_brings_questions_in_and_says_which_rows_failed(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    t = _staff_login(client, session, world.teacher)
    file = ("standard,question,a,b,c,answer,level,use\n"
            "TL.G05.01.01,What is the plural of book?,books,bookes,,A,easy,practice\n"
            "TL.G05.01.02,٧ × ٨ = ؟,,,,٥٦,medium,check\n"
            "NO.SUCH.CODE,Anything?,x,y,,B,easy,practice\n"
            "TL.G05.01.01,Two right?,x,y,,A|B,easy,practice\n").encode()
    url = f"{_here()}/import?filename=q.csv"
    r = client.post(url, headers=t, content=file)
    assert r.status_code == 200, r.text
    assert r.json()["added"] == 2
    assert [(e["line"], e["code"]) for e in r.json()["errors"]] == [
        (4, "unknown_standard"), (5, "one_right")]
    assert client.post(url, headers=t, content=file).json()["added"] == 0
    rows = client.get(_here(), headers=t).json()
    assert rows["waiting"] == 2
    assert {tuple(q["answers"]) for q in rows["questions"]} == {("A",), ("56",)}
    bad = client.post(url, headers=t, content=b"a,b\n1,2\n")
    assert bad.json()["detail"]["error"] == "columns"


def test_the_template_can_be_read_back() -> None:
    parsed = qc.read_csv(qc.template())
    assert not parsed.errors and [r.draft.use for r in parsed.rows] == ["practice", "check"]
    assert parsed.rows[0].draft.hints and parsed.rows[1].draft.answer_type == "numeric_entry"
    windows = "standard;question;a;b;answer\nX;ما العاصمة؟;الدوحة;الريان;A\n".encode("cp1256")
    assert qc.read_csv(windows).rows[0].draft.options == ("الدوحة", "الريان")


def test_a_leader_builds_a_check_that_pupils_sit(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, stds = world, [_std(session, 1), _std(session, 2)]
    _set(w, "questions.second_check", Level.SCHOOL, base.SCHOOL, False)
    t = _staff_login(client, session, w.teacher)
    dates = {"opens_at": (T0 + timedelta(hours=1)).isoformat(),
             "closes_at": (T0 + timedelta(days=3)).isoformat()}
    ask = {"standard_ids": stds, "per_standard": 1, **dates}
    r = client.post(f"{_here()}/checks", headers=_idem(t), json=ask)
    assert r.json()["detail"]["error"] == "leaders_only"

    def add(std: str, n: int) -> None:
        qid = client.post(_here(), headers=_idem(t), json=_body(
            std, stem=f"كم يساوي {n}+1؟", options=[], answers=[str(n + 1), f"{n + 1}.0"],
            use="check")).json()["id"]
        client.post(f"{Q}/items/{qid}/submit", headers=t)

    add(stds[0], 1)
    a = _staff_login(client, session, w.admin)
    r = client.post(f"{_here()}/checks", headers=_idem(a), json=ask)
    d = r.json()["detail"]
    assert d["error"] == "too_few" and [(s["have"], s["need"]) for s in d["standards"]] == [
        (1, 2), (0, 2)]
    t = _staff_login(client, session, w.teacher)
    for std, n in ((stds[0], 2), (stds[1], 3), (stds[1], 4)):
        add(std, n)
    counts = client.get(f"{Q}/classes/{base.CLASS}/standards?subject=arabic", headers=t).json()
    assert [c["check"] for c in counts][:2] == [2, 2]

    a = _staff_login(client, session, w.admin)
    key = _idem(a)
    r = client.post(f"{_here()}/checks", headers=key, json=ask)
    assert r.status_code == 201, r.text
    assert (r.json()["questions"], r.json()["standards"], r.json()["grade"]) == (2, 2, 5)
    assert client.post(f"{_here()}/checks", headers=key, json=ask).json()["id"] == r.json()["id"]
    win = r.json()["id"]
    assert [c["id"] for c in client.get(f"{_here()}/checks", headers=a).json()] == [win]

    t = _staff_login(client, session, w.teacher)
    set_ = client.post(f"{LOOP}/classes/{base.CLASS}/checks", headers=_idem(t),
                       json={"window_id": win})
    assert set_.status_code == 201, set_.text
    p = _pupil_login(client, w, w.pupils[0])
    s = client.post(f"{LOOP}/assignments/{set_.json()['id']}/sittings", headers=_idem(p))
    assert s.status_code == 201, s.text
    view = client.get(f"{LOOP}/sittings/{s.json()['id']}", headers=p).json()
    q = view["questions"][0]
    assert q["answer_type"] == "numeric_entry" and "correct_answer" not in str(view)
    url = f"{LOOP}/sittings/{s.json()['id']}/answers/{q['question_version_id']}"
    assert client.put(url, headers=p, json={"answer": "9", "revision": 1}).status_code == 200
    # Reopened, the check shows what the pupil gave and where to go on from.
    again = client.get(f"{LOOP}/sittings/{s.json()['id']}", headers=p).json()["questions"][0]
    assert (again["answered"], again["answer"], again["revision"]) == (True, "9", 1)


def test_a_check_can_be_dropped_before_it_opens_and_repeated_after(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    _set(w, "questions.second_check", Level.SCHOOL, base.SCHOOL, False)
    a = _staff_login(client, session, w.admin)
    for n in range(2):
        qid = client.post(_here(), headers=_idem(a), json=_body(
            std, stem=f"سؤال {n}", use="check")).json()["id"]
        client.post(f"{Q}/items/{qid}/submit", headers=a)
    dates = {"opens_at": (T0 + timedelta(days=1)).isoformat(),
             "closes_at": (T0 + timedelta(days=3)).isoformat()}
    first = client.post(f"{_here()}/checks", headers=_idem(a),
                        json={"standard_ids": [std], "per_standard": 1, **dates}).json()
    r = client.post(f"{_here()}/checks", headers=_idem(a), json={"kind": "recheck", **dates})
    assert r.json()["detail"]["error"] == "repeat_of"
    second = client.post(f"{_here()}/checks", headers=_idem(a),
                         json={"kind": "recheck", "repeat_of": first["id"], **dates})
    assert second.status_code == 201, second.text
    assert second.json()["kind"] == "recheck" and second.json()["questions"] == 1
    gone = f"{_here()}/checks/{second.json()['id']}"
    assert client.delete(gone, headers=a).status_code == 204
    at[0] = timedelta(days=2)
    r = client.delete(f"{_here()}/checks/{first['id']}", headers=a)
    assert r.status_code == 422  # it has opened


def test_practice_without_questions_says_so(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session, 3)
    for vid in SqlStandardsService(session).items_for_standard(uuid.UUID(std)):
        session.get_one(QuestionVersion, vid).status = "retired"
    session.flush()
    t = _staff_login(client, session, w.teacher)
    r = client.post(f"{LOOP}/classes/{base.CLASS}/practice", headers=_idem(t), json={
        "standard_ids": [std], "opens_at": T0.isoformat(),
        "closes_at": (T0 + timedelta(days=2)).isoformat()})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "no_questions"


def test_a_school_takes_its_questions_out_and_they_read_back(
        world: World, client: TestClient, session: Session, at: list[timedelta]) -> None:
    w, std = world, _std(session)
    _set(w, "questions.second_check", Level.SCHOOL, base.SCHOOL, False)
    t = _staff_login(client, session, w.teacher)
    for body in (_body(std, passage="قرأ علي كتابًا."),
                 _body(std, use="check", stem="كم حرفًا في قلم؟", options=[], answers=["3"])):
        qid = client.post(_here(), headers=_idem(t), json=body).json()["id"]
        client.post(f"{Q}/items/{qid}/submit", headers=t)
    url = f"{_here()}/export"
    [item] = qti.read("q.zip", client.get(url, headers=t).content).items
    assert "قرأ علي كتابًا." in item.stem and "ما جمع كلمة كتاب؟" in item.stem
    assert item.standard_codes == ("TL.G05.01.01",)
    a = _staff_login(client, session, w.admin)  # leaders also get questions kept for checks
    assert len(qti.read("q.zip", client.get(url, headers=a).content).items) == 2
    o = _staff_login(client, session, w.outsider)
    assert client.get(url, headers=o).status_code == 404
