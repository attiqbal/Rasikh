# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""B5 anonymous surveys for rating criteria 4.2 (pupils' views) and 4.4 (parents' views).
Done when: surveys are off until the authority allows them and the school turns them on;
answers are stored only as counts (no row links a person to an answer, no free text); a second
answer is ignored; results stay hidden below the minimum group and are leaders' only; pupils in
grade 7 or below answer only with a parent's survey consent; erasure removes the "has answered"
marker and keeps the anonymous counts.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.comms import survey as sv
from app.modules.comms import survey_models as sm
from app.modules.comms.ports import SchoolsCommsDirectory
from app.modules.contracts import privacy
from app.modules.schools.models import Pupil
from app.modules.tenancy.scopes import Level
from tests.test_b5_service import _new_parent, _pupil_user
from tests.test_learner_profile_service import World, _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)


def _svc(w: World, db: Session) -> sv.SurveyService:
    return sv.SurveyService(db, SchoolsCommsDirectory(w.schools), w.schools.store)


def _open(w: World, svc: sv.SurveyService, audience: str, key: str) -> sm.Survey:
    return svc.open_survey(w.admin, base.SCHOOL, audience=audience, opens_at=NOW,
                           closes_at=NOW + timedelta(days=14), client_key=key)


def test_surveys_are_off_until_authority_and_school_both_turn_them_on(
        world: World, session: Session) -> None:
    w, svc = world, _svc(world, session)
    with pytest.raises(sv.Refused):
        _open(w, svc, "parents", "s0")
    _set(w, "feedback.surveys", Level.SCHOOL, base.SCHOOL, True)
    assert not svc.enabled(base.SCHOOL)  # the school alone cannot turn them on
    with pytest.raises(sv.Refused):
        _open(w, svc, "parents", "s0")
    _set(w, "feedback.surveys_allowed", Level.NATION, base.NATION, True)
    assert svc.enabled(base.SCHOOL)
    with pytest.raises(sv.NotFound):  # leaders only
        svc.open_survey(w.teacher, base.SCHOOL, audience="parents", opens_at=NOW,
                        closes_at=NOW + timedelta(days=14), client_key="s1")
    with pytest.raises(sv.Refused):  # a survey is short
        svc.open_survey(w.admin, base.SCHOOL, audience="parents", opens_at=NOW,
                        closes_at=NOW + timedelta(days=60), client_key="s2")
    s = _open(w, svc, "parents", "s3")
    assert (s.criterion, s.item_set) == ("4.4", sv.METHOD)
    assert _open(w, svc, "parents", "s3").id == s.id  # idempotent


