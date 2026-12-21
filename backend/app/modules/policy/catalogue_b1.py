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

# The ministry's weekly-minutes rules (MOE-4). A national rule, so only authorities choose it.
MINUTES_RULES = register(SettingDef(
    key="timetable.minutes_rules", type=str, default="moehe_2027",
    choices=("moehe_2027", "none"), setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION}), owner="B1",
    description="Which weekly teaching-minutes rules the timetable is checked against: the "
                "ministry's 2027-28 rules (Arabic 120/300/270/240, Qatar History 45), or none."))

# ---- attendance (LIC-6, Law 25 of 2001 on compulsory education) ----
# On by default (Atif, 21 Dec 2026, decision D3): every school gets registers and absence notices
# from day one. A school that keeps its register in its own information system switches it off,
# so Rasikh never holds half a register. While it is on, the school gets the absence-notice workflow:
# the guardian is told when a child is absent without excuse, and, if it continues, a ministry
# notice is logged as due for the school to send. Day counts pending a Qatar lawyer's reading.
ATTENDANCE = register(SettingDef(
    key="attendance.enabled", type=bool, default=True, setting_class=SettingClass.DISPLAY,
    levels=AS, owner="B1",
    description="Whether the school takes the register in Rasikh (with guardian and ministry "
                "absence notices). On by default; switch off if the register is kept elsewhere."))

GUARDIAN_NOTICE_DAYS = register(SettingDef(
    key="attendance.guardian_notice_after_days", type=int, default=1, minimum=1, maximum=3,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B1",
    description="School days of absence without excuse, in a row, before the guardian is "
                "notified."))

MINISTRY_NOTICE_DAYS = register(SettingDef(
    key="attendance.ministry_notice_after_days", type=int, default=5, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B1",
    description="School days the absence continues after the guardian notice before a "
                "ministry notice is due (the law asks for it within a week)."))
