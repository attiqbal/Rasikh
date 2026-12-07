"""WS4 learning loop: the pure rules (no database). Bands, evidence tiers, scoring, forms,
planning, integrity, periods, windows, tracks and wellbeing."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from app.modules.learning_loop import (
    attainment,
    bands,
    evidence,
    forms,
    integrity,
    periods,
    planning,
    tracks,
    wellbeing,
)
from app.modules.learning_loop.windows import (
    WindowKind,
    WindowRefused,
    WindowRules,
    check_edit,
    check_new,
    is_open,
)
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, SettingClass
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.scopes import Level

P = bands.PLACEHOLDER_8
T0 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)


def u(n: int) -> uuid.UUID:
    return uuid.UUID(int=n)


# ---- settings -------------------------------------------------------------------------------

def test_ws4_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    band = REGISTRY.get("loop.band_profile")
    assert band.setting_class is SettingClass.MEASUREMENT
    assert band.levels == {Level.NATION, Level.REGION}  # only an authority changes the measure
    assert REGISTRY.get("loop.start_of_period_diagnostic").default is True
    assert REGISTRY.get("loop.session_length_guide_minutes").default == 20
    assert REGISTRY.get("loop.assessment_periods").default == "two_semesters"


# ---- bands ----------------------------------------------------------------------------------

def test_placeholder_bands_are_narrow_at_the_top_and_wide_in_the_middle() -> None:
    assert P.bands == 8 and P.provenance is Provenance.PLACEHOLDER
    assert [P.band(x) for x in (1.0, 0.9, 0.89, 0.85, 0.5, 0.45, 0.44, 0.2, 0.0)] == [
        1, 1, 2, 2, 6, 6, 7, 7, 8]
    widths = [a - b for a, b in zip(P.cuts, P.cuts[1:], strict=False)]
    assert widths[0] < max(widths)
    assert not P.below_minimum(6) and P.below_minimum(7)


def test_band_profile_rejects_bad_cut_offs() -> None:
    with pytest.raises(ValueError):
        bands.BandProfile("x", Provenance.PLACEHOLDER, (0.5, 0.7), 1, 2, "")
    with pytest.raises(ValueError):
        P.band(1.2)


# ---- evidence (red-team C1) -----------------------------------------------------------------

def test_practice_and_unsupervised_work_is_never_evidence() -> None:
    assert evidence.tier_for(in_window=False, supervised=True, scope_level=None,
                             locked=False) is evidence.Tier.PRACTICE
    assert evidence.tier_for(in_window=True, supervised=False, scope_level=Level.NATION,
                             locked=True) is evidence.Tier.PRACTICE
    with pytest.raises(evidence.PracticeIsNotEvidence):
        evidence.require_reported(evidence.Tier.PRACTICE, "practice results")
    assert not evidence.reportable(evidence.Tier.PRACTICE, Provenance.OFFICIAL)


def test_only_locked_supervised_authority_windows_are_national_evidence() -> None:
    school = evidence.tier_for(in_window=True, supervised=True, scope_level=Level.SCHOOL,
                               locked=False)
    unlocked = evidence.tier_for(in_window=True, supervised=True, scope_level=Level.NATION,
                                 locked=False)
    national = evidence.tier_for(in_window=True, supervised=True, scope_level=Level.REGION,
                                 locked=True)
    assert school is unlocked is evidence.Tier.SCHOOL_CHECK
    assert national is evidence.Tier.NATIONAL_CHECK
    with pytest.raises(evidence.PracticeIsNotEvidence):
        evidence.require_national(school, "school check")
    evidence.require_national(national, "check-in")


def test_placeholder_inputs_are_never_reportable() -> None:
    t = evidence.Tier.NATIONAL_CHECK
    assert evidence.reportable(t, Provenance.OFFICIAL, Provenance.OFFICIAL)
    assert not evidence.reportable(t, Provenance.PLACEHOLDER, Provenance.OFFICIAL)
    assert not evidence.reportable(t, Provenance.OFFICIAL, Provenance.UNOFFICIAL_MAPPING)


# ---- scoring (invariants 1 and 3) -----------------------------------------------------------

def test_scoring_is_per_standard_with_n_interval_and_band_range() -> None:
    answers = ([attainment.MarkedAnswer(u(1), True)] * 4 + [attainment.MarkedAnswer(u(1), False)]
               + [attainment.MarkedAnswer(u(2), False)] * 2
               + [attainment.MarkedAnswer(u(2), True, rapid_guess=True)])
    r1, r2 = attainment.score(answers, P)
    assert (r1.n, r1.correct, r1.share, r1.band) == (5, 4, 0.8, 3)
    assert r1.lower is not None and r1.upper is not None and r1.lower < 0.8 < r1.upper
    assert r1.band_best is not None and r1.band_worst is not None
    assert r1.band_best <= r1.band <= r1.band_worst  # a range, not a falsely exact band
    assert (r2.n, r2.excluded, r2.band, r2.low_n, r2.below_minimum) == (2, 1, 8, True, True)
    assert r1.method_version == attainment.METHOD_VERSION and r1.profile_key == P.key
    assert attainment.score(reversed(answers), P) == [r1, r2]  # deterministic


def test_only_rapid_guesses_give_no_band() -> None:
    (r,) = attainment.score([attainment.MarkedAnswer(u(1), True, rapid_guess=True)], P)
    assert r.n == 0 and r.band is None and not r.below_minimum


def test_wilson_interval_bounds() -> None:
    assert attainment.wilson(0, 3)[0] == 0.0
    assert attainment.wilson(3, 3)[1] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        attainment.wilson(1, 0)


# ---- integrity ------------------------------------------------------------------------------

def test_integrity_flags() -> None:
    assert integrity.rapid_guess(1500) and not integrity.rapid_guess(2500)
    assert integrity.rapid_guess(5000, typical_ms=60_000)
    assert not integrity.rapid_guess(None)
    assert not integrity.sitting_integrity(20, 0, 4).implausible_changes
    assert integrity.sitting_integrity(20, 0, 5).implausible_changes
    assert integrity.sitting_integrity(4, 0, 3).implausible_changes


# ---- parallel forms -------------------------------------------------------------------------

def _pool() -> tuple[dict[uuid.UUID, list[uuid.UUID]], dict[uuid.UUID, list[uuid.UUID]]]:
    pool = {u(s): [u(100 * s + i) for i in range(6)] for s in (1, 2, 3)}
    anchors = {u(1): [u(901)], u(2): [u(902)]}
    return pool, anchors


def test_parallel_forms_share_anchors_and_split_the_rest() -> None:
    pool, anchors = _pool()
    f = forms.build_parallel(pool, anchors, per_standard=3, seed="g5")
    a = {i.question_version_id for i in f.a}
    b = {i.question_version_id for i in f.b}
    assert a & b == {u(901), u(902)}  # only anchors on both forms
    assert len(f.a) == len(f.b) == 9
    assert forms.build_parallel(pool, anchors, 3, "g5") == f  # versioned and reproducible
    with pytest.raises(forms.NotEnoughItems):
        forms.build_parallel(pool, anchors, per_standard=5, seed="g5")


def test_each_pupil_gets_a_stable_form_and_order() -> None:
    pool, anchors = _pool()
    f = forms.build_parallel(pool, anchors, 3, "g5")
    w = u(7)
    roster = [u(1000 + i) for i in range(7)]
    labels = [forms.form_label_for(p, w, roster) for p in roster]
    assert sorted(labels).count("A") in (3, 4)  # half the class each
    assert labels == [forms.form_label_for(p, w, list(reversed(roster))) for p in roster]
    o1 = forms.order_for(f.a, u(1), w)
    assert o1 == forms.order_for(f.a, u(1), w) and sorted(o1, key=str) == sorted(f.a, key=str)
    assert forms.other("A") == "B"


def test_recheck_uses_focus_standards_anchors_first() -> None:
    pool, anchors = _pool()
    f = forms.build_parallel(pool, anchors, 3, "g5")
    items = forms.recheck_items(f.b, [u(2)])
    assert {i.standard_id for i in items} == {u(2)} and items[0].is_anchor


# ---- planning -------------------------------------------------------------------------------

def _res(sid: int, share: float, n: int = 5) -> attainment.StandardResult:
    (r,) = attainment.score([attainment.MarkedAnswer(u(sid), True)] * round(share * n)
                            + [attainment.MarkedAnswer(u(sid), False)] * (n - round(share * n)),
                            P)
    return r


def test_focus_puts_below_minimum_first_and_prerequisites_before() -> None:
    results = [_res(1, 1.0), _res(2, 0.6), _res(3, 0.2), _res(4, 0.4)]
    f = planning.focus_for(results, P, 3)
    assert [x.standard_id for x in f] == [u(3), u(4), u(2)]
    assert f[0].reason == "below_minimum" and f[2].reason == "not_yet_secure"
    g = planning.focus_for(results, P, 3, prerequisites={u(3): [u(2)]})
    assert [x.standard_id for x in g][:2] == [u(2), u(3)] and g[0].reason == "prerequisite"
    assert planning.needs_recheck(results) == [u(3), u(4)]


def test_groups_are_by_need_never_ranked() -> None:
    focus = {u(10 + i): [planning.Focus(u(1 + i % 2), "below_minimum")] for i in range(9)}
    focus[u(99)] = []
    groups = planning.suggest_groups(focus, max_size=3)
    assert sum(len(g.pupils) for g in groups) == 9
    assert all(len(g.pupils) <= 3 for g in groups)
    assert all(list(g.pupils) == sorted(g.pupils, key=str) for g in groups)


# ---- periods --------------------------------------------------------------------------------

def test_generated_periods_are_valid_and_custom_is_checked() -> None:
    for kind in ("two_semesters", "three_terms"):
        ps = periods.generated(kind, 2026)
        periods.validate(ps)
    two = periods.generated("two_semesters", 2026)
    assert periods.period_on(two, date(2027, 3, 1)) == two[1]
    with pytest.raises(periods.BadPeriods):
        periods.generated("custom", 2026)
    bad = [periods.Period(1, "A", "أ", date(2026, 9, 1), date(2026, 12, 1)),
           periods.Period(2, "B", "ب", date(2026, 11, 1), date(2027, 3, 1))]
    with pytest.raises(periods.BadPeriods, match="overlaps"):
        periods.validate(bad)


# ---- windows --------------------------------------------------------------------------------

def _w(level: Level = Level.NATION, locked: bool = True,
       kind: WindowKind = WindowKind.DIAGNOSTIC) -> WindowRules:
    return WindowRules(kind, level, T0, T0 + timedelta(days=14), True, locked, P.key)


def test_window_rules() -> None:
    check_new(_w())
    check_new(_w(Level.SCHOOL, locked=False))
    for bad in (_w(Level.SCHOOL, locked=True), _w(Level.CLASS, locked=False),
                _w(Level.SCHOOL, False, WindowKind.CHECK_IN),
                WindowRules(WindowKind.DIAGNOSTIC, Level.NATION, T0, T0 + timedelta(days=60),
                            True, True, P.key),
                WindowRules(WindowKind.DIAGNOSTIC, Level.NATION, T0, T0 + timedelta(days=1),
                            True, True, "made-up-profile")):
        with pytest.raises(WindowRefused):
            check_new(bad)


def test_a_school_cannot_change_a_locked_authority_window() -> None:
    w = _w()
    with pytest.raises(WindowRefused, match="locked"):
        check_edit(w, Level.SCHOOL, T0 - timedelta(days=1))
    check_edit(w, Level.NATION, T0 - timedelta(days=1))
    with pytest.raises(WindowRefused, match="opened"):
        check_edit(w, Level.NATION, T0)
    assert is_open(w, T0) and not is_open(w, T0 + timedelta(days=14))


# ---- tracks ---------------------------------------------------------------------------------

def test_tracks_need_an_offered_track_and_a_reason() -> None:
    tracks.check_track(tracks.Track.NATIVE, "both", "Arabic spoken at home")
    with pytest.raises(tracks.TrackRefused):
        tracks.check_track(tracks.Track.ADDITIONAL, "native", "new to Arabic")
    with pytest.raises(tracks.TrackRefused):
        tracks.check_track(tracks.Track.NATIVE, "both", "")


# ---- wellbeing ------------------------------------------------------------------------------

def test_session_guide_and_cap() -> None:
    s = wellbeing.session_state(T0, T0 + timedelta(minutes=21), cap_minutes=30, guide_minutes=20)
    assert s.suggest_break and not s.must_end
    s = wellbeing.session_state(T0, T0 + timedelta(minutes=30), 30, 45)
    assert s.guide_minutes == 30 and s.must_end  # the guide never exceeds the cap
    assert not wellbeing.break_over(T0, T0 + timedelta(minutes=5))
    assert wellbeing.break_over(T0, T0 + timedelta(minutes=10)) and wellbeing.break_over(None, T0)


def test_quiet_hours_are_school_local() -> None:
    # 17:30 UTC is 20:30 in Doha: quiet. Next send is 07:00 Doha (04:00 UTC) the next day.
    evening = datetime(2026, 9, 6, 17, 30, tzinfo=UTC)
    assert wellbeing.in_quiet_hours(evening, 20, 7)
    assert wellbeing.next_send_time(evening, 20, 7) == datetime(2026, 9, 7, 4, 0, tzinfo=UTC)
    early = datetime(2026, 9, 7, 2, 0, tzinfo=UTC)  # 05:00 Doha
    assert wellbeing.next_send_time(early, 20, 7) == datetime(2026, 9, 7, 4, 0, tzinfo=UTC)
    noon = datetime(2026, 9, 7, 9, 0, tzinfo=UTC)
    assert not wellbeing.in_quiet_hours(noon, 20, 7)
    assert wellbeing.next_send_time(noon, 20, 7) == noon


# ---- content --------------------------------------------------------------------------------

def test_qa_arabic_is_planned_unlisted_and_its_blueprints_are_labelled() -> None:
    import json
    from pathlib import Path

    from app.modules.curriculum import exams

    e = exams.get("qa-arabic")
    assert e.status == "planned" and not e.listed and e.stage == "school"
    folder = exams.content_dir("qa-arabic") / "diagnostic"
    files = sorted(Path(folder).glob("*.json"))
    assert files
    for f in files:
        bp = json.loads(f.read_text())
        assert bp["provenance"] in {p.value for p in Provenance}
        if bp["provenance"] != Provenance.OFFICIAL:
            assert ".placeholder." in f.name
        framework = exams.CONTENT / "standards" / f"{bp['framework']}.json"
        known = {s["code"] for s in json.loads(framework.read_text())["standards"]}
        assert {s["code"] for s in bp["standards"]} <= known  # real codes, placeholder choice
        assert bp["band_profile"] in bands.PROFILES
        assert len(bp["standards"]) * bp["items_per_standard_per_form"] <= \
            forms.MAX_DIAGNOSTIC_ITEMS
