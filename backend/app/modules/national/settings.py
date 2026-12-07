"""Policy settings owned by WS10 (national view). Set by the nation (and some by a region);
schools cannot change how the nation measures or hides small groups (design: "the ministry
locks measurement")."""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

N = frozenset({Level.NATION})

MIN_PUPILS = register(SettingDef(
    key="national.min_pupils", type=int, default=10, minimum=5, maximum=50,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="Fewest pupils with results before a national or regional figure is shown. "
                "Smaller groups are hidden, and so is any figure that would reveal them."))

MIN_SCHOOLS = register(SettingDef(
    key="national.min_schools", type=int, default=3, minimum=2, maximum=10,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="Fewest schools in a figure above school level (region, curriculum, voucher "
                "group). Fewer schools and the figure is hidden, so no school is singled out."))

MIN_PARTICIPATION = register(SettingDef(
    key="national.min_participation_pct", type=int, default=80, minimum=50, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="Share of the roster that must sit the national check-in. Figures with lower "
                "participation are marked 'low participation: treat with care', not trusted."))

WEAK_STANDARD = register(SettingDef(
    key="national.weak_standard_reaching_pct", type=int, default=40, minimum=10, maximum=90,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="A standard is listed as a national gap when fewer than this share of pupils "
                "reach the expected band."))

GAP_POINTS = register(SettingDef(
    key="national.gap_points", type=int, default=15, minimum=5, maximum=40,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="Smallest difference (percentage points of pupils reaching the expected band) "
                "between a group and everyone else before it is listed as a gap, and only when "
                "the ranges do not overlap."))

REGION_SCHOOLS = register(SettingDef(
    key="national.region_school_list", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=N, owner="WS10",
    description="Let region supervisors see the schools in their area by name with trend and "
                "range, in name order and never ranked, to decide where support visits go. "
                "Schools below the minimum number of pupils are shown without figures."))