def test_parent_answers_are_counts_only_and_hidden_below_the_minimum_group(
        world: World, session: Session) -> None:
    w, svc = world, _svc(world, session)
    _set(w, "feedback.surveys_allowed", Level.NATION, base.NATION, True)
    _set(w, "feedback.min_group", Level.NATION, base.NATION, 5)
    _set(w, "feedback.surveys", Level.SCHOOL, base.SCHOOL, True)
    s = _open(w, svc, "parents", "p1")
    todo = svc.for_parent(w.parent, [base.SCHOOL], NOW)
    assert [t["id"] for t in todo] == [str(s.id)]
    assert all("text" not in i for i in todo[0]["items"])  # no free-text question
    with pytest.raises(sv.Refused):
        svc.answer(w.parent, s.id, {"f_informed": 9}, org=base.SCHOOL, audience="parents",
                   now=NOW)
    with pytest.raises(sv.Refused):
        svc.answer(w.parent, s.id, {"comment": 3}, org=base.SCHOOL, audience="parents",
                   now=NOW)
    with pytest.raises(sv.NotFound):  # parents cannot answer the pupils' survey and vice versa
        svc.answer(w.parent, s.id, {"p_listen": 3}, org=base.SCHOOL, audience="pupils",
                   now=NOW)
    assert svc.answer(w.parent, s.id, {"f_informed": 4, "f_home": 2}, org=base.SCHOOL,
                      audience="parents", now=NOW)
    assert not svc.answer(w.parent, s.id, {"f_informed": 1}, org=base.SCHOOL,
                          audience="parents", now=NOW)  # once only
    assert svc.for_parent(w.parent, [base.SCHOOL], NOW) == []
    # Anonymous by construction: no answer table carries a person.
    cols = {c.key for c in inspect(sm.Tally).columns}
    assert not cols & {"respondent_id", "user_id", "pupil_id", "parent_id", "created_at"}
    assert not {c.key for c in inspect(sm.Completion).columns} & {"item", "value", "answers"}
    # Below the minimum group: hidden.
    r = svc.results(w.admin, base.SCHOOL)[0]
    assert (r["answered"], r["items"]) == (1, None)
    assert sv.criterion_views(session, svc.directory, svc.settings_store, base.SCHOOL,
                              "4.4") == []
    for i in range(4):
        p = _new_parent(w, session, w.pupils[1 + i])
        svc.answer(p, s.id, {"f_informed": 3}, org=base.SCHOOL, audience="parents", now=NOW)
    r = svc.results(w.admin, base.SCHOOL)[0]
    informed = next(i for i in r["items"] if i["key"] == "f_informed")
    assert r["answered"] == 5 and informed["counts"] == {"1": 0, "2": 0, "3": 4, "4": 1}
    assert informed["agree_share"] == 1.0
    assert len(sv.criterion_views(session, svc.directory, svc.settings_store, base.SCHOOL,
                                  "4.4")) == 1
    with pytest.raises(sv.NotFound):
        svc.results(w.teacher, base.SCHOOL)  # leaders only
    with pytest.raises(sv.NotFound):  # closed
        svc.answer(w.outsider, s.id, {"f_home": 3}, org=base.SCHOOL, audience="parents",
                   now=NOW + timedelta(days=15))
    # Erasing a parent removes only the "has answered" marker; counts hold no person.
    entry = privacy.entry_for("comms_survey_completions")
    assert entry is not None and entry.erase_fn is not None
    assert entry.erase_fn(session, w.parent) == 1
    assert session.scalar(select(sm.Completion).where(
        sm.Completion.respondent_id == w.parent)) is None
    assert privacy.classification_of("comms_survey_tallies") is not None


def test_pupils_under_13_need_a_parents_survey_consent(world: World, session: Session) -> None:
    w, svc = world, _svc(world, session)
    _set(w, "feedback.surveys_allowed", Level.NATION, base.NATION, True)
    _set(w, "feedback.surveys", Level.SCHOOL, base.SCHOOL, True)
    s = _open(w, svc, "pupils", "u1")
    assert s.criterion == "4.2"
    child = w.pupils[0]  # grade 5, linked to w.parent
    user = _pupil_user(w, session, child)
    pupil = session.get(Pupil, child)
    assert pupil is not None and pupil.grade <= sv.UNDER_13_MAX_GRADE
    assert svc.for_pupil(user, child, base.SCHOOL, pupil.grade, NOW) == []
    with pytest.raises(sv.NotFound):
        svc.set_consent(w.outsider, child, base.SCHOOL, True, NOW)  # not their child
    assert svc.set_consent(w.parent, child, base.SCHOOL, True, NOW) == "give"
    assert [t["id"] for t in svc.for_pupil(user, child, base.SCHOOL, pupil.grade, NOW)] \
        == [str(s.id)]
    assert svc.answer(user, s.id, {"p_listen": 4}, org=base.SCHOOL, audience="pupils", now=NOW)
    assert svc.set_consent(w.parent, child, base.SCHOOL, False,
                           NOW + timedelta(minutes=1)) == "withdraw"
    assert not svc.pupil_may_answer(child, base.SCHOOL, pupil.grade)
    # Older pupils answer without it; the youngest grades are never asked.
    assert svc.pupil_may_answer(uuid.uuid4(), base.SCHOOL, 9)
    assert not svc.pupil_may_answer(uuid.uuid4(), base.SCHOOL, 2)
