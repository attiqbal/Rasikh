"""Settings for the teacher-controlled AI layer (B9). Each asked "is it needed?" (ADR 0003).

D4 (Atif, 15 Dec 2026): the teacher can allow or restrict AI for their class; pupil AI works
only inside set tasks, hints before answers, no open chat under 13; authorities can tighten.
So everything here is off by default and only an authority can loosen the pupil rules:
- the authority permits pupil AI (`ai.pupil_ai_permitted`), the school switches it on (the
  existing `pupils.ai_help_enabled`), then each teacher allows it per class and per feature
  (a teacher control, not a setting: see `models.ClassControl`);
- pupils below `ai.pupil_min_grade` never meet AI (grade stands in for age; Grade 8 pupils are
  13 or 14);
- a parent's yes is needed per pupil by default (PDPPL Article 16-17, children's data);
- the copilot (teacher drafts) has its own authority permission and school switch.
Early-warning settings are in `early_warning/settings.py`.

Not settings (never): open chat for pupils, AI that gives final answers in a set task, AI marks
or bands, sending names or ids to a model, training a model on pupils' words, early-warning
flags shown to pupils or parents or leaving the school, ranking pupils by risk.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
S = frozenset({Level.SCHOOL})
AS = A | S

PUPIL_AI_PERMITTED = register(SettingDef(
    key="ai.pupil_ai_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="Authority approval for pupil-facing AI (hints inside set tasks and answers "
                "about a lesson, with citations). Off by default. Schools then switch AI help "
                "on, and teachers allow it class by class."))

PUPIL_MIN_GRADE = register(SettingDef(
    key="ai.pupil_min_grade", type=int, default=8, minimum=4, maximum=12,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="Lowest grade whose pupils may use pupil-facing AI. Grade 8 (age 13 to 14) by "
                "default, so no pupil under 13 meets AI. Only an authority may change it."))

PUPIL_PARENT_CONSENT = register(SettingDef(
    key="ai.pupil_needs_parent_consent", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="A pupil may use AI hints and lesson answers only after a parent has said yes "
                "for that pupil. On by default; a parent can withdraw at any time."))

COPILOT_PERMITTED = register(SettingDef(
    key="ai.copilot_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="Authority approval for the teacher copilot (AI drafts of lesson plans, "
                "differentiated tasks and parent messages, which the teacher edits). Off by "
                "default."))

COPILOT_ENABLED = register(SettingDef(
    key="ai.copilot_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=S, owner="B9", requires="ai.copilot_permitted",
    description="The school's switch for the teacher copilot. Needs authority approval."))

HINTS_PER_DAY = register(SettingDef(
    key="ai.tutor_hints_per_pupil_per_day", type=int, default=15, minimum=3, maximum=40,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B9",
    description="Most AI hints one pupil can ask for in a day (Doha time). After that, the "
                "teacher's own hints and fixed hints still show."))

QUESTIONS_PER_DAY = register(SettingDef(
    key="ai.lesson_questions_per_pupil_per_day", type=int, default=10, minimum=3, maximum=30,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B9",
    description="Most questions about lessons one pupil can ask the AI in a day."))

DRAFTS_PER_DAY = register(SettingDef(
    key="ai.copilot_drafts_per_teacher_per_day", type=int, default=30, minimum=5, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B9",
    description="Most copilot drafts one teacher can ask for in a day. Keeps cost in check."))

SAFETY_HELPLINE = register(SettingDef(
    key="ai.safety_helpline", type=str, default="aman_919", choices=("aman_919", "none"),
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="Helpline named in the fixed reply a pupil sees when the safety screen flags "
                "their words, after 'talk to a trusted adult' and 999. aman_919: the AMAN "
                "Centre's free, confidential 24-hour line for children. none: 999 and trusted "
                "adults only. The welfare team is told either way."))

LOG_DAYS = register(SettingDef(
    key="ai.pupil_log_days", type=int, default=180, minimum=30, maximum=365,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B9",
    description="Days a pupil's AI hint and lesson-question logs are kept for their teacher, "
                "then deleted."))

# Read by key, owned by WS13 (feedback): the authority's record that it holds PDPPL permission to
# process children's data outside Qatar. Without it, pupil AI works only with a model in Qatar.
TRANSFER_PERMITTED_KEY = "feedback.ai_transfer_permitted"
SCHOOL_AI_HELP_KEY = "pupils.ai_help_enabled"
FEEDBACK_PERMITTED_KEY = "feedback.ai_permitted"
FEEDBACK_ENABLED_KEY = "feedback.ai_drafts_enabled"
