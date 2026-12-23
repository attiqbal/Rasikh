"""Settings owned by the safeguarding concern queue (Rasikh 2031, stream B6).

Who may see a case is mostly not a setting: the welfare team sees the queue, raisers see only
that their concern was received, authorities, parents and pupils never see cases. These settings
cover the choices schools and authorities reasonably make differently. Defaults are the safer,
narrower choice.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}

TRIAGE_HOURS_ROUTINE = register(SettingDef(
    key="safeguarding.triage_hours_routine", type=int, default=24, minimum=4, maximum=72,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="A routine concern shows as overdue if the welfare team has not triaged it "
                "within this many hours."))

TRIAGE_HOURS_URGENT = register(SettingDef(
    key="safeguarding.triage_hours_urgent", type=int, default=4, minimum=1, maximum=24,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="An urgent concern or a flag from Rasikh shows as overdue after this many "
                "hours. Concerns marked 'immediate danger' are due at once."))

LEADERS_SEE_CASES = register(SettingDef(
    key="safeguarding.leaders_see_cases", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="School leaders can open every case. Off by default: leaders see counts and "
                "overdue numbers only, and are given a case when they need to know. Turn on "
                "where the principal or deputy is the designated safeguarding lead but does "
                "not hold the welfare team role."))

GRANT_DAYS = register(SettingDef(
    key="safeguarding.access_grant_days", type=int, default=14, minimum=1, maximum=90,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="Days a need-to-know grant to one case lasts before it expires. The welfare "
                "team can revoke it sooner."))

RETENTION_YEARS = register(SettingDef(
    key="safeguarding.retention_years", type=int, default=7, minimum=1, maximum=25,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="Years a closed case is kept after closing, then deleted with its log. The "
                "authority should set this from Qatar law and its own guidance; a school may "
                "only keep cases longer if it records why (Qatar legal review pending)."))

RAISER_SEES_STATUS = register(SettingDef(
    key="safeguarding.raiser_sees_status", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="The member of staff who raised a concern can see whether it is still open or "
                "closed (never the notes or the outcome). Lets staff know they were heard."))

# Signature feature (BUILD_2031 "Features from the future"): small signals from different
# people about one pupil are joined into one pattern alert for the welfare lead. It counts and
# links; it never judges, scores or labels the pupil.
PATTERN_WINDOW = register(SettingDef(
    key="safeguarding.pattern_window_days", type=int, default=30, minimum=7, maximum=120,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="Concerns about the same pupil within this many days are read together for a "
                "pattern alert."))

PATTERN_MIN = register(SettingDef(
    key="safeguarding.pattern_min_signals", type=int, default=3, minimum=2, maximum=10,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="A pattern alert is raised when at least this many concerns about one pupil, "
                "from at least two different people or sources, fall inside the window."))

# MoEHE Student Protection and Care Policy in Private Schools and Kindergartens (circular 15 of
# 2025).
CONTACTS = register(SettingDef(
    key="safeguarding.contacts", type=str, default="qatar", choices=("qatar", "none"),
    setting_class=SettingClass.DISPLAY, levels=A, owner="B6",
    description="The child protection phone numbers shown to staff, pupils and families: the "
                "police, Sidra Medicine's child protection programme (S-CAP) and the Aman "
                "Centre. Turn off only where the authority gives its own numbers another way."))

PUPILS_CAN_ASK = register(SettingDef(
    key="safeguarding.pupils_can_ask", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B6",
    description="Pupils can tell the school's welfare team about a worry from their own home "
                "page. The ministry's policy (Art. 3-4) asks for a clear way for pupils to "
                "report abuse without fear, so only an authority can turn it off."))

OFFICER_SHOWN = register(SettingDef(
    key="safeguarding.officer_shown_to_families", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B6",
    description="Parents and pupils see the name and school phone of the student protection "
                "officer. Staff always see them."))
