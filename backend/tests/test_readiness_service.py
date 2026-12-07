"""WS6 readiness against the database, on top of the WS4 learning loop and WS2 standards, with
in-memory stand-ins for WS3's directory and the settings store (as WS4 and WS9 tests do).

Done when: a Grade 12 scientific-track class gets per-subject guidance from supervised checks
only, with next steps; every result is stored with its method version, once per evidence; no
pupil sees another's data; parents see guidance only when the school allows it; unconfirmed
entry bars reach staff only; nothing is a score or a prediction; every pupil sees every pathway.
Items and standards are generated placeholders.
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.learning_loop.ports import StandardsItems
from app.modules.learning_loop.service import Forbidden, LearningLoopService, Refused
from app.modules.learning_loop.windows import WindowKind
from app.modules.readiness.method import ScopeStandard
from app.modules.readiness.models import Review, StreamChange
from app.modules.readiness.ports import SqlStandardsScope
from app.modules.readiness.service import ReadinessService
from app.modules.schools.service import SchoolClass
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import (
    NATION,
    OTHER_SCHOOL,
    SCHOOL,
    FakeDirectory,
    FakeStore,
    _item,
    _user,
)

T0 = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)  # a Sunday, 09:00 in Doha
NOW = T0 + timedelta(days=2)
G12, G9, G8 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
PUPILS = 6
FW = "test-ws6-maths"


def _std(code: str, grade: int, stream: str | None) -> dict[str, Any]:
    return {"code": code, "grade": grade, "band": "10-12", "strand": 1, "number": 1,
            "stream": stream, "text_en": f"Placeholder {code}", "competencies": [],
            "outcomes": []}


FRAMEWORK = {
    "provenance": "placeholder",
    "framework": {"code": FW, "subject": "maths", "language": "en", "title_ar": "إطار تجريبي",
                  "title_en": "WS6 test maths", "version": "0"},
    "domains": [{"code": "algebra", "name_en": "Algebra"}],
    "strands": [{"band": "10-12", "number": 1, "domain": "algebra", "name_en": "Strand"}],
    "competencies": [],
    "standards": [
        _std("T6.G11S.01", 11, "scientific"), _std("T6.G11S.02", 11, "scientific"),
        _std("T6.G12S.01", 12, "scientific"), _std("T6.G12S.02", 12, "scientific"),
        _std("T6.G12S.03", 12, "scientific"), _std("T6.G12C.01", 12, None),
        _std("T6.G12L.01", 12, "literary"), _std("T6.G12L.02", 12, "literary"),
        _std("T6.G09.01", 9, None), _std("T6.G09.02", 9, None),
    ],
    "prerequisites": [],
}


class MathsScope(SqlStandardsScope):
    """The maths setting names the official framework; tests read a placeholder one."""

    def in_scope(self, framework_code: str, grade: int, stream: str | None
                 ) -> Sequence[ScopeStandard]:
        return super().in_scope(FW if framework_code.startswith("qa-maths") else framework_code,
                                grade, stream)


@dataclass
class World:
    loop: LearningLoopService
    svc: ReadinessService
    dirs: FakeDirectory
    store: FakeStore
    authority: uuid.UUID
    teacher: uuid.UUID
    outsider: uuid.UUID
    parent: uuid.UUID
    pupils: list[uuid.UUID]
    young: list[uuid.UUID]
    std: dict[str, uuid.UUID]
    pool: dict[uuid.UUID, list[uuid.UUID]]


@pytest.fixture
def world(session: Session) -> World:
    authority, teacher, outsider, parent = (_user(session, t) for t in ("a", "t", "o", "p"))
    pupils = [_user(session, f"p{i}") for i in range(PUPILS)]
    young = [_user(session, f"y{i}") for i in range(2)]
    import_data(session, FRAMEWORK, "ws6-test")
    std = dict(session.execute(select(sm.Standard.code, sm.Standard.id).join(
        sm.Framework, sm.Framework.id == sm.Standard.framework_id)
        .where(sm.Framework.code == FW)).all())
    standards = SqlStandardsService(session)
    pool = {sid: [_item(session, f"{code} {j}") for j in range(6)]
            for code, sid in std.items()}
    for sid, qs in pool.items():
        for q in qs:
            standards.link_item(q, [sid])
    dirs = FakeDirectory()
    dirs.klasses[G12] = SchoolClass(G12, SCHOOL, "12 Sci", 12)
    dirs.klasses[G9] = SchoolClass(G9, SCHOOL, "9A", 9)
    dirs.klasses[G8] = SchoolClass(G8, SCHOOL, "8A", 8)
    dirs.rosters[G12] = pupils
    dirs.rosters[G9] = young
    dirs.rosters[G8] = young
    dirs.memberships[authority] = [Membership(authority, NATION, Role.AUTHORITY_ADMIN,
                                              Level.NATION, NATION)]
    dirs.memberships[teacher] = [Membership(teacher, SCHOOL, Role.TEACHER, Level.SCHOOL, SCHOOL)]
    dirs.memberships[outsider] = [Membership(outsider, OTHER_SCHOOL, Role.TEACHER, Level.SCHOOL,
                                             OTHER_SCHOOL)]
    dirs.parents.add((parent, pupils[0]))
    store = FakeStore()
    loop = LearningLoopService(session, dirs, store, StandardsItems(standards))
    svc = ReadinessService(session, dirs, store, loop, MathsScope(standards))
    return World(loop, svc, dirs, store, authority, teacher, outsider, parent, pupils, young,
                 std, pool)


def _check(w: World, key: str, class_id: uuid.UUID, grade: int, codes: Sequence[str],
           right: dict[uuid.UUID, set[str]], at: datetime = T0) -> None:
    """A supervised school check on `codes`; each pupil answers right on the standards named."""
    pool = {w.std[c]: w.pool[w.std[c]] for c in codes}
    w.loop.build_forms(f"ws6-{key}", "maths", grade, None, pool, {}, 3, Provenance.PLACEHOLDER)
    win = w.loop.create_window(
        w.authority, level=Level.NATION, scope_id=NATION, kind=WindowKind.CHECK_IN,
        subject="maths", grade=grade, opens_at=at, closes_at=at + timedelta(days=14),
        supervised=True, locked=True, form_set_key=f"ws6-{key}", client_key=key)
    a = w.loop.assign_check(w.teacher, class_id, win.id, opens_at=None, closes_at=None,
                            client_key=key, now=at)
    code_of = {q: c for c in codes for q in w.pool[w.std[c]]}
    for p, good in right.items():
        now = at + timedelta(hours=1)
        s = w.loop.start(p, a.id, now)
        for it in s.items:
            q = uuid.UUID(it["q"])
            w.loop.answer(p, s.id, q, "A" if code_of[q] in good else "C", revision=1,
                          now=now + timedelta(minutes=1), time_ms=30_000)
        w.loop.submit(p, s.id, now + timedelta(minutes=20))


SCI = ["T6.G11S.01", "T6.G11S.02", "T6.G12S.01", "T6.G12S.02"]


def _scientific(w: World) -> None:
    for p in w.pupils:
        w.svc.record_stream(w.teacher, G12, p, "scientific", "Family's choice at enrolment",
                            T0 - timedelta(days=30))
    right = {p: set(SCI) for p in w.pupils}
    right[w.pupils[1]] = {SCI[0], SCI[1], SCI[2]}  # one standard still being worked on
    right[w.pupils[2]] = set()  # everything still being worked on
    _check(w, "g12", G12, 12, SCI, right)


def _keys(o: Any) -> set[str]:
    if isinstance(o, dict):
        return set(o) | {k for v in o.values() for k in _keys(v)}
    if isinstance(o, list):
        return {k for v in o for k in _keys(v)}
    return set()


def test_a_grade_12_scientific_class_gets_guidance_from_supervised_checks(
        world: World, session: Session) -> None:
    w = world
    _scientific(w)
    view = w.svc.pupil_view(w.pupils[0], G12, NOW)
    maths = next(s for s in view["subjects"] if s["subject"] == "maths")
    # Grades 11 and 12 of the scientific track plus the common standard; never literary ones.
    codes = {s["code"] for s in maths["standards"]}
    assert codes == {*SCI, "T6.G12S.03", "T6.G12C.01"}
    assert maths["counts"] == {"secure": 4, "working_towards": 0, "too_few_answers": 0,
                               "not_checked": 2}
    assert maths["guidance"] == "secure_so_far" and maths["grades"] == [11, 12]
    assert [s["why"] for s in maths["next_steps"]] == ["plan_a_check", "plan_a_check"]
    assert view["track"] == "scientific" and view["no_track_note"] is None
    assert view["evidence"] == "supervised_checks_only" and view["placeholder_note"]
    assert view["note_en"].endswith("not a prediction of your certificate result.")
    one = next(s for s in w.svc.pupil_view(w.pupils[1], G12, NOW)["subjects"]
               if s["subject"] == "maths")
    assert one["guidance"] == "mostly_secure"
    assert one["next_steps"][0] == {"standard_id": str(w.std["T6.G12S.02"]),
                                    "code": "T6.G12S.02", "grade": 12, "why": "working_towards"}
    two = next(s for s in w.svc.pupil_view(w.pupils[2], G12, NOW)["subjects"]
               if s["subject"] == "maths")
    assert two["guidance"] == "needs_support"
    # Stored with the method version, once per distinct evidence.
    stored = list(session.scalars(select(Review).where(Review.pupil_id == w.pupils[0])))
    assert len(stored) == 1 and stored[0].method_version == "readiness-v1"
    assert stored[0].profile_keys in (["placeholder-8-v1"],)
    assert len(stored[0].evidence_key) == 64
    w.svc.pupil_view(w.pupils[0], G12, NOW + timedelta(hours=1))
    assert session.scalar(select(func.count()).select_from(Review)
                          .where(Review.pupil_id == w.pupils[0])) == 1


def test_practice_never_counts(world: World) -> None:
    w = world
    w.svc.record_stream(w.teacher, G12, w.pupils[0], "scientific", "Family's choice", T0)
    pa = w.loop.assign_practice(w.teacher, G12, [w.std[SCI[0]]], opens_at=T0,
                                closes_at=T0 + timedelta(days=3), client_key="pr", now=T0)
    s = w.loop.start(w.pupils[0], pa.id, T0 + timedelta(hours=1))
    for it in s.items:
        w.loop.answer(w.pupils[0], s.id, uuid.UUID(it["q"]), "A", revision=1,
                      now=T0 + timedelta(hours=1, minutes=1), time_ms=30_000)
    w.loop.submit(w.pupils[0], s.id, T0 + timedelta(hours=1, minutes=10))
    maths = next(x for x in w.svc.pupil_view(w.pupils[0], G12, NOW)["subjects"]
                 if x["subject"] == "maths")
    assert maths["counts"]["secure"] == 0 and maths["guidance"] == "not_enough_evidence"


def test_nothing_is_a_score_a_prediction_or_a_rank(world: World) -> None:
    w = world
    _scientific(w)
    w.svc.set_interests(w.pupils[0], G12, ["medicine-health"], NOW)
    for view in (w.svc.pupil_view(w.pupils[0], G12, NOW), w.svc.class_view(w.teacher, G12, NOW)):
        keys = _keys(view)
        for word in ("score", "percent", "predict", "estimate", "rank", "probab", "chance"):
            assert not any(word in k for k in keys), word
    # Bars sit in the catalogue beside the guidance; the subject guidance carries no bar.
    view = w.svc.pupil_view(w.pupils[0], G12, NOW)
    interest = view["interests"][0]
    assert interest["pathway"]["entry_bars"][:1] == ["qu-medicine"]
    assert all("min_school_average" not in s for s in interest["subjects"])
    assert {s["subject"] for s in interest["subjects"]} >= {"maths"}


def test_who_sees_what(world: World) -> None:
    w = world
    _scientific(w)
    me = w.pupils[3]
    blob = json.dumps(w.svc.pupil_view(me, G12, NOW))
    assert all(str(p) not in blob for p in w.pupils if p != me)
    with pytest.raises(Forbidden):
        w.svc.pupil_view(w.young[0], G12, NOW)  # not a pupil in this class
    with pytest.raises(Forbidden):
        w.svc.class_view(me, G12, NOW)
    with pytest.raises(Forbidden):
        w.svc.class_view(w.outsider, G12, NOW)
    with pytest.raises(Forbidden):  # parents: off by default
        w.svc.parent_view(w.parent, w.pupils[0], G12, NOW)
    w.store.values[("readiness.parents_see", Level.SCHOOL)] = True
    assert w.svc.parent_view(w.parent, w.pupils[0], G12, NOW)["audience"] == "parent"
    with pytest.raises(Forbidden):
        w.svc.parent_view(w.parent, me, G12, NOW)  # not this parent's child


def test_unconfirmed_entry_bars_reach_staff_only(world: World) -> None:
    w = world
    _scientific(w)
    pupil = w.svc.pupil_view(w.pupils[0], G12, NOW)["catalogue"]
    staff = w.svc.class_view(w.teacher, G12, NOW)["catalogue"]
    assert "qu-maths-placement" not in {b["id"] for b in pupil["entry_bars"]}
    assert "qu-maths-placement" in {b["id"] for b in staff["entry_bars"]}
    w.store.values[("readiness.show_entry_bars", Level.SCHOOL)] = False
    assert w.svc.pupil_view(w.pupils[0], G12, NOW)["catalogue"]["entry_bars"] == []


def test_the_class_view_lists_pupils_by_id_and_what_the_class_needs(world: World) -> None:
    w = world
    _scientific(w)
    view = w.svc.class_view(w.teacher, G12, NOW)
    assert [p["pupil_id"] for p in view["pupils"]] == sorted(str(p) for p in w.pupils)
    top = view["class_focus"][0]
    assert top == {"subject": "maths", "code": "T6.G12S.02", "pupils_working_towards": 2}
    assert view["no_track_recorded"] == []


def test_without_a_track_only_common_standards_are_covered(world: World) -> None:
    w = world
    view = w.svc.pupil_view(w.pupils[0], G12, NOW)
    maths = next(s for s in view["subjects"] if s["subject"] == "maths")
    assert {s["code"] for s in maths["standards"]} == {"T6.G12C.01"}
    assert view["track"] is None and view["no_track_note"]


def test_tracks_are_recorded_by_staff_append_only_and_idempotently(
        world: World, session: Session) -> None:
    w = world
    p = w.pupils[0]
    with pytest.raises(Forbidden):
        w.svc.record_stream(p, G12, p, "scientific", "I chose it myself", T0)
    with pytest.raises(Refused):
        w.svc.record_stream(w.teacher, G9, w.young[0], "scientific", "Too early", T0)
    with pytest.raises(Refused):
        w.svc.record_stream(w.teacher, G12, p, "vocational", "Not a track", T0)
    w.svc.record_stream(w.teacher, G12, p, "literary", "Family's choice", T0)
    w.svc.record_stream(w.teacher, G12, p, "literary", "Family's choice", T0)
    w.svc.record_stream(w.teacher, G12, p, "scientific", "Changed after Grade 10 review",
                        T0 + timedelta(days=1))
    rows = list(session.scalars(select(StreamChange).where(StreamChange.pupil_id == p)))
    assert len(rows) == 2 and w.svc.current_stream(SCHOOL, p) == "scientific"


def test_interests_are_the_pupils_own_and_replace_idempotently(world: World) -> None:
    w = world
    p = w.pupils[0]
    assert w.svc.set_interests(p, G12, ["computing", "engineering"], NOW) == [
        "computing", "engineering"]
    assert w.svc.set_interests(p, G12, ["computing", "engineering"], NOW) == [
        "computing", "engineering"]
    assert w.svc.set_interests(p, G12, ["sciences"], NOW) == ["sciences"]
    view = w.svc.pupil_view(p, G12, NOW)
    assert [i["pathway"]["id"] for i in view["interests"]] == ["sciences"]
    with pytest.raises(Refused):
        w.svc.set_interests(p, G12, ["astrology"], NOW)
    with pytest.raises(Refused):
        w.svc.set_interests(p, G12, ["computing", "engineering", "sciences", "education",
                                     "law-humanities", "medicine-health"], NOW)
    with pytest.raises(Forbidden):
        w.svc.set_interests(w.young[0], G12, ["sciences"], NOW)


def test_settings_switch_readiness_off_or_move_its_start(world: World) -> None:
    w = world
    with pytest.raises(Refused):
        w.svc.pupil_view(w.young[0], G9, NOW)  # grade 9 is before readiness starts
    w.store.values[("readiness.from_grade", Level.SCHOOL)] = 12
    w.dirs.klasses[G12] = SchoolClass(G12, SCHOOL, "11 Sci", 11)
    with pytest.raises(Refused):
        w.svc.pupil_view(w.pupils[0], G12, NOW)
    w.store.values.pop(("readiness.from_grade", Level.SCHOOL))
    w.store.values[("readiness.enabled", Level.SCHOOL)] = False
    with pytest.raises(Refused):
        w.svc.class_view(w.teacher, G12, NOW)


def test_stem_awareness_shows_every_pupil_the_same_pathways(world: World) -> None:
    w = world
    a, b = w.young
    _check(w, "g9", G9, 9, ["T6.G09.01", "T6.G09.02"],
           {a: {"T6.G09.01", "T6.G09.02"}, b: set()})
    va, vb = w.svc.stem_view(a, G9, NOW), w.svc.stem_view(b, G9, NOW)
    assert va["pathways"] == vb["pathways"] and va["bridges"] == vb["bridges"]
    assert {p["id"] for p in va["pathways"]} == {"engineering", "computing", "medicine-health",
                                                 "sciences"}
    assert any("humanities" in br["from_tracks"] for br in va["bridges"])
    ma = next(s for s in va["secured_so_far"] if s["subject"] == "maths")
    mb = next(s for s in vb["secured_so_far"] if s["subject"] == "maths")
    assert (ma["secured"], mb["secured"], ma["standards_in_grade"]) == (2, 0, 2)
    for word in ("recommend", "suited", "predict", "rank"):
        assert word not in json.dumps(vb).lower(), word
    with pytest.raises(Refused):
        w.svc.stem_view(a, G8, NOW)  # before readiness.stem_awareness_from_grade
    w.store.values[("readiness.stem_awareness_from_grade", Level.SCHOOL)] = 8
    assert w.svc.stem_view(a, G8, NOW)["grade"] == 8
