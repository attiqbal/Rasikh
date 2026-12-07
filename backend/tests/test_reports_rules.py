"""WS5 pure rules: gains with the regression adjustment, snapshot selection, the rating map, and
CSV safety. No database."""

import random
import uuid
from datetime import UTC, datetime

import pytest

from app.modules.learning_loop.readout import CheckSitting, StandardRow
from app.modules.reports import aggregate, domains, exports, gains


def test_regression_adjustment_removes_the_bounce_of_pupils_picked_for_a_low_score() -> None:
    """Pupils with no real change: those who scored low the first time score higher the second
    time by luck alone. The raw gain of that group is positive; the adjusted gain is near zero."""
    rng = random.Random(7)  # noqa: S311 (a seeded simulation, not security)
    std = uuid.uuid4()
    before, after = [], []
    for _ in range(400):
        p = uuid.uuid4()
        true = rng.uniform(0.3, 0.9)
        n = 8
        k1 = sum(rng.random() < true for _ in range(n))
        k2 = sum(rng.random() < true for _ in range(n))
        before.append(gains.PupilResult(p, std, n, k1, k1 / n < 0.45))
        after.append(gains.PupilResult(p, std, n, k2, False))
    g = gains.gain(before, after)
    low = {r.pupil_id for r in before if r.below_minimum}
    raw = sum(a.correct / a.n - b.correct / b.n for a, b in zip(after, before, strict=True)
              if b.pupil_id in low) / len(low)
    assert raw > 0.08  # the bounce
    assert g.below_adjusted_gain is not None and abs(g.below_adjusted_gain) < 0.05
    assert g.mean_gain is not None and abs(g.mean_gain) < 0.03
    assert g.reliability is not None and 0 < g.reliability < 1


def test_gain_needs_enough_matched_pupils_on_common_standards() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    pupils = [uuid.uuid4() for _ in range(10)]
    before = [gains.PupilResult(p, a, 4, 2, False) for p in pupils]
    after = [gains.PupilResult(p, b, 4, 3, False) for p in pupils]  # different standard
    g = gains.gain(before, after)
    assert g.mean_gain is None and g.common_standards == 0 and g.note


def _sitting(pupil: uuid.UUID, cls: uuid.UUID, *, tier: str = "national_check",
             status: str = "submitted", flagged: bool = False, kind: str = "diagnostic",
             start: int = 0) -> CheckSitting:
    return CheckSitting(uuid.uuid4(), pupil, cls, uuid.uuid4(), kind, tier, status, True, True,
                        datetime(2026, 9, 6, 6, start, tzinfo=UTC), None,
                        {"implausible_changes": flagged, "rapid_guesses": 1}, "official",
                        "p", (1000, 3000))


def _row(s: CheckSitting, std: uuid.UUID, *, reportable: bool = True,
         prov: str = "official") -> StandardRow:
    return StandardRow(s.sitting_id, s.pupil_id, std, s.tier, reportable, 3, 2, 0, 2 / 3, 0.2,
                       0.9, 5, 2, 7, False, False, "attainment-v1", "p", prov, "fp")


def test_snapshot_selection_counts_what_it_leaves_out() -> None:
    cls = uuid.uuid4()
    pupils = [uuid.uuid4() for _ in range(7)]
    std = uuid.uuid4()
    info = {cls: aggregate.ClassInfo(cls, 5, tuple(pupils[:6]))}
    first = _sitting(pupils[0], cls, start=0)
    sittings = [
        first, _sitting(pupils[0], cls, start=5),  # retake
        _sitting(pupils[1], cls, tier="practice"),  # unsupervised
        _sitting(pupils[2], cls, status="in_progress"),
        _sitting(pupils[3], cls, flagged=True),
        _sitting(pupils[4], cls),  # excluded below
        _sitting(pupils[6], cls),  # not on the roster any more
        _sitting(pupils[5], cls, tier="school_check"),
        _sitting(pupils[5], cls, kind="recheck"),  # re-checks are not period attainment
    ]
    rows = [_row(s, std) for s in sittings if s.tier != "practice"]
    rows.append(_row(sittings[7], uuid.uuid4(), prov="placeholder"))
    sel = aggregate.select_rows(info, sittings, rows, {sittings[5].sitting_id: "other"}, {},
                                lambda _: True, preview=False)
    it = sel.integrity[cls].as_dict()
    assert (it["retakes"], it["unsupervised_sittings"], it["not_finished"],
            it["flagged_sittings"], it["left_class"]) == (1, 1, 1, 1, 1)
    assert it["excluded_by_school"] == {"other": 1} and it["placeholder_rows_left_out"] == 1
    assert {u.row.sitting_id for u in sel.used} == {first.sitting_id, sittings[7].sitting_id}
    cs = aggregate.cells(info, sel, {})
    national = next(c for c in cs if c.level == "school" and c.tier_scope == "national")
    reported = next(c for c in cs if c.level == "school" and c.tier_scope == "reported")
    assert (reported.pupils_with_result, national.pupils_with_result) == (2, 1)
    assert reported.roster == 6 and reported.small_group


def test_rating_map_loads_and_can_never_claim_to_be_official() -> None:
    rm = domains.load()
    assert rm.criterion("3.2") is not None and not rm.licence_areas_confirmed
    assert {s.code for s in rm.subjects} == {"arabic", "islamic", "qatar_history"}
    data = __import__("json").loads(domains.PATH.read_text())
    data["provenance"] = "official"
    with pytest.raises(domains.BadRatingMap):
        domains.parse(data)


def test_csv_cells_cannot_start_a_formula() -> None:
    assert exports._safe_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert exports._safe_cell("Ali") == "Ali"
