"""Policy settings for teacher-approved AI feedback. Each one asked "is it needed?" (ADR 0003).

AI drafts use children's writing, which is special-category data under PDPPL, and Korea's 2025
compulsory AI textbooks were reversed within months after teachers pushed back. So AI is off by
default at every level: the authority must permit it, then a school (or a class) switches it on,
and even then each draft is asked for by a teacher, one piece of work at a time. Teachers can
always write feedback without AI.

Not settings (never): letting pupils see unreleased drafts, AI marks or bands, sending names or
ids to a model, training a model on pupils' work, AI feedback feeding attainment.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})

AI_PERMITTED = register(SettingDef(
    key="feedback.ai_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="WS13",
    description="Authority approval that lets schools use AI to draft feedback on pupils' "
                "written work. Off by default. Drafts are seen by the teacher only, who edits "
                "and releases them."))

AI_DRAFTS = register(SettingDef(
    key="feedback.ai_drafts_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS13",
    requires="feedback.ai_permitted",
    description="The school's (or a class's) switch for AI feedback drafts. Needs authority "
                "permission. Off by default; teachers still choose, piece by piece, whether to "
                "ask for a draft."))

DAILY_CAP = register(SettingDef(
    key="feedback.ai_drafts_per_class_per_day", type=int, default=40, minimum=5, maximum=200,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS13",
    description="Most AI drafts one class can ask for in a day (Doha time). Keeps cost and "
                "screen time in check; teachers can always write feedback themselves."))
