# ruff: noqa: F811  (the `world` and `b3` fixtures are imported from the WS9 and B3 tests)
"""Early warning on real signals (item 25): B3 handed-in work, the learning loop's check-in bands
and practice days, and the class pulse's live answers, on the WS9 test world.

Done when: missed work counts only published hand-in work due in the window; check-in bands
are read per sitting with band 1 the most secure, so a pupil whose results fall is flagged
(ew-v2); practice days come from practice only; and the pulse sees practice answers as they
are marked.
"""

import uuid
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.early_warning import rules
from app.modules.early_warning.service import EarlyWarningService
from app.modules.early_warning.sources import LearningSignals, LoopAnswers, sitting_bands
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.tenancy.scopes import Level
from tests.test_b3_service import B3, NOW, _hand_in, _homework, b3  # noqa: F401
from tests.test_learner_profile_service import _check, _practise, _set, world  # noqa: F401


def test_work_record_counts_hand_in_work_due_in_the_window(b3: B3) -> None:
    w = b3.w
    days = [NOW + timedelta(days=d, hours=1) for d in (1, 2, 3)]
    ids = [_homework(b3, f"ew-{i}", due_at=d) for i, d in enumerate(days)]
    marked_in_class = b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="Oral",
                                    instructions="Read aloud.", standard_ids=w.standards[:1],
                                    opens_at=NOW, due_at=days[0], estimated_minutes=10,
                                    client_key="ew-oral", response_types=[])
    b3.asg.publish(w.teacher, marked_in_class.id, NOW)
    for a in ids:
        _hand_in(b3, w.pupils[0], a)
    _hand_in(b3, w.pupils[1], ids[0])
    rec = b3.asg.work_record(base.CLASS, NOW, NOW + timedelta(days=10))
    assert rec[w.pupils[0]] == (3, 0)
    assert rec[w.pupils[1]] == (3, 2)
    assert rec[w.pupils[2]] == (3, 3)
    assert b3.asg.work_record(base.CLASS, NOW + timedelta(days=5), NOW + timedelta(days=10)
                              )[w.pupils[2]] == (0, 0)


def test_missed_work_raises_an_explained_flag(b3: B3, session: Session) -> None:
    w = b3.w
    days = [NOW + timedelta(days=d, hours=1) for d in (1, 2, 3)]
    ids = [_homework(b3, f"ew2-{i}", due_at=d) for i, d in enumerate(days)]
    for p in w.pupils[1:]:
        for a in ids:
            _hand_in(b3, p, a)
    d = SchoolsProfileDirectory(w.schools)
    signals = LearningSignals(d, b3.asg, w.loop)
    at = NOW + timedelta(days=5)
    mine = {s.pupil_id: s for s in signals.signals(base.CLASS, at)}
    assert (mine[w.pupils[0]].tasks_due_14d, mine[w.pupils[0]].tasks_missed_14d) == (3, 3)
    assert (mine[w.pupils[1]].tasks_due_14d, mine[w.pupils[1]].tasks_missed_14d) == (3, 0)
    _set(w, "early_warning.enabled", Level.SCHOOL, base.SCHOOL, True)
    svc = EarlyWarningService(session, d, w.schools.store, signals)
    flags = svc.run(w.teacher, base.CLASS, at)
    assert [f["pupil_id"] for f in flags] == [str(w.pupils[0])]
    assert flags[0]["rules_version"] == "ew-v2"
    assert flags[0]["reasons"][0] == {"code": "missed_work", "missed": 3, "due": 3, "days": 14}


class Row:
    def __init__(self, pupil: uuid.UUID, sitting: uuid.UUID, at: datetime, band: int | None,
                 low_n: bool = False) -> None:
        self.pupil_id, self.sitting_id, self.ended_at = pupil, sitting, at
        self.band, self.low_n = band, low_n


def test_a_sitting_band_is_the_middle_of_its_standards() -> None:
    p, s1, s2, s3, s4 = (uuid.uuid4() for _ in range(5))
    t = NOW
    rows = [Row(p, s1, t, 1), Row(p, s1, t, 2), Row(p, s1, t, 5, low_n=True),
            Row(p, s2, t + timedelta(days=7), 3), Row(p, s2, t + timedelta(days=7), 2),
            Row(p, s3, t + timedelta(days=14), 4), Row(p, s3, t + timedelta(days=14), None),
            Row(p, s4, t - timedelta(days=7), 1)]
    # Last three sittings, oldest first; s1's low-n standard is left out.
    assert sitting_bands(rows) == {p: (1, 2, 4)}
    sig = rules.PupilSignals(p, 0, 0, sitting_bands(rows)[p], 3)
    assert rules.reasons(sig)[0]["code"] == "falling_checkins"


def test_check_in_bands_and_practice_days_come_from_the_loop(b3: B3) -> None:
    w = b3.w
    _check(w, "ew-a", base.T0, [6] * base.PUPILS)
    _check(w, "ew-b", base.T1, [0] + [6] * (base.PUPILS - 1))
    at = base.T1 + timedelta(days=2)
    _practise(w, w.pupils[1], w.standards[3], "rrw", at - timedelta(days=1))
    signals = LearningSignals(SchoolsProfileDirectory(w.schools), b3.asg, w.loop)
    mine = {s.pupil_id: s for s in signals.signals(base.CLASS, at)}
    first, second = mine[w.pupils[0]].checkin_bands
    assert second > first  # all wrong on the second check: a less secure band
    assert mine[w.pupils[1]].practice_days_28d == 1
    assert mine[w.pupils[0]].practice_days_28d == 0  # checks are not practice


def test_the_pulse_reads_practice_answers_as_they_are_marked(b3: B3) -> None:
    w = b3.w
    at = base.T1
    _practise(w, w.pupils[0], w.standards[3], "rw", at)
    feed = LoopAnswers(w.loop)
    srcs = feed.sources(base.CLASS, at - timedelta(days=1))
    assert srcs and srcs[0]["kind"] == "practice"
    got = feed.answers(base.CLASS, uuid.UUID(srcs[0]["id"]), at - timedelta(hours=1))
    assert [(a.pupil_id, a.order, a.correct) for a in got] == [
        (w.pupils[0], 1, True), (w.pupils[0], 2, False)]
    assert feed.answers(base.CLASS, uuid.uuid4(), at - timedelta(hours=1)) == []


def test_the_app_binds_real_signals_and_serves_the_screens(client: TestClient) -> None:
    from app.modules.early_warning import sources

    assert sources._signals and sources._answers and sources._sources
    cls = uuid.uuid4()
    for path in (f"/api/v1/early-warning/classes/{cls}/status",
                 f"/api/v1/early-warning/classes/{cls}/pulse-sources",
                 f"/api/v1/ai/classes/{cls}/jobs"):
        assert client.get(path).status_code == 401  # served, and only to a signed-in person
