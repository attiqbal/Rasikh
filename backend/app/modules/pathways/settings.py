"""Policy settings owned by the learner pathways. Each asked "is it needed?" first (ADR 0003).

Never settings: ranking pupils on their pathway, comparing one pupil's route with another's,
streaks or points, letting practice make a standard secure, or closing a step to a pupil.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}

ENABLED = register(SettingDef(
    key="pathways.enabled", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="pathways",
    description="Each pupil has a learning pathway through their class's standards, moving on "
                "by mastery, with live progress for the pupil, teacher and (if allowed) "
                "parents."))

SECURE_PERCENT = register(SettingDef(
    key="pathways.secure_percent", type=int, default=80, choices=(70, 75, 80, 85, 90),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="pathways",
    description="A standard is secure when the latest reported results (teacher, supervised, "
                "oral or project; never practice) average at least this share."))

MIN_REPORTED = register(SettingDef(
    key="pathways.min_reported_results", type=int, default=2, choices=(1, 2, 3),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="pathways",
    description="How many reported results a standard needs before it can be secure. Two by "
                "default: one good day is not yet mastery."))

NEXT_STEPS = register(SettingDef(
    key="pathways.next_steps", type=int, default=3, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="pathways",
    description="How many next steps a pupil is shown at once. Few, so the pupil knows what "
                "to do now."))

PARENTS_SEE = register(SettingDef(
    key="pathways.parents_see", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="pathways",
    description="Parents see their own child's pathway and live progress, in the same words "
                "the pupil sees. No marks, no comparison with other pupils."))
