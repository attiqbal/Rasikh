"""WS6 readiness rules without a database: readiness-v1, the pathway catalogue and the settings.

Readiness is guidance from supervised checks, never a prediction of a certificate score."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.learning_loop import bands
from app.modules.learning_loop.evidence import PracticeIsNotEvidence
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, RegistryError, SettingClass, SettingDef, register
from app.modules.readiness import method, pathways
from app.modules.readiness.method import Checked, Guidance, ScopeStandard, Status
from app.modules.tenancy.scopes import Level

T = datetime(2026, 10, 1, 6, 0, tzinfo=UTC)
P = bands.PLACEHOLDER_8
SCOPE = [ScopeStandard(uuid.uuid4(), f"MA.G12S.01.0{i}", 12, None) for i in range(1, 9)]


def _r(s: ScopeStandard, band: int | None, *, at: datetime = T, low_n: bool = False,
       tier: str = "school_check") -> Checked:
    return Checked(s.id, uuid.uuid4(), at, tier, band, band is not None and band > 6, low_n,
                   P.key)


def _assess(results: list[Checked], pct: int = 30) -> method.SubjectReadiness:
    return method.assess("maths", [12], "scientific", SCOPE, results, P,
                         min_checked_percent=pct)


def test_statuses_come_from_the_latest_supervised_result() -> None:
    s = SCOPE
    out = _assess([_r(s[0], 1), _r(s[1], 7), _r(s[1], 2, at=T + timedelta(days=30)),
                   _r(s[2], 5), _r(s[3], None, low_n=True)])
    by = {x.code: x.status for x in out.standards}
    assert by[s[0].code] is Status.SECURE
    assert by[s[1].code] is Status.SECURE  # the re-check a month later wins
    assert by[s[2].code] is Status.WORKING_TOWARDS  # a focus band (5 and below)
    assert by[s[3].code] is Status.TOO_FEW_ANSWERS
    assert out.counts == {"secure": 2, "working_towards": 1, "too_few_answers": 1,
                          "not_checked": 4}
    assert out.method_version == "readiness-v1" and out.profile_keys == (P.key,)


def test_guidance_labels_describe_the_standards_checked() -> None:
    s = SCOPE
    assert _assess([_r(s[0], 1)]).guidance is Guidance.NOT_ENOUGH_EVIDENCE  # 1 of 8
    assert _assess([_r(x, 1) for x in s[:3]]).guidance is Guidance.SECURE_SO_FAR
    four = [_r(x, 1) for x in s[:3]] + [_r(s[3], 7)]
    assert _assess(four).guidance is Guidance.MOSTLY_SECURE  # 1 in 4 being worked on
    assert _assess([_r(x, 1) for x in s[:2]] + [_r(s[2], 7)]).guidance is \
        Guidance.NEEDS_SUPPORT
    # The evidence threshold is a school setting.
    assert _assess([_r(x, 1) for x in s[:3]], pct=50).guidance is Guidance.NOT_ENOUGH_EVIDENCE


def test_next_steps_put_standards_being_worked_on_first_then_unchecked_ones() -> None:
    s = SCOPE
    out = _assess([_r(s[0], 1), _r(s[5], 6), _r(s[6], 8)])
    assert [x["code"] for x in out.next_steps] == [s[6].code, s[5].code, s[1].code]
    assert [x["why"] for x in out.next_steps] == ["working_towards", "working_towards",
                                                   "plan_a_check"]


def test_practice_never_reaches_the_method() -> None:
    with pytest.raises(PracticeIsNotEvidence):
        _assess([_r(SCOPE[0], 1, tier="practice")])


def test_the_evidence_key_is_stable_and_changes_with_new_evidence() -> None:
    a = [_r(SCOPE[0], 1)]
    assert _assess(a).evidence_key == _assess(list(a)).evidence_key
    assert _assess(a).evidence_key != _assess([*a, _r(SCOPE[1], 2)]).evidence_key


def test_results_outside_the_scope_are_ignored() -> None:
    other = ScopeStandard(uuid.uuid4(), "MA.G12L.01.01", 12)
    assert _assess([_r(other, 1)]).counts["not_checked"] == len(SCOPE)


def test_the_output_has_no_score_percentage_or_prediction() -> None:
    out = _assess([_r(x, 1) for x in SCOPE[:4]])
    fields = set(method.SubjectReadiness.__dataclass_fields__) | set(out.counts)
    for word in ("score", "percent", "predict", "estimate", "rank", "probab"):
        assert not any(word in f for f in fields), word


# ---- the catalogue ------------------------------------------------------------------------------

def test_published_qu_bars_are_confirmed_with_sources() -> None:
    bars = pathways.catalogue().bars
    assert (bars["qu-general"]["min_school_average"], bars["qu-pharmacy"]["min_school_average"],
            bars["qu-medicine"]["min_school_average"]) == (75, 80, 90)
    assert all(bars[k]["verified"] and "qna.org.qa" in bars[k]["url"]
               for k in ("qu-general", "qu-pharmacy", "qu-medicine"))
    assert bars["qu-maths-placement"]["verified"] is False  # rules not found


def test_unconfirmed_rows_reach_staff_only_and_are_labelled() -> None:
    cat = pathways.catalogue()
    pupil = cat.view(audience="pupil")
    staff = cat.view(audience="staff")
    assert "qu-maths-placement" not in {b["id"] for b in pupil["entry_bars"]}
    assert not any("qu-maths-placement" in p["entry_bars"] for p in pupil["pathways"])
    placement = next(b for b in staff["entry_bars"] if b["id"] == "qu-maths-placement")
    assert placement["label"] == pathways.NOT_CONFIRMED
    assert pupil["guidance_only"] is True
    assert all(p["subject_mapping"] == "unofficial_mapping" for p in pupil["pathways"])
    assert cat.view(audience="pupil", show_bars=False)["entry_bars"] == []


def test_every_track_has_pathways_and_humanities_has_a_bridge_into_stem() -> None:
    cat = pathways.catalogue()
    for track in ("scientific", "humanities", "technological"):
        assert any(track in p["tracks"] for p in cat.pathways), track
    bridge = next(b for b in cat.raw["bridges"] if "humanities" in b["from_tracks"])
    stem = {p["id"] for p in cat.pathways if p["stem"]}
    assert set(bridge["opens"]) <= stem and bridge["verified"]


@pytest.mark.parametrize("bad", [
    lambda r: r["entry_bars"][0].update(url=None),
    lambda r: r["pathways"][0].update(entry_bars=["nope"]),
    lambda r: r["pathways"][0].update(tracks=["vocational"]),
    lambda r: r["pathways"][0].update(subjects=["astrology"]),
    lambda r: r["entry_bars"][0].update(min_school_average=750),
])
def test_the_catalogue_validator_refuses_broken_rows(bad) -> None:  # type: ignore[no-untyped-def]
    import copy
    raw = copy.deepcopy(pathways.catalogue().raw)
    bad(raw)
    with pytest.raises(Exception):  # noqa: B017 - CatalogueError or UnknownSubject
        pathways.validate(raw)


# ---- settings ------------------------------------------------------------------------------------

def test_readiness_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    keys = {d.key: d for d in REGISTRY if d.key.startswith("readiness.")}
    assert set(keys) == {"readiness.enabled", "readiness.from_grade",
                         "readiness.min_checked_percent", "readiness.parents_see",
                         "readiness.show_entry_bars", "readiness.stem_awareness_from_grade"}
    assert keys["readiness.parents_see"].default is False
    assert Level.SCHOOL not in keys["readiness.parents_see"].levels  # authority only
    assert keys["readiness.from_grade"].default == 11
    assert all(d.owner == "WS6" for d in keys.values())


def test_a_certificate_prediction_can_never_be_a_setting() -> None:
    with pytest.raises(RegistryError, match="never predicts"):
        register(SettingDef(key="readiness.certificate_prediction", type=bool, default=False,
                            setting_class=SettingClass.DISPLAY,
                            levels=frozenset({Level.SCHOOL}), owner="test",
                            description="must be refused"))


def test_the_public_pathways_endpoint_serves_confirmed_rows_only() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    body = TestClient(app).get("/api/v1/readiness/pathways").json()
    ids = {b["id"] for b in body["entry_bars"]}
    assert {"qu-general", "qu-pharmacy", "qu-medicine"} <= ids
    assert "qu-maths-placement" not in ids and "qu-foundation-english-waiver" not in ids
    assert body["guidance_only"] is True
