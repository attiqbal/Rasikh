"""Policy settings owned by WS9 (learner profile). Each one asked "is it needed?" first (ADR 0003).

Rasikh does not decide who sees a comparison: the authority, then the school, then the class
decide, within the safe defaults below (Atif, 6 Dec). Comparison rules change how results compare,
so they are measurement settings: approved values only, from the next period, and stamped
"locally configured" when set below national level (red-team C2).

Not settings (never): leaderboards, public ranks, other pupils' names, ability or IQ labels,
learning styles. Growth percentiles are not offered at all until a calibrated scale
(ability-rasch-v1) is approved: `GROWTH_METHOD` has no percentile choice to pick.
"""

from app.modules.learner_intelligence.mastery import METHOD_VERSION as MASTERY_VERSION
from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})
ASC = AS | {Level.CLASS}

MIN_GROUP_FLOOR = 5  # an authority may lower the minimum comparison group to 5, never below

PUPIL_PERCENTILE = register(SettingDef(
    key="profile.pupils_see_percentile", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS9",
    description="Pupils see where their current level sits in their comparison group, as a "
                "percentile. Off by default. Never other pupils' names or a rank list."))

PARENT_PERCENTILE = register(SettingDef(
    key="profile.parents_see_percentile", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS9",
    description="Parents see their own child's percentile in the comparison group. Off by "
                "default."))

MIDDLE_MARKER = register(SettingDef(
    key="profile.class_middle_marker", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS9",
    description="Pupils and parents see 'the middle of your group' as a marker on the same "
                "scale as their own level, only when the group is large enough."))

MIN_GROUP = register(SettingDef(
    key="profile.min_comparison_group", type=int, default=10,
    minimum=MIN_GROUP_FLOOR, maximum=40, choices=tuple(range(MIN_GROUP_FLOOR, 41)),
    setting_class=SettingClass.MEASUREMENT, levels=AS, owner="WS9",
    effect=Effect.NEXT_PERIOD,
    description="Smallest group any comparison is made in. It applies to the group actually "
                "compared (for example classmates who started at the same level); a smaller "
                "group falls back to progress against the pupil's own start. An authority may "
                "set it from 5 up; a school may only raise its authority's value."))

SCOPE = register(SettingDef(
    key="profile.comparison_scope", type=str, default="class_and_grade",
    choices=("class", "class_and_grade"),
    setting_class=SettingClass.MEASUREMENT, levels=AS, owner="WS9", effect=Effect.NEXT_PERIOD,
    description="Who a pupil is compared with: their class only, or their class and their grade "
                "in the same school. Never across schools, never across Arabic tracks, and "
                "only pupils who sat the same checks."))

GROWTH_METHOD = register(SettingDef(
    key="profile.growth_method", type=str, default="similar-start-v1",
    choices=("similar-start-v1",),
    setting_class=SettingClass.MEASUREMENT, levels=A, owner="WS9", effect=Effect.NEXT_PERIOD,
    description="How growth is compared. similar-start-v1: the pupil's growth beside the middle "
                "growth of classmates who started at the same level. Growth percentiles are "
                "added only with a calibrated scale (ability-rasch-v1), after the pilot."))

MASTERY_METHOD = register(SettingDef(
    key="profile.mastery_method", type=str, default=MASTERY_VERSION,
    choices=(MASTERY_VERSION,),
    setting_class=SettingClass.MEASUREMENT, levels=AS, owner="WS9", effect=Effect.NEXT_PERIOD,
    description="The study-aid mastery method behind focus choices. Approved versions only. "
                "Its estimates are never reported evidence."))

FOCUS_REFRESH = register(SettingDef(
    key="profile.focus_refresh", type=str, default="weekly", choices=("weekly", "fortnightly"),
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS9",
    description="How often Rasikh refreshes each pupil's focus standards. The number of focus "
                "standards is loop.focus_standards_per_pupil."))

TEACHER_APPROVES = register(SettingDef(
    key="profile.teacher_approves_focus", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS9",
    description="Pupils see Rasikh's focus suggestions only after the teacher approves them. "
                "Off by default; the teacher can change any focus at any time either way."))

SMALL_GROUPS = register(SettingDef(
    key="profile.small_groups", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS9",
    description="Besides class-level suggestions (what most of the class needs), suggest small "
                "groups of pupils who share a focus standard. Off by default (red-team review); "
                "the teacher approves or edits every group."))
