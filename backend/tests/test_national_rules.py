"""WS10 national-v1 and gaps-v1 rules, without a database.

Done when (plan): national figures come only from aggregates, small groups are hidden (and can't
be worked out by subtraction), gaps are ranked and schools never are, and the generated demo is
deterministic and shows every gap kind.
"""

import ast
import uuid
from pathlib import Path

import pytest

from app.modules.national import aggregate, gaps, synthetic
from app.modules.national.aggregate import Key, Rules
from app.modules.national.inputs import GroupFigure, SchoolInput, integrity_counts

PACKAGE = Path(__file__).resolve().parents[1] / "app" / "modules" / "national"
STANDARDS = {g: [uuid.uuid5(synthetic.NAMESPACE, f"std:{g}:{i}") for i in range(8)]
             for g in synthetic.GRADES}


def _school(region: uuid.UUID | None, pupils: int, mean: float, below: int, *,
            curriculum: str = "british", profile: str = "p1", local: tuple[str, ...] = (),
            grade_tracks: bool = False) -> SchoolInput:
    figs = [GroupFigure(None, None, None, pupils + 2, pupils, pupils, mean, None, None, below,
                        None, None, {"flagged_sittings": 1}),
            GroupFigure(5, None, None, pupils + 2, pupils, pupils, mean, None, None, below,
                        None, None)]
    if grade_tracks:
        half = pupils // 2
        figs += [GroupFigure(5, t, None, half + 1, half, half, mean, None, None, below // 2,
                             None, None) for t in ("native", "additional")]
    return SchoolInput(uuid.uuid4(), uuid.uuid4(), region, curriculum, "private", False,
                       (profile,), local, tuple(figs))


def _by_key(cells: list[aggregate.Cell]) -> dict[Key, aggregate.Cell]:
    return {c.key: c for c in cells}


@pytest.fixture(scope="module")
def demo() -> list[list[aggregate.Cell]]:
    return [aggregate.pool(synthetic.period_inputs(1, i, STANDARDS), Rules())
            for i in range(len(synthetic.PERIODS))]


def test_cluster_estimate_weights_pupils_and_needs_two_schools_for_a_range() -> None:
    mean, lo, hi = aggregate.cluster_estimate([(30, 0.8), (10, 0.4)])
    assert mean == pytest.approx(0.7)
    assert lo is not None and hi is not None and lo < 0.7 < hi
    assert aggregate.cluster_estimate([(30, 0.8)]) == (0.8, None, None)
    assert aggregate.cluster_estimate([]) == (None, None, None)


def test_schools_measured_with_other_rules_are_left_out_and_counted() -> None:
    r = uuid.uuid4()
    ok = [_school(r, 20, 0.6, 5) for _ in range(3)]
    local = _school(r, 20, 0.9, 0, local=("loop.band_profile",))
    other = _school(r, 20, 0.9, 0, profile="p2")
    used, left, profile = aggregate.usable([*ok, local, other])
    assert used == ok and profile == "p1"
    assert left == {"locally_configured": 1, "different_band_profile": 1}


def test_small_groups_are_hidden_and_keep_no_numbers() -> None:
    big, small = uuid.uuid4(), uuid.uuid4()
    inputs = [_school(big, 30, 0.6, 9) for _ in range(3)] + [_school(small, 40, 0.5, 20),
                                                             _school(small, 40, 0.5, 20)]
    cells = _by_key(aggregate.pool(inputs, Rules()))
    hidden = cells[Key("region", str(small), 0, "", "")]
    assert hidden.suppressed == "schools"
    assert (hidden.pupils, hidden.schools, hidden.mean, hidden.reaching) == (0, 0, None, None)
    # With two regions, the nation minus the big region would reveal the small one.
    assert cells[Key("region", str(big), 0, "", "")].suppressed == "secondary"
    assert cells[Key("nation", "", 0, "", "")].suppressed is None
    tiny = _school(big, 4, 0.9, 0)
    assert _by_key(aggregate.pool([tiny], Rules()))[Key("school", str(tiny.organisation_id),
                                                         0, "", "")].suppressed == "pupils"


def test_a_hidden_figure_cannot_be_worked_out_by_subtraction(demo: list[list[aggregate.Cell]]
                                                             ) -> None:
    for cells in demo:
        by_key = _by_key(cells)
        regions = {str(s.id): str(synthetic.region_id(s.region)) for s in synthetic.schools(1)}
        for parent, sibs in aggregate.sibling_groups(cells, regions):
            if by_key[parent].suppressed is None:
                hidden = [k for k in sibs if by_key[k].suppressed is not None]
                assert len(hidden) != 1 or len(sibs) == 1, (parent, hidden)
    reasons = {c.suppressed for c in demo[-1]}
    assert {"pupils", "schools", "secondary"} <= reasons


