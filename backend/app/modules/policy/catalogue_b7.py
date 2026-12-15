"""Policy settings owned by B7 (supervised and oral evidence, school evidence pack). Each asked
"is it needed?" first (ADR 0003). Defaults are the safe choice."""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}

MAX_CHECKS = register(SettingDef(
    key="evidence.max_checks_per_pupil_per_week", type=int, default=5, minimum=1, maximum=10,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B7",
    description="Most supervised or oral checks a pupil is part of in seven days. More time "
                "learning, less time testing (principle 2)."))

PUPILS_SEE = register(SettingDef(
    key="evidence.pupils_see_teacher_evidence", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B7",
    description="Pupils see their teacher's latest judgement on each standard and the next "
                "step the teacher wrote. Staff notes are never shown."))

PARENTS_SEE = register(SettingDef(
    key="evidence.parents_see_teacher_evidence", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B7",
    description="Parents see what their child's pupil view shows of teacher evidence. Off by "
                "default; the weekly parent message already carries the teacher's words."))

PACK_MIN_PUPILS = register(SettingDef(
    key="evidence.pack_min_pupils", type=int, default=10, minimum=5, maximum=30,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B7",
    description="Fewest pupils behind a figure in the school evidence pack. Smaller groups "
                "show 'too few pupils to show', so no child can be picked out."))
