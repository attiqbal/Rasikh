"""Policy settings (WS0): five levels, lock and range from above, setting classes, the
"locally configured" stamp, things that are never settings, and the wellbeing gate."""

from uuid import uuid4

import pytest

from app.modules.policy import catalogue
from app.modules.policy.registry import (
    REGISTRY,
    Effect,
    Registry,
    RegistryError,
    SettingClass,
    SettingDef,
)
from app.modules.policy.resolve import ChangeRefused, SettingRecord, check_change, resolve
from app.modules.policy.stamp import LOCAL_STAMP, effective
from app.modules.tenancy.scopes import Level

N, R, S, C = Level.NATION, Level.REGION, Level.SCHOOL, Level.CLASS
ALL = frozenset({N, R, S, C})


def rec(level: Level, value: object = None, **kw: object) -> SettingRecord:
    return SettingRecord(level=level, scope_id=uuid4(), value=value, **kw)  # type: ignore[arg-type]


@pytest.fixture
def reg() -> Registry:
    r = Registry()
    r.register(SettingDef(key="t.minutes", type=int, default=20, minimum=5, maximum=60,
                          setting_class=SettingClass.DISPLAY, levels=ALL, owner="test",
                          description=""))
    r.register(SettingDef(key="t.bands", type=str, default="b8-v1", choices=("b8-v1", "b6-v1"),
                          setting_class=SettingClass.MEASUREMENT, effect=Effect.NEXT_PERIOD,
                          levels=ALL, owner="test", description=""))
    r.register(SettingDef(key="t.allowed", type=bool, default=False,
                          setting_class=SettingClass.DISPLAY, levels=frozenset({N, R}),
                          owner="test", description=""))
    r.register(SettingDef(key="t.on", type=bool, default=False, requires="t.allowed",
                          setting_class=SettingClass.DISPLAY, levels=frozenset({S}),
                          owner="test", description=""))
    return r


def test_default_when_nothing_set(reg: Registry) -> None:
    out = resolve("t.minutes", [], registry=reg)
    assert (out.value, out.source, out.locked_at) == (20, Level.PLATFORM, None)


def test_lowest_level_wins(reg: Registry) -> None:
    out = resolve("t.minutes", [rec(N, 30), rec(S, 25), rec(C, 15)], registry=reg)
    assert (out.value, out.source) == (15, C)


def test_lock_from_above_stops_lower_values(reg: Registry) -> None:
    out = resolve("t.minutes", [rec(R, 30, locked=True), rec(S, 25), rec(C, 15)], registry=reg)
    assert (out.value, out.source, out.locked_at) == (30, R, R)
    assert len(out.ignored) == 2
    with pytest.raises(ChangeRefused, match="locked at REGION"):
        check_change("t.minutes", S, 25, [rec(R, 30, locked=True)], registry=reg)


def test_range_from_above_narrows(reg: Registry) -> None:
    above = [rec(N, minimum=10, maximum=30)]
    assert resolve("t.minutes", [*above, rec(S, 45)], registry=reg).value == 20
    assert resolve("t.minutes", [*above, rec(S, 25)], registry=reg).value == 25
    with pytest.raises(ChangeRefused, match="outside the range"):
        check_change("t.minutes", S, 45, above, registry=reg)
    check_change("t.minutes", S, 25, above, registry=reg)


def test_own_range_and_type_enforced(reg: Registry) -> None:
    with pytest.raises(ChangeRefused):
        check_change("t.minutes", S, 90, [], registry=reg)
    with pytest.raises(ChangeRefused):
        check_change("t.minutes", S, True, [], registry=reg)  # bool is not an int here


def test_level_permissions(reg: Registry) -> None:
    with pytest.raises(ChangeRefused, match="SCHOOL may not set"):
        check_change("t.allowed", S, True, [], registry=reg)
    out = resolve("t.allowed", [rec(S, True)], registry=reg)
    assert out.value is False and out.ignored


def test_measurement_local_change_is_stamped(reg: Registry) -> None:
    national = resolve("t.bands", [rec(N, "b6-v1")], registry=reg)
    local = resolve("t.bands", [rec(N, "b6-v1"), rec(S, "b8-v1")], registry=reg)
    assert not national.locally_configured and local.locally_configured
    assert effective([national]).stamp is None
    assert effective([local]).stamp == LOCAL_STAMP
    with pytest.raises(ChangeRefused):
        check_change("t.bands", S, "my-own-bands", [], registry=reg)  # only approved profiles


def test_measurement_settings_need_profiles_and_next_period() -> None:
    r = Registry()
    with pytest.raises(RegistryError, match="approved profiles"):
        r.register(SettingDef(key="t.cut", type=int, default=1, effect=Effect.NEXT_PERIOD,
                              setting_class=SettingClass.MEASUREMENT, levels=ALL, owner="t",
                              description=""))
    with pytest.raises(RegistryError, match="next period"):
        r.register(SettingDef(key="t.cut", type=str, default="a", choices=("a",),
                              setting_class=SettingClass.MEASUREMENT, levels=ALL, owner="t",
                              description=""))


@pytest.mark.parametrize("key", ["display.leaderboard", "school.public_rank_on",
                                 "report.practice_as_evidence", "wellbeing.wellbeing_export"])
def test_never_settings_are_refused(key: str) -> None:
    with pytest.raises(RegistryError, match="cannot be a setting"):
        Registry().register(SettingDef(key=key, type=bool, default=False, levels=ALL, owner="t",
                                       setting_class=SettingClass.DISPLAY, description=""))


def test_requires_gate(reg: Registry) -> None:
    school_on = [rec(S, True)]
    assert resolve("t.on", school_on, registry=reg).value is False
    permitted = {"t.allowed": [rec(N, True)]}
    assert resolve("t.on", school_on, registry=reg, others=permitted).value is True


def test_effective_fingerprint_is_stable(reg: Registry) -> None:
    a = effective([resolve("t.minutes", [], registry=reg), resolve("t.bands", [], registry=reg)])
    b = effective([resolve("t.bands", [], registry=reg), resolve("t.minutes", [], registry=reg)])
    assert a.fingerprint == b.fingerprint and a.values == b.values


def test_catalogue_safe_defaults() -> None:
    assert catalogue.LANGUAGE_DEFAULT.default == "ar"
    assert catalogue.CHECKIN_PERMITTED.default is False
    assert catalogue.CHECKIN_ENABLED.default is False
    assert catalogue.QUIET_START.default == 20 and catalogue.QUIET_END.default == 7
    # A school cannot switch the wellbeing check-in on without its authority's permission.
    assert resolve("wellbeing.checkin_enabled", [rec(S, True)]).value is False
    for d in REGISTRY:
        assert Level.PLATFORM not in d.levels


def test_loader_registers_catalogue() -> None:
    from app.modules.policy.loader import load

    load()
    assert "wellbeing.quiet_hours_start" in REGISTRY
