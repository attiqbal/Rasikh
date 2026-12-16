"""B3 pure rules: mark-v1 rubric checks and points, load-v1 homework rules, retrieval-v1 choice."""

import uuid
from datetime import UTC, date, datetime

import pytest

from app.modules.assignments import marking, workload
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY
from app.modules.retrieval import method

S1, S2, S3 = (uuid.UUID(int=i) for i in (1, 2, 3))

CRITERIA = [
    {"code": "ideas", "ar": "الأفكار", "standard_id": str(S1),
     "levels": [{"points": 0, "en": "Not yet"}, {"points": 2, "en": "Some"},
                {"points": 4, "en": "Clear"}]},
    {"code": "spelling", "en": "Spelling", "standard_id": str(S2),
     "levels": [{"points": 0, "ar": "لم يتحقق بعد"}, {"points": 1, "ar": "متحقق"}]},
    {"code": "effort", "en": "Presentation",
     "levels": [{"points": 0, "en": "No"}, {"points": 1, "en": "Yes"}]},
]


def test_rubric_points_are_added_by_code_per_criterion_and_standard() -> None:
    crit = marking.check_criteria(CRITERIA, {S1, S2})
    assert marking.max_points(crit) == 6
    m = marking.mark_with_rubric(crit, {"ideas": 2, "spelling": 1, "effort": 1})
    assert (m.points, m.max_points) == (4, 6)
    assert m.by_standard == {str(S1): [2, 4], str(S2): [1, 1]}
    assert m.method_version == "mark-v1"
    with pytest.raises(marking.RubricError):  # a level that does not exist
        marking.mark_with_rubric(crit, {"ideas": 3, "spelling": 1, "effort": 1})
    with pytest.raises(marking.RubricError):  # every criterion needs a level
        marking.mark_with_rubric(crit, {"ideas": 2, "spelling": 1})


@pytest.mark.parametrize("bad", [
    [],  # no criteria
    [{**CRITERIA[0], "levels": [{"points": 0, "en": "x"}]}],  # one level
    [{**CRITERIA[0], "levels": [{"points": 2, "en": "x"}, {"points": 1, "en": "y"}]}],  # falling
    [{**CRITERIA[0], "levels": [{"points": 0}, {"points": 1, "en": "y"}]}],  # no text
    [CRITERIA[0], CRITERIA[0]],  # duplicate code
    [{**CRITERIA[0], "code": "Bad Code"}],
])
def test_rubric_checks_refuse_bad_shapes(bad: list[dict[str, object]]) -> None:
    with pytest.raises(marking.RubricError):
        marking.check_criteria(bad, {S1, S2})


def test_rubric_refuses_unknown_standards() -> None:
    with pytest.raises(marking.RubricError):
        marking.check_criteria(CRITERIA, {S1})


def test_points_without_rubric() -> None:
    assert marking.mark_with_points(7, 10).points == 7
    assert marking.mark_with_points(None, None).points is None
    for bad in (11, -1):
        with pytest.raises(marking.RubricError):
            marking.mark_with_points(bad, 10)
    with pytest.raises(marking.RubricError):
        marking.mark_with_points(3, None)


def test_quiet_hours_are_school_local() -> None:
    # 17:00 UTC is 20:00 in Doha: quiet. 15:59 UTC is 18:59: fine. 03:30 UTC is 06:30: quiet.
    assert workload.in_quiet_hours(datetime(2026, 9, 7, 17, 0, tzinfo=UTC), 20, 7)
    assert not workload.in_quiet_hours(datetime(2026, 9, 7, 15, 59, tzinfo=UTC), 20, 7)
    assert workload.in_quiet_hours(datetime(2026, 9, 7, 3, 30, tzinfo=UTC), 20, 7)


def test_homework_cap_adds_up_across_classes_on_the_due_day() -> None:
    p, q = uuid.uuid4(), uuid.uuid4()
    day = date(2026, 9, 8)
    existing = [workload.DueHomework(p, day, 40), workload.DueHomework(q, day, 10),
                workload.DueHomework(p, date(2026, 9, 9), 60)]
    assert workload.over_cap(existing, [p, q], day, 30, 60) == {p: 70}
    assert workload.over_cap(existing, [p, q], date(2026, 9, 10), 30, 60) == {}


def _t(sid: uuid.UUID, d: date, subject: str = "arabic") -> method.Taught:
    return method.Taught(sid, subject, d, "assignment")


def test_retrieval_picks_one_two_four_and_eight_week_gaps_weakest_first() -> None:
    start = date(2026, 10, 4)  # a Sunday
    taught = [_t(S1, date(2026, 9, 28)),  # 1 week ago
              _t(S2, date(2026, 9, 6)),  # 4 weeks ago
              _t(S3, date(2026, 9, 14)),  # 3 weeks ago: not a gap, left out
              _t(S2, date(2026, 9, 1), "maths")]  # in no window
    picks = method.choose(taught, start, 4, {S2: 0.5}, lambda s: True)
    assert [(p.standard_id, p.weeks_ago) for p in picks["arabic"]] == [(S2, 4), (S1, 1)]
    assert "maths" not in picks
    # Standards without practice items are left out; size caps the set.
    assert method.choose(taught, start, 4, {}, lambda s: s != S2)["arabic"][0].standard_id == S1
    assert len(method.choose(taught, start, 1, {}, lambda s: True)["arabic"]) == 1


def test_retrieval_week_starts_on_sunday_in_doha() -> None:
    # Saturday 22:30 UTC is Sunday 01:30 in Doha.
    assert method.week_start(datetime(2026, 10, 3, 22, 30, tzinfo=UTC)) == date(2026, 10, 4)
    assert method.week_start(datetime(2026, 10, 8, 9, 0, tzinfo=UTC)) == date(2026, 10, 4)


def test_b3_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    d = {s.key: s for s in REGISTRY if s.owner == "B3"}
    assert d["assignments.homework_over_limit"].default == "block"
    assert d["assignments.points_after_next_steps"].default is True
    assert d["retrieval.auto_publish"].default is False
    assert d["gradebook.mastery_bar_percent"].minimum == 50
    assert not any("rank" in k or "leaderboard" in k for k in d)
