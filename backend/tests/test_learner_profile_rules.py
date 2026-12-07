"""WS9 learner profile: the pure rules (no database). Mastery, signals, the weekly focus draw,
growth comparisons, suggestions and settings."""

import tomllib
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from app.modules.learner_intelligence import focus, groups, growth, mastery, signals
from app.modules.learner_intelligence import settings as li_settings
from app.modules.learning_loop.bands import PLACEHOLDER_8
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, RegistryError, SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

NOW = datetime(2026, 11, 1, 8, 0, tzinfo=UTC)
S = [uuid.UUID(int=i) for i in range(1, 9)]
P = PLACEHOLDER_8


def ev(sid: uuid.UUID, pattern: str, *, days_ago: float = 1, difficulty: int | None = 4,
       hints: int = 0, time_ms: int | None = 30_000, rapid: bool = False) -> list[mastery.Evidence]:
    """One answer per character: 'r' right, 'w' wrong, oldest first."""
    start = NOW - timedelta(days=days_ago)
    return [mastery.Evidence(sid, c == "r", start + timedelta(minutes=i), difficulty, hints,
                             rapid, time_ms) for i, c in enumerate(pattern)]


# ---- rasikh-mastery-v1 -------------------------------------------------------------------------

def test_mastery_is_versioned_counts_recent_answers_and_flags_early_estimates() -> None:
    [m] = mastery.estimate(ev(S[0], "wwwwwwrrrrrrrrrr"), P, NOW)
    assert m.method_version == "rasikh-mastery-v1" and m.profile_key == P.key
    assert m.n == 10 and m.correct == 10 and m.share == 1.0  # only the last ten count
    [early] = mastery.estimate(ev(S[1], "rrr"), P, NOW)
    assert early.early and not early.secure  # three answers are never "secure"


def test_hints_earn_half_credit_and_hard_items_weigh_more() -> None:
    [plain] = mastery.estimate(ev(S[0], "rrrrr"), P, NOW)
    [hinted] = mastery.estimate(ev(S[0], "rrrrr", hints=1), P, NOW)
    assert plain.share == 1.0 and hinted.share == pytest.approx(0.5)
    hard_right = ev(S[1], "r", difficulty=7) + ev(S[1], "w", difficulty=1, days_ago=0.5)
    [m] = mastery.estimate(hard_right, P, NOW)
    assert m.share == pytest.approx(1.3 / (1.3 + 0.7))


def test_rapid_guesses_do_not_count() -> None:
    [m] = mastery.estimate(ev(S[0], "rrrrr") + ev(S[0], "wwww", rapid=True, days_ago=0.5), P,
                           NOW)
    assert m.n == 5 and m.share == 1.0


def test_a_secure_standard_not_practised_for_three_weeks_comes_back_as_review() -> None:
    [fresh] = mastery.estimate(ev(S[0], "rrrrrr", days_ago=3), P, NOW)
    [old] = mastery.estimate(ev(S[0], "rrrrrr", days_ago=30), P, NOW)
    assert fresh.secure and not fresh.review_due
    assert old.secure and old.review_due


# ---- signals: about the work, never the child --------------------------------------------------

def test_signals_read_pacing_from_the_pupils_own_usual_time() -> None:
    usual = ev(S[0], "rrrrrr", time_ms=30_000)
    rushing = ev(S[1], "wwwwr", time_ms=5_000, days_ago=0.5)
    stuck = ev(S[2], "wwwwr", time_ms=90_000, days_ago=0.4)
    sure = ev(S[3], "rrrrr", time_ms=90_000, days_ago=0.3)
    out = signals.read(usual + rushing + stuck + sure)
    assert out[S[1]].pacing is signals.Pacing.RUSHING
    assert out[S[1]].practice_kind is signals.PracticeKind.SLOW_DOWN
    assert out[S[2]].pacing is signals.Pacing.STUCK
    assert out[S[2]].practice_kind is signals.PracticeKind.WORKED_STEPS
    assert out[S[3]].pacing is signals.Pacing.SLOW_BUT_SURE
    assert out[S[0]].practice_kind is signals.PracticeKind.PRACTICE
    # A miss last time gets a twin question.
    assert signals.read(ev(S[4], "rrrw"))[S[4]].practice_kind is signals.PracticeKind.TWIN


def test_no_ability_or_learning_style_labels_exist() -> None:
    words = {v.value for v in signals.Pacing} | {v.value for v in signals.PracticeKind}
    for banned in ("ability", "iq", "weak", "visual", "auditory", "kinaesthetic", "gifted"):
        assert not any(banned in w for w in words)
    src = "".join(Path(m.__file__).read_text() for m in (signals, mastery, focus, growth, groups)
                  if m.__file__)
    assert "learning_style" not in src and "iq_" not in src.lower()


# ---- weekly-focus-v1 -------------------------------------------------------------------------

def _ms(**patterns: str) -> dict[uuid.UUID, mastery.Mastery]:
    es = [e for k, pat in patterns.items() for e in ev(S[int(k[1:])], pat)]
    return mastery.by_standard(mastery.estimate(es, P, NOW))


