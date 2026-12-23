"""Policy settings for questions that schools and authorities write (school_questions). Asked "is
it needed?" first (ADR 0003): a school with one teacher for a subject cannot have a second check.

Not settings (never): letting a question kept for checks appear in practice, showing one
school's questions to another, or changing a question pupils have already been given.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

SECOND_CHECK = register(SettingDef(
    key="questions.second_check", type=bool, default=True,
    setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="questions",
    description="A question reaches pupils only after a second member of staff has checked it. "
                "Switched off, the person who wrote it can publish it."))
