"""Settings owned by WS3 (schools). Before adding one, ask whether it is needed (ADR 0003).

Real pupils and retention: see the settings at the end. Their defaults are the safe choice
(off, parent consent in the app, short retention); legal advice may change the defaults.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

JOIN_CODE_DAYS = register(SettingDef(
    key="schools.join_code_days", type=int, default=7, minimum=1, maximum=30,
    setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="WS3",
    description="How many days a class join code works before it expires."))

# ---- real pupils, including under-13s (Atif, 7 Dec 2026: allow them, as safely as possible) ----
# Children's data is personal data of a special nature under Qatar's PDPPL (Law 13 of 2016), which
# needs the competent department's permission before processing. The authority switches this on
# only once that permission is in place for its schools; every switch is audited with a reason.
REAL_PUPILS_PERMITTED = register(SettingDef(
    key="pupils.real_pupils_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=frozenset({Level.NATION, Level.REGION}),
    owner="WS3",
    description="Authority confirms the permission to process children's data is in place and "
                "lets its schools enrol real pupils (of any age, including under 13)."))

REAL_PUPILS_ENABLED = register(SettingDef(
    key="pupils.real_pupils_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=frozenset({Level.SCHOOL}), owner="WS3",
    requires="pupils.real_pupils_permitted",
    description="The school's switch to enrol real pupils. Works only once its authority "
                "permits it. Each real pupil still needs a parent's consent before signing in."))

CONSENT_METHOD = register(SettingDef(
    key="pupils.consent_method", type=str, default="parent_in_app",
    choices=("parent_in_app", "school_form"), setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="WS3",
    description="How a parent's consent is recorded: the linked parent confirms in the app "
                "(default), or the school may also attest that it holds a signed consent form."))

# Rasikh is not the school's record of a pupil (that stays in the school's own system), so the
# safest default is short: a departed pupil's data is erased 90 days after they leave. Pending
# legal advice; an authority may lock a different value for its schools.
RETENTION_DAYS = register(SettingDef(
    key="privacy.pupil_retention_days_after_leaving", type=int, default=90, minimum=30,
    maximum=730, setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="WS3",
    description="Days a pupil's data is kept after they leave the school (or after a parent "
                "withdraws consent, it is erased at the next nightly run instead)."))

# No AI on pupils' data unless the school (or its authority) opts in. Pupils are children, many
# under 13; AI help (tutor chat, AI-drafted feedback) reads what they write. Default off.
AI_HELP = register(SettingDef(
    key="pupils.ai_help_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="WS3",
    description="Whether a school's pupils may use AI help (tutor chat, AI-drafted feedback). "
                "Off by default; deterministic practice and marking work without it."))
