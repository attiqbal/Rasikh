"""Policy settings owned by B8 (continuity). Each one asked "is it needed?" first (ADR 0003).

Screen time for young children is capped by default (WHO and AAP guidance on young children's
screen time; Estonia's and Singapore's closure practice of short live contact plus self-paced
work). Not settings (never): who is unreachable is decided by deterministic rules, and a welfare
flag goes to people, never a label on the pupil.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
S = frozenset({Level.SCHOOL})

LIVE_KG3 = register(SettingDef(
    key="continuity.live_minutes_per_day_kg_3", type=int, default=60, minimum=20, maximum=120,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="During a closure, the most live-lesson minutes a day for KG to Grade 3. "
                "Lessons beyond it become self-paced sessions with a pack."))

LIVE_4_6 = register(SettingDef(
    key="continuity.live_minutes_per_day_4_6", type=int, default=120, minimum=30, maximum=180,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="During a closure, the most live-lesson minutes a day for Grades 4 to 6."))

LIVE_7_12 = register(SettingDef(
    key="continuity.live_minutes_per_day_7_12", type=int, default=180, minimum=60, maximum=300,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="During a closure, the most live-lesson minutes a day for Grades 7 to 12."))

SESSION_MAX = register(SettingDef(
    key="continuity.live_session_max_minutes", type=int, default=40, minimum=15, maximum=60,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="A timetabled lesson becomes a live lesson of at most this many minutes; the "
                "rest of the period is for self-paced work and a break from the screen."))

DEFAULT_PROVIDER = register(SettingDef(
    key="continuity.default_provider", type=str, default="none",
    choices=("none", "zoom", "teams", "meet"), setting_class=SettingClass.DISPLAY, levels=S,
    owner="B8",
    description="When a closure starts, create live-lesson links with this provider for every "
                "live session that has a teacher (the school must have connected it). 'none': "
                "teachers add their links."))

CUTOFF = register(SettingDef(
    key="continuity.reach_cutoff_hour", type=int, default=11, minimum=8, maximum=14,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="School-local hour after which a pupil the school has not heard from today "
                "appears on the class's follow-up list, so staff can phone the family."))

FLAG_DAYS = register(SettingDef(
    key="continuity.unreached_days_before_flag", type=int, default=2, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="After this many school days in a row with no contact during a closure, the "
                "welfare team gets a concern to follow up (a person decides what it means)."))