def test_candidates_score_gap_and_importance_and_explain_themselves() -> None:
    ms = _ms(s0="wwwwwwwwrr", s1="rrrrrwwwww", s2="rrrrrrrrrr")
    cs = focus.candidates(ms, P, weights={S[0]: 0.2, S[1]: 0.9})
    assert [c.standard_id for c in cs] == [S[0], S[1]]  # S2 is secure: not a candidate
    assert cs[0].reason == "not_yet_secure" and cs[0].explain["correct"] == 2
    assert cs[0].explain["of"] == 10


def test_an_unready_standard_waits_for_its_prerequisite_which_says_what_it_unlocks() -> None:
    ms = _ms(s0="wwwwwwwwww", s1="wwwwwwrrrr")
    cs = focus.candidates(ms, P, prerequisites={S[0]: [S[1]]})
    assert [c.standard_id for c in cs] == [S[1]]
    assert cs[0].reason == "prerequisite" and cs[0].unlocks == (S[0],)
    assert cs[0].gap == 1.0  # inherits the bigger gap of the standard it unlocks


def test_below_minimum_on_the_latest_check_and_review_are_candidates() -> None:
    ms = mastery.by_standard(mastery.estimate(ev(S[2], "rrrrrr", days_ago=40), P, NOW))
    cs = focus.candidates(ms, P, below_minimum={S[3]})
    reasons = {c.standard_id: c.reason for c in cs}
    assert reasons == {S[3]: "below_minimum", S[2]: "review"}


def test_the_draw_is_random_among_the_top_five_seeded_and_logged() -> None:
    ms = _ms(**{f"s{i}": "w" * (i + 3) + "r" * (7 - i) for i in range(7)})
    cs = focus.candidates(ms, P)
    assert len(cs) == 7
    pupil = uuid.uuid4()
    week = date(2026, 11, 1)
    d1 = focus.draw(pupil, week, cs, 3)
    d2 = focus.draw(pupil, week, cs, 3)
    assert d1 == d2 and d1.method_version == "weekly-focus-v1"  # same pupil and week: same
    top5 = {c.standard_id for c in cs[:5]}
    assert len(d1.picks) == 3 and {p.standard_id for p in d1.picks} <= top5
    assert d1.candidates == tuple(cs)  # every candidate is logged with its scores
    # Over many pupils every top-five candidate gets picked sometimes, never the others.
    seen: set[uuid.UUID] = set()
    for _ in range(60):
        seen |= {p.standard_id for p in focus.draw(uuid.uuid4(), week, cs, 3).picks}
    assert seen == top5
    assert 0 <= d1.seed < 2**63


def test_fewer_candidates_than_focus_slots_takes_them_all() -> None:
    cs = focus.candidates(_ms(s0="wwwwwwwwrr"), P)
    assert [p.standard_id for p in focus.draw(uuid.uuid4(), date(2026, 11, 1), cs, 3).picks] == [
        S[0]]


# ---- similar-start-v1 ------------------------------------------------------------------------

W1, W2 = uuid.uuid4(), uuid.uuid4()


def _pool(starts_ends: list[tuple[float, float]]) -> dict[uuid.UUID, list[growth.CheckLevel]]:
    out = {}
    for i, (a, b) in enumerate(starts_ends):
        p = uuid.UUID(int=1000 + i)
        out[p] = [growth.CheckLevel(p, uuid.uuid4(), W1, NOW - timedelta(days=90), a, 3),
                  growth.CheckLevel(p, uuid.uuid4(), W2, NOW, b, 3)]
    return out


def test_no_comparison_in_a_group_under_the_minimum_falls_back_to_own_start() -> None:
    pool = _pool([(0.5, 0.6)] * 9)
    out = growth.compare(pool, P, min_group=10)
    for g in out.values():
        assert g.middle_now is None and g.percentile_now is None
        assert g.similar_start_middle_growth is None and g.compared_with == "own_start"
        assert g.growth == pytest.approx(0.1)  # own progress is still shown


def test_the_minimum_applies_to_the_group_actually_compared() -> None:
    # 12 pupils sat both checks, but only 2 started in the lowest band: the pool is big enough
    # for a class middle, the similar-start group of the low starters is not.
    pool = _pool([(0.1, 0.7), (0.1, 0.3)] + [(0.82, 0.86)] * 10)
    out = growth.compare(pool, P, min_group=10)
    low = out[uuid.UUID(int=1000)]
    assert low.pool_size == 12 and low.middle_now is not None
    assert low.similar_start_size == 2 and low.compared_with == "own_start"
    high = out[uuid.UUID(int=1005)]
    assert high.compared_with == "similar_start" and high.similar_start_size == 10


def test_a_low_starter_who_grows_fast_shows_as_growing_well() -> None:
    pool = _pool([(0.5, 0.95)] + [(0.5, 0.55)] * 10)
    out = growth.compare(pool, P, min_group=10)
    fast = out[uuid.UUID(int=1000)]
    assert fast.growth is not None and fast.similar_start_middle_growth is not None
    assert fast.growth > fast.similar_start_middle_growth
    assert growth.METHOD_VERSION == "similar-start-v1"


