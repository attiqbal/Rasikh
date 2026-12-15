"""Settings owned by B1 (timetable, Rasikh 2031). Defaults are the safe choice (ADR 0003).

Qatar schools teach Sunday to Thursday; a school on another week sets its own days. Pupils and
parents see their timetable (subject, time, room); whether they also see the teacher's sign-in
name is a school's choice, off by default because staff are named by email until profiles carry
names.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

AS = frozenset({Level.NATION, Level.REGION, Level.SCHOOL})

# Weekdays use ISO numbers: 1 Monday ... 7 Sunday.
SCHOOL_DAY_SETS: dict[str, tuple[int, ...]] = {
    "sun_thu": (7, 1, 2, 3, 4),
    "mon_fri": (1, 2, 3, 4, 5),
    "sat_wed": (6, 7, 1, 2, 3),
}

SCHOOL_DAYS = register(SettingDef(
    key="timetable.school_days", type=str, default="sun_thu", choices=tuple(SCHOOL_DAY_SETS),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B1",
    description="The teaching days of the week: Sunday to Thursday (Qatar), Monday to Friday, "
                "or Saturday to Wednesday."))

WEEK_CYCLE = register(SettingDef(
    key="timetable.week_cycle", type=str, default="one_week", choices=("one_week", "two_week"),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B1",
    description="Whether the timetable repeats every week, or alternates week A and week B."))

FAMILIES_SEE_TEACHER = register(SettingDef(
    key="timetable.families_see_teacher", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B1",
    description="Whether pupils and parents see which teacher takes each lesson (their sign-in "
                "name). Off by default."))
