"""Cross-cutting settings owned by WS0. Other workstreams register theirs in their own module.

Before adding a setting, ask whether it is needed (ADR 0003). Defaults are the safe choice.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}

LANGUAGE_DEFAULT = register(SettingDef(
    key="language.default", type=str, default="ar", choices=("ar", "en"),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS0/WS1",
    description="Interface language a new pupil or parent sees first. Arabic first."))

LANGUAGE_PUPIL_SWITCH = register(SettingDef(
    key="language.pupils_can_switch", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS0/WS1",
    description="Whether pupils may switch the interface language themselves."))

# Low pressure (Netherlands): practice sessions are capped in length.
PRACTICE_CAP = register(SettingDef(
    key="wellbeing.practice_session_cap_minutes", type=int, default=30, minimum=10, maximum=60,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS0",
    description="After this many minutes of practice in one sitting, Rasikh suggests a break and "
                "ends the session. Separate from WS4's session length guide."))

# No notifications late in the evening. Hours are school-local (Asia/Qatar by default).
QUIET_START = register(SettingDef(
    key="wellbeing.quiet_hours_start", type=int, default=20, minimum=17, maximum=23,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS0",
    description="Hour (0-23, school-local) after which no notification is sent to pupils."))

QUIET_END = register(SettingDef(
    key="wellbeing.quiet_hours_end", type=int, default=7, minimum=5, maximum=9,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS0",
    description="Hour (0-23, school-local) before which no notification is sent to pupils."))

# Short wellbeing check-in (Netherlands). Sensitive data about children: off by default, a school
# may switch it on only once its authority permits it, and answers never leave the school or feed
# ratings or national figures (never-setting "wellbeing_export").
CHECKIN_PERMITTED = register(SettingDef(
    key="wellbeing.checkin_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="WS0",
    description="Authority approval that lets schools offer the wellbeing check-in."))

CHECKIN_ENABLED = register(SettingDef(
    key="wellbeing.checkin_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=frozenset({Level.SCHOOL}), owner="WS0",
    requires="wellbeing.checkin_permitted",
    description="The school's switch for the few-question pupil check-in (belonging, worry, "
                "sleep), shown to the class teacher and welfare team only. Built in Phase 2."))
