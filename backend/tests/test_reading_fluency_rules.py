"""P5 reading fluency: pure rules (scoring, benchmarks, probe bank). No database."""

import pytest

from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY
from app.modules.reading_fluency import benchmarks, probes, scoring
from app.modules.reading_fluency.benchmarks import Band, Kind
from app.modules.standards.provenance import Provenance


def _m(attempted: int, errors: set[int], seconds: float = 60, n: int = 50) -> scoring.Marking:
    return scoring.Marking(n, attempted, frozenset(errors), seconds, 60)


def test_correct_per_minute_and_accuracy() -> None:
    s = scoring.score(_m(30, {1, 4, 9}))
    assert (s.correct, s.per_minute, s.accuracy, s.method) == (27, 27.0, 0.9, "fluency-v1")


def test_finishing_early_uses_the_shorter_time() -> None:
    s = scoring.score(_m(45, set(), seconds=45, n=45))
    assert s.per_minute == 60.0


def test_time_is_capped_at_the_limit() -> None:
    assert scoring.score(_m(30, set(), seconds=95)).seconds == 60


def test_discontinue_rule_scores_zero() -> None:
    s = scoring.score(_m(10, set(range(10))))
    assert s.discontinued and s.per_minute == 0 and s.correct == 0


def test_errors_must_be_on_items_reached() -> None:
    with pytest.raises(scoring.ScoringRefused):
        scoring.score(_m(10, {12}))
    with pytest.raises(scoring.ScoringRefused):
        scoring.score(_m(51, set()))


def test_a_mis_press_is_not_a_result() -> None:
    with pytest.raises(scoring.ScoringRefused):
        scoring.score(_m(3, set(), seconds=2))


def test_only_questions_on_the_part_read_are_asked() -> None:
    asked = scoring.questions_to_ask([7, 14, 25, 34, 30], attempted=26)
    assert asked == [0, 1, 2]
    assert scoring.comprehension(asked, frozenset({0, 2})) == (2, 3)
    with pytest.raises(scoring.ScoringRefused):
        scoring.comprehension(asked, frozenset({4}))


def test_bands_are_words_against_a_benchmark_and_accuracy_comes_first() -> None:
    p = benchmarks.PLACEHOLDER
    assert p.band(Kind.PASSAGE, 2, 50, 0.97) is Band.ON_TRACK
    assert p.band(Kind.PASSAGE, 2, 30, 0.95) is Band.DEVELOPING
    assert p.band(Kind.PASSAGE, 2, 20, 0.95) is Band.NEEDS_SUPPORT
    # Fast but inaccurate: accuracy first.
    assert p.band(Kind.PASSAGE, 2, 80, 0.8) is Band.NEEDS_SUPPORT
    assert benchmarks.next_step(Kind.PASSAGE, Band.NEEDS_SUPPORT, 0.8, p) == \
        benchmarks.ACCURACY_FIRST
    assert p.band(Kind.PASSAGE, 0, 50, 1.0) is None  # no KG passage benchmark


def test_every_not_on_track_band_has_a_next_step() -> None:
    for kind in Kind:
        for band in (Band.DEVELOPING, Band.NEEDS_SUPPORT):
            step = benchmarks.next_step(kind, band, 1.0, benchmarks.PLACEHOLDER)
            assert step and all(step)


def test_placeholder_profile_is_labelled() -> None:
    assert benchmarks.PLACEHOLDER.provenance is Provenance.PLACEHOLDER


def test_bank_loads_with_paired_forms_for_every_kind_and_grade() -> None:
    bank = probes.bank()
    assert {p.kind for p in bank.values()} == set(Kind)
    for kind in Kind:
        grades = {g for p in bank.values() if p.kind is kind for g in p.grades}
        assert grades, kind
    assert all(p.provenance is Provenance.PLACEHOLDER for p in bank.values())
    assert any(p.questions for p in bank.values() if p.kind is Kind.PASSAGE)


def test_forms_alternate() -> None:
    assert probes.choose(Kind.WORDS, 2, None).form == "A"
    assert probes.choose(Kind.WORDS, 2, "A").form == "B"
    assert probes.choose(Kind.WORDS, 2, "B").form == "A"
    with pytest.raises(probes.ProbeError):
        probes.choose(Kind.PASSAGE, 0, None)


def test_bank_refuses_a_kind_without_both_forms() -> None:
    data = {"set_name": "t", "provenance": "placeholder", "probes": [
        {"key": "x", "kind": "words", "grades": [1], "form": "A", "time_limit_s": 60,
         "items": ["a", "b"]}]}
    with pytest.raises(probes.ProbeError):
        probes.parse(data)


def test_audio_is_off_by_default_and_needs_authority_permission() -> None:
    loader.load()
    assert REGISTRY.get("fluency.audio_recording_permitted").default is False
    enabled = REGISTRY.get("fluency.audio_recording_enabled")
    assert enabled.default is False and enabled.requires == "fluency.audio_recording_permitted"
    assert REGISTRY.get("fluency.audio_retention_days").maximum == 90
