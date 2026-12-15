"""Policy settings owned by B3 (assignments, gradebook, spaced retrieval). Each asked "is it
needed?" first (ADR 0003). Defaults are the safe choice for children and the time-saving choice
for teachers.

Not settings (never): class rankings or leaderboards of marks, showing a pupil other pupils'
marks, class averages to parents, letting practice or retrieval answers count as marks
(`practice_as_evidence`), late penalties applied by code without the teacher.
"""

from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})
ASC = AS | {Level.CLASS}

RETRIEVAL_METHOD_VERSION = "retrieval-v1"

# ---- assignments ------------------------------------------------------------------------------

HOMEWORK_DAILY_MINUTES = register(SettingDef(
    key="assignments.homework_daily_minutes", type=int, default=60, minimum=15, maximum=180,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B3",
    description="Most homework minutes due on one school day for one pupil, added up across all "
                "their classes from the teachers' estimates. Protects sleep and family time."))

HOMEWORK_OVER_LIMIT = register(SettingDef(
    key="assignments.homework_over_limit", type=str, default="block", choices=("block", "warn"),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B3",
    description="What happens when new homework would take a pupil past the daily minutes: "
                "'block' asks the teacher to pick another due day; 'warn' publishes and shows "
                "the teacher which pupils are over."))

ACCEPT_LATE = register(SettingDef(
    key="assignments.accept_late", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="Pupils may hand in after the due time (until the teacher's late limit, if any). "
                "Late work is marked late by server time; Rasikh never takes marks off by "
                "itself."))

FILE_UPLOADS = register(SettingDef(
    key="assignments.pupil_file_uploads", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B3",
    description="Pupils may attach files (photos of work, documents) to a submission. Files are "
                "kept in the Doha-region store and erased with the pupil's other data."))

POINTS_AFTER_NEXT_STEPS = register(SettingDef(
    key="assignments.points_after_next_steps", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="Pupils see their points only after they have answered their next steps. "
                "Comments read before marks are acted on more (Butler 1988; EEF feedback "
                "guidance)."))

# ---- gradebook --------------------------------------------------------------------------------

MASTERY_BAR = register(SettingDef(
    key="gradebook.mastery_bar_percent", type=int, default=80, minimum=50, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="The share of a standard's marks a pupil needs before the class moves on without "
                "them. Pupils below it are suggested for a catch-up group. The teacher sets it "
                "for their class."))

ENRICHMENT_BAR = register(SettingDef(
    key="gradebook.enrichment_bar_percent", type=int, default=90, minimum=70, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="Pupils at or above this share of a standard's marks are suggested for an "
                "enrichment group (MOE-8). Never lower than the mastery bar. A teaching plan, "
                "never a label shown to pupils or parents."))

PUPILS_SEE_MARKS = register(SettingDef(
    key="gradebook.pupils_see_marks", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="Pupils see their own released marks. Never other pupils' marks, averages or "
                "ranks."))

PARENTS_SEE_MARKS = register(SettingDef(
    key="gradebook.parents_see_marks", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B3",
    description="Linked parents see their own child's released marks and next steps. Never class "
                "averages or other children."))

# ---- spaced retrieval -------------------------------------------------------------------------

RETRIEVAL_WEEKLY = register(SettingDef(
    key="retrieval.weekly_sets", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B3",
    description="Each week Rasikh proposes a short recall quiz per subject from what the class "
                "was taught one, two, four and eight weeks before (retrieval-v1). Low stakes: "
                "never marked, never reported."))

RETRIEVAL_SIZE = register(SettingDef(
    key="retrieval.standards_per_set", type=int, default=4, minimum=2, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="B3",
    description="Most standards in one weekly recall quiz."))

RETRIEVAL_AUTO_PUBLISH = register(SettingDef(
    key="retrieval.auto_publish", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="B3",
    description="Publish the proposed weekly quiz to pupils without the teacher's tap. Off: the "
                "teacher publishes or skips it."))

RETRIEVAL_METHOD = register(SettingDef(
    key="retrieval.method", type=str, default=RETRIEVAL_METHOD_VERSION,
    choices=(RETRIEVAL_METHOD_VERSION,),
    setting_class=SettingClass.MEASUREMENT, levels=AS, owner="B3", effect=Effect.NEXT_PERIOD,
    description="How weekly recall quizzes are chosen. Approved versions only."))
