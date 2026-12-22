"""B7 pure rules: outcomes, follow-up, pack aggregates, minimum group size, practice left out,
the 16 criteria with gaps and the school's own 1-4 levels, and CSV safety."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.evidence_pack import pack, sections
from app.modules.evidence_pack.outcomes import (
    Explained,
    Judged,
    Kind,
    Outcome,
    follow_up,
    latest_by_standard,
    score,
)
from app.modules.reports import domains


@pytest.fixture(autouse=True)
def _no_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    """These are rules on plain rows: no database, so no stream's own section."""
    monkeypatch.setattr(sections, "_PROVIDERS", {})


T0 = datetime(2026, 10, 4, 6, 0, tzinfo=UTC)
S1, S2 = uuid.uuid4(), uuid.uuid4()


def _row(p: uuid.UUID, s: uuid.UUID, o: Outcome, days: int = 0, *, kind: Kind = Kind.IN_CLASS,
         reportable: bool = True, explained: Explained | None = None,
         grade: int = 5) -> pack.Row:
    return pack.Row(p, grade, "arabic", s, o, kind, T0 + timedelta(days=days), reportable,
                    explained)


def _self_review() -> dict[str, object]:
    rm = domains.load()
    return {"domains": [{"code": d.code, "criteria": [
        {"code": c.code, "en": c.en, "ar": c.ar,
         "rasikh_evidence": {k: {} for k in c.evidence}, "judgement": "", "actions": ""}
        for c in d.criteria]} for d in rm.domains]}


def _build(rows: list[pack.Row], *, events: list[pack.Event] = (),  # type: ignore[assignment]
           levels: dict[str, int] | None = None, min_n: int = 3) -> dict[str, object]:
    return pack.build(rows, roster={("arabic", 5): 4}, standards_in_grade={("arabic", 5): 10},
                      min_n=min_n, self_review=_self_review(),
                      connected=sections.build_all(None, uuid.uuid4(), 2026, min_n),  # type: ignore[arg-type]
                      header={"school": "A"}, cmap=pack.load_map(), events=events,
                      levels=levels)


def test_scores_are_fixed_and_absence_is_not_evidence() -> None:
    assert [score(o) for o in Outcome] == [1.0, 0.5, 0.0, None]


def test_latest_judgement_ignores_absence() -> None:
    p = uuid.uuid4()
    js = [Judged(p, S1, Outcome.NOT_YET, T0, Kind.IN_CLASS),
          Judged(p, S1, Outcome.ABSENT, T0 + timedelta(days=1), Kind.IN_CLASS)]
    assert latest_by_standard(js)[(p, S1)].outcome is Outcome.NOT_YET


def test_follow_up_counts_gaps_rechecked_and_moved_on() -> None:
    a, b, c = (uuid.uuid4() for _ in range(3))
    js = [Judged(a, S1, Outcome.NOT_YET, T0, Kind.IN_CLASS),
          Judged(a, S1, Outcome.SECURE, T0 + timedelta(days=5), Kind.ORAL),
          Judged(b, S1, Outcome.NOT_YET, T0, Kind.IN_CLASS),
          Judged(b, S1, Outcome.NOT_YET, T0 + timedelta(days=5), Kind.IN_CLASS),
          Judged(c, S1, Outcome.NOT_YET, T0, Kind.IN_CLASS)]
    f = follow_up(js)
    assert (f.not_yet, f.rechecked, f.moved_on) == (3, 2, 1)


def test_placeholder_results_never_enter_a_figure() -> None:
    ps = [uuid.uuid4() for _ in range(4)]
    rows = [_row(p, S1, Outcome.SECURE) for p in ps]
    rows += [_row(p, S2, Outcome.NOT_YET, reportable=False) for p in ps]
    out = _build(rows)
    sec = out["sections"]  # type: ignore[index]
    assert sec["supervised_outcomes"][0]["judgements"] == 4
    assert sec["supervised_outcomes"][0]["shares"]["secure"] == 1.0
    assert sec["supervised_coverage"][0]["standards_with_supervised_evidence"] == 1
    assert out["results_not_evidence"] == 4


def test_small_groups_are_hidden() -> None:
    ps = [uuid.uuid4() for _ in range(2)]
    out = _build([_row(p, S1, Outcome.SECURE) for p in ps], min_n=3)
    row = out["sections"]["supervised_outcomes"][0]  # type: ignore[index]
    assert row["hidden"] == "too_few_pupils" and row["shares"] is None and row["pupils"] is None


def test_practice_events_are_left_out_of_the_pack() -> None:
    """B0 contract: the pack filters with is_reported_evidence."""
    ps = [uuid.uuid4() for _ in range(3)]
    events = [pack.Event(p, "arabic", "practice") for p in ps]
    events += [pack.Event(p, "arabic", "teacher") for p in ps]
    out = _build([], events=events)
    rows = out["sections"]["reported_by_source"]  # type: ignore[index]
    assert rows[0]["by_source"]["teacher"] == 3
    assert "practice" not in rows[0]["by_source"]
    only_practice = _build([], events=[pack.Event(p, "arabic", "practice") for p in ps])
    assert only_practice["sections"]["reported_by_source"] == []  # type: ignore[index]