def test_pupils_who_sat_different_checks_are_not_compared() -> None:
    pool = _pool([(0.5, 0.6)] * 10)
    other = uuid.UUID(int=5000)
    pool[other] = [growth.CheckLevel(other, uuid.uuid4(), uuid.uuid4(), NOW, 0.6, 3)]
    out = growth.compare(pool, P, min_group=10)
    assert out[other].pool_size == 1 and out[other].middle_now is None


# ---- groups-v1 -------------------------------------------------------------------------------

def test_class_level_suggestions_by_default_and_small_groups_only_when_switched_on() -> None:
    pupils = [uuid.UUID(int=100 + i) for i in range(10)]
    fmap = {p: [(S[0], "not_yet_secure")] for p in pupils[:5]}
    fmap |= {p: [(S[1], "below_minimum")] for p in pupils[5:8]}
    fmap |= {p: [] for p in pupils[8:]}
    default = groups.suggest(fmap, 10, small_groups=False)
    assert [(s.kind, s.standard_id) for s in default] == [("class", S[0])]
    assert default[0].outline == "profile.outline.guided_practice" and default[0].recheck_after
    with_groups = groups.suggest(fmap, 10, small_groups=True)
    small = [s for s in with_groups if s.kind == "small_group"]
    assert [(s.standard_id, len(s.pupils)) for s in small] == [(S[1], 3)]
    assert small[0].outline == "profile.outline.reteach"


def test_small_groups_are_two_to_six_and_each_pupil_joins_one() -> None:
    pupils = [uuid.UUID(int=200 + i) for i in range(30)]
    fmap = {p: [(S[2], "not_yet_secure"), (S[3], "review")] for p in pupils[:8]}
    fmap |= {p: [(S[4], "not_yet_secure")] for p in pupils[8:9]}
    fmap |= {p: [] for p in pupils[9:]}
    out = groups.suggest(fmap, 30, small_groups=True)
    assert all(2 <= len(s.pupils) <= 6 for s in out)
    placed = [p for s in out for p in s.pupils]
    assert len(placed) == len(set(placed)) == 8  # the pupil alone on S4 is in no group


def test_needs_a_conversation_after_two_re_checks_without_progress() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    fmap = {a: [(S[0], "below_minimum")], b: [(S[0], "below_minimum")]}
    hist = {a: {S[0]: [False, False]}, b: {S[0]: [False, True]}}
    assert groups.needs_conversation(hist, fmap) == [a]


# ---- settings --------------------------------------------------------------------------------

def test_comparison_and_visibility_defaults_are_the_safe_ones() -> None:
    loader.load()
    d = {k: REGISTRY.get(k) for k in (
        "profile.pupils_see_percentile", "profile.parents_see_percentile",
        "profile.class_middle_marker", "profile.min_comparison_group", "profile.small_groups",
        "profile.teacher_approves_focus", "profile.comparison_scope", "profile.growth_method")}
    assert d["profile.pupils_see_percentile"].default is False
    assert d["profile.parents_see_percentile"].default is False
    assert d["profile.class_middle_marker"].default is True
    assert d["profile.small_groups"].default is False
    assert d["profile.min_comparison_group"].default == 10
    assert d["profile.min_comparison_group"].minimum == li_settings.MIN_GROUP_FLOOR == 5
    # Comparison rules are measurement settings (approved values, next period).
    for k in ("profile.min_comparison_group", "profile.comparison_scope",
              "profile.growth_method"):
        assert d[k].setting_class is SettingClass.MEASUREMENT
    # No growth percentile can be chosen until a calibrated scale is approved.
    assert d["profile.growth_method"].choices == ("similar-start-v1",)
    # Pupil percentile can be set down to the class; parent percentile not below the school.
    assert Level.CLASS in d["profile.pupils_see_percentile"].levels
    assert Level.CLASS not in d["profile.parents_see_percentile"].levels


def test_leaderboards_and_rankings_can_never_be_settings() -> None:
    for key in ("profile.leaderboard", "profile.public_rank", "profile.pupil_ranking"):
        with pytest.raises(RegistryError):
            register(SettingDef(key=key, type=bool, default=False,
                                setting_class=SettingClass.DISPLAY,
                                levels=frozenset({Level.SCHOOL}), owner="test",
                                description="must be refused"))


def test_ai_gateway_is_barred_and_the_profile_is_deterministic() -> None:
    cfg = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text())
    contracts = cfg["tool"]["importlinter"]["contracts"]
    barred = [c for c in contracts if c["source_modules"] == ["app.modules.ai_gateway"]
              and "app.modules.learner_intelligence" in c["forbidden_modules"]]
    assert barred and {"app.modules.learn", "app.modules.adaptive"} <= set(
        barred[0]["forbidden_modules"])
    no_ai = [c for c in contracts if "app.modules.learner_intelligence" in c["source_modules"]]
    assert no_ai and "app.modules.ai_gateway" in no_ai[0]["forbidden_modules"]
