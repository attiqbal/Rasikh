"""Policy settings owned by WS12 (thinking skills). Each one asked "is it needed?" first (ADR 0003).

The authority, then the school, then the class decide how often pupils reflect, whether they may
type their own notes, and who sees what (Atif, 6 Dec: configurable, not hard-coded). Defaults are
the safe choice for under-13s: tap-to-choose prompts only, no typed notes, nothing to parents.

Not settings (never): thinking scores, IQ or ability labels, learning styles, brain-training
drills, ranks or leaderboards of reflections, sending reflections to an AI.
"""

from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level
from app.modules.thinking_skills.spacing import METHOD_VERSION as SPACING_VERSION

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})
ASC = AS | {Level.CLASS}

NOTES_MIN_GRADE_FLOOR = 7  # typed notes are never offered below grade 7 (about age 12)

REFLECTION_PROMPTS = register(SettingDef(
    key="thinking.reflection_prompts", type=str, default="weekly",
    choices=("off", "weekly", "each_practice"),
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS12",
    description="How often pupils are offered the two-tap plan before practice and review after "
                "it (EEF plan, monitor, evaluate). Always skippable; never blocks practice."))

REFLECTION_NOTES = register(SettingDef(
    key="thinking.reflection_notes", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS12",
    description="Pupils from `thinking.reflection_notes_min_grade` up may add a short typed note "
                "(at most 280 characters) to a reflection. Off by default: younger pupils only "
                "tap choices, so no free text about a child is collected."))

NOTES_MIN_GRADE = register(SettingDef(
    key="thinking.reflection_notes_min_grade", type=int, default=8,
    minimum=NOTES_MIN_GRADE_FLOOR, maximum=12,
    choices=tuple(range(NOTES_MIN_GRADE_FLOOR, 13)),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS12",
    description="Lowest grade that may type reflection notes when they are switched on. Never "
                "below grade 7."))

TEACHER_SEES = register(SettingDef(
    key="thinking.teacher_sees_reflections", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS12",
    description="Teachers see each pupil's reflections (choices and any notes) so they can "
                "coach strategies. Off: teachers see class totals only."))

PARENTS_SEE = register(SettingDef(
    key="thinking.parents_see_reflections", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS12",
    description="Parents see their own child's reflection choices (never typed notes). Off by "
                "default."))

CALIBRATION = register(SettingDef(
    key="thinking.calibration_feedback", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS12",
    description="Pupils see how well their 'sure / think / guess' marks match their results "
                "(calibration-v1). Needs loop.ask_confidence. Pupils only; never a score."))

CALIBRATION_MIN = register(SettingDef(
    key="thinking.calibration_min_answers", type=int, default=20, minimum=10, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS12",
    description="Marked practice answers needed before the calibration message says anything "
                "about the pupil's answers."))

RECALL = register(SettingDef(
    key="thinking.recall_warmup", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS12",
    description="Pupils see a short spaced-recall warm-up: standards they secured earlier that "
                "are due to come back (spacing-v1)."))

RECALL_ITEMS = register(SettingDef(
    key="thinking.recall_standards", type=int, default=3, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS12",
    description="Most standards in one recall warm-up."))

SPACING_METHOD = register(SettingDef(
    key="thinking.spacing_method", type=str, default=SPACING_VERSION,
    choices=(SPACING_VERSION,),
    setting_class=SettingClass.MEASUREMENT, levels=AS, owner="WS12", effect=Effect.NEXT_PERIOD,
    description="The spaced-recall method. Approved versions only. Never reported evidence."))

ROUTINES = register(SettingDef(
    key="thinking.routines", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS12",
    description="Teachers can plan and log thinking routines (enquiry circle, predict-observe-"
                "explain, logic puzzles and others) from Rasikh's library for their class."))