def test_figures_pool_school_values_and_carry_integrity() -> None:
    r = uuid.uuid4()
    inputs = [_school(r, 20, 0.5, 10), _school(r, 20, 0.7, 4), _school(r, 40, 0.8, 4)]
    nation = _by_key(aggregate.pool(inputs, Rules()))[Key("nation", "", 0, "", "")]
    assert nation.pupils == 80 and nation.schools == 3
    assert nation.mean == pytest.approx((20 * 0.5 + 20 * 0.7 + 40 * 0.8) / 80)
    assert nation.reaching == pytest.approx(1 - 18 / 80)
    assert nation.participation == pytest.approx(80 / 86)
    assert nation.integrity == {"flagged_sittings": 3}


def test_low_participation_is_marked() -> None:
    r = uuid.uuid4()
    s = [_school(r, 20, 0.6, 5) for _ in range(3)]
    low = [SchoolInput(x.organisation_id, None, r, "british", "private", False, ("p1",), (),
                       tuple(GroupFigure(f.grade, f.track, f.standard_id, f.roster * 3, f.sat,
                                         f.pupils, f.mean_share, None, None, f.below_minimum,
                                         None, None) for f in x.figures)) for x in s]
    assert _by_key(aggregate.pool(low, Rules()))[Key("nation", "", 0, "", "")].low_participation


def test_integrity_counts_keep_counts_only() -> None:
    out = integrity_counts({"flagged_sittings": 2, "excluded_by_school": {"ill": 1, "other": 2},
                            "median_time_per_item_ms": 9000})
    assert out["flagged_sittings"] == 2 and out["excluded_by_school"] == 3
    assert "median_time_per_item_ms" not in out


def test_the_demo_is_deterministic_and_labelled() -> None:
    a = synthetic.period_inputs(1, 0, STANDARDS)
    assert a == synthetic.period_inputs(1, 0, STANDARDS)
    assert a != synthetic.period_inputs(2, 0, STANDARDS)
    schools = synthetic.schools(1)
    assert 40 <= len(schools) <= 60
    names = synthetic.labels(schools)["schools"].values()
    assert all(n["en"].startswith("Demo school") for n in names)
    assert {s.curriculum for s in schools} >= {"national", "british", "american"}


def test_the_demo_shows_every_gap_kind_and_never_ranks_a_school(
        demo: list[list[aggregate.Cell]]) -> None:
    ranked = gaps.rank(demo[-1], demo, gaps.Thresholds())
    kinds = {g["kind"] for g in ranked}
    assert {"weak_standard", "curriculum_gap", "track_gap", "region_gap"} <= kinds
    assert kinds & {"flat_region", "falling_region"}
    assert all(g["where"]["breakdown"] != "school" for g in ranked)
    assert [g["order"] for g in ranked] == list(range(1, len(ranked) + 1))
    affected = [g["pupils_affected"] for g in ranked]
    assert affected == sorted(affected, reverse=True)
    british = [g for g in ranked if g["kind"] == "curriculum_gap"
               and g["where"]["value"] == "british"]
    assert british and all(g["pointers"] == [{"kind": "weak_in_this_curriculum_only"}]
                           for g in british)
    track = [g for g in ranked if g["kind"] == "track_gap"]
    assert all(g["trend"]["widening"] and g["trend"]["equating"] == "none" for g in track)
    weak = next(g for g in ranked if g["kind"] == "weak_standard")
    assert {p["kind"] for p in weak["pointers"]} & {"weak_in_all_curriculum",
                                                    "weak_in_some_curriculum"}
    assert all(set(g["levers"]) <= {lv["id"] for lv in gaps.levers()} for g in ranked)


def test_every_lever_is_bilingual() -> None:
    for lv in gaps.levers():
        assert lv["title_en"] and lv["title_ar"] and lv["detail_en"] and lv["detail_ar"]


def test_trend_change_has_a_range_and_a_direction() -> None:
    a = aggregate.Cell(Key("nation", "", 0, "", ""), mean=0.5, lower=0.48, upper=0.52)
    b = aggregate.Cell(Key("nation", "", 0, "", ""), mean=0.6, lower=0.58, upper=0.62)
    ch = gaps.change(b, a)
    assert ch is not None and ch["change"] == pytest.approx(0.1) and ch["equating"] == "none"
    assert gaps.direction(ch) == "rising"
    assert gaps.direction(gaps.change(a, a)) == "flat"
    hidden = aggregate.Cell(Key("nation", "", 0, "", ""), suppressed="pupils")
    assert gaps.change(hidden, a) is None


FORBIDDEN_NAMES = {"SnapshotPupil", "SupportPlan", "SupportEvent", "pupil_id", "teacher_ids",
                   "teacher_id", "class_id", "Sitting", "Answer", "WellbeingCheckIn"}


def test_the_national_package_never_names_pupil_level_or_wellbeing_data() -> None:
    """Only aggregates leave a school; wellbeing answers never do (CLAUDE.md rules)."""
    for f in PACKAGE.glob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        names |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                  for a in n.names}
        names |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert not names & FORBIDDEN_NAMES, (f.name, names & FORBIDDEN_NAMES)
        assert not any("wellbeing" in n or "learning_loop" in n for n in names), f.name