def test_all_16_criteria_are_laid_out_with_gaps_shown() -> None:
    out = _build([])
    crit = out["criteria"]  # type: ignore[index]
    assert out["criteria_count"] == 16 and len(crit) == 16
    codes = {c["code"] for c in crit}
    assert codes == {"1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "3.1", "3.2", "3.3",
                     "3.4", "4.1", "4.2", "4.3", "4.4", "4.5"}
    # Nothing recorded yet: every criterion is a gap, however many sections could speak to it.
    assert set(out["gaps"]) == codes  # type: ignore[arg-type]
    ps = [uuid.uuid4() for _ in range(4)]
    out = _build([_row(p, S1, Outcome.SECURE) for p in ps])
    crit = out["criteria"]  # type: ignore[index]
    gaps = set(out["gaps"])  # type: ignore[arg-type]
    assert "1.1" in gaps and "2.1" not in gaps and "3.2" not in gaps and "3.3" in gaps
    assert {c["code"] for c in crit if c["gap"]} == gaps


def test_the_school_rating_is_its_own_levels_averaged_never_a_prediction() -> None:
    out = _build([])
    assert out["school_rating"]["overall"] is None  # type: ignore[index]
    assert len(out["school_rating"]["criteria_without_level"]) == 16  # type: ignore[index]
    levels = {c: 3 for c in ("1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "3.1", "3.2",
                             "3.3", "3.4", "4.1", "4.2", "4.3", "4.4", "4.5")}
    levels["1.1"] = 4
    r = _build([], levels=levels)["school_rating"]
    assert r["overall"]["en"] == "Effective" and r["overall"]["passes"] is True  # type: ignore[index]
    assert r["domains"]["1"]["average"] == 3.25  # type: ignore[index]
    assert "Not a ministry judgement" in r["label_en"]  # type: ignore[index]
    low = _build([], levels=dict.fromkeys(levels, 1))["school_rating"]
    assert low["overall"]["en"] == "Ineffective" and not low["overall"]["passes"]  # type: ignore[index]


def test_band_edges_follow_the_published_scale() -> None:
    cmap = pack.load_map()
    assert pack.band_for(3.5, cmap)["en"] == "Very effective"
    assert pack.band_for(3.49, cmap)["en"] == "Effective"
    assert pack.band_for(2.0, cmap)["en"] == "Somewhat effective"
    assert pack.band_for(1.99, cmap)["en"] == "Ineffective"


def test_plan_has_20_sections_and_drafts_only_the_data_sections() -> None:
    ps = [uuid.uuid4() for _ in range(4)]
    out = _build([_row(p, S1, Outcome.SECURE) for p in ps])
    secs = out["school_plan"]["sections"]  # type: ignore[index]
    assert len(secs) == 20
    drafted = {s["code"] for s in secs if s["drafted_by_rasikh"]}
    assert drafted == {"8", "9", "10", "11", "12"}
    assert all(not s["rasikh_facts"] for s in secs if not s["drafted_by_rasikh"])
    s8 = next(s for s in secs if s["code"] == "8")
    assert any("Qatar history" in f["en"] for f in s8["rasikh_facts"])
    assert all(f["ar"] for s in secs for f in s["rasikh_facts"])


def test_nothing_is_sent_and_the_pack_says_the_school_submits() -> None:
    out = _build([])
    assert "Nothing is sent" in out["submission"]["en"]  # type: ignore[index]


def test_expected_sections_from_other_streams_show_as_not_connected() -> None:
    out = _build([])
    con = out["connected_sections"]  # type: ignore[index]
    assert con["b5.parent_messages"]["status"] == "not_connected"


def test_csv_cells_cannot_start_a_formula() -> None:
    assert pack._cell("=cmd()") == "'=cmd()" and pack._cell("-1") == "'-1"
    rows = list(pack.csv_rows(_build([])))  # type: ignore[arg-type]
    assert rows[0] == ["section", "subject", "grade", "figure", "value"]


def test_the_digest_is_stable_and_changes_with_content() -> None:
    a = {"x": 1, "y": "ع"}
    assert pack.digest(a) == pack.digest({"y": "ع", "x": 1})
    assert pack.digest(a) != pack.digest({"x": 2, "y": "ع"})


def test_the_map_can_never_be_official() -> None:
    data = {"provenance": "official", "sections": {}, "version": "x", "rating_map": "y",
            "label_en": "", "label_ar": "", "scale": {}}
    with pytest.raises(pack.BadCriteriaMap):
        pack.parse_map(data)
