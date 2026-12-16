"""Settings for the study space. Each asked "is it needed?" (ADR 0003).

Whether pupils meet AI in a notebook at all is B9's gate (`contracts.ai_access`, feature
`study_space`): authority permission, school switch, the teacher's allow for the class, the
minimum grade and the parent's yes. Teachers' own AI use (chat while preparing, study tools) is
the copilot's gate. These settings only tune what happens once AI is allowed.

Not settings (never): pupils' study-space chat outside a teacher's shared notebook, answers
without checked citations, answer keys or marks from AI, flashcard reviews as evidence.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
S = frozenset({Level.SCHOOL})
AS = A | S

PUPIL_CHATS_PER_DAY = register(SettingDef(
    key="study.pupil_questions_per_day", type=int, default=20, minimum=5, maximum=60,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="study_space",
    description="Most questions one pupil can ask the AI across their class notebooks in a day "
                "(Doha time). After that, \"find in sources\" (no AI) still works."))

EXPLAIN_MODE_ALLOWED = register(SettingDef(
    key="study.pupil_explain_mode_allowed", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="study_space",
    description="Whether a teacher may switch a notebook's pupil chat from \"guide\" (explains "
                "and asks a question back, never solves exercises) to \"explain\" (direct "
                "explanations). Off by default: pupils get guide mode."))

STUDIO_PER_DAY = register(SettingDef(
    key="study.tools_per_teacher_per_day", type=int, default=20, minimum=5, maximum=100,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="study_space",
    description="Most study tools (guides, flashcards, practice questions, mind maps, listen "
                "scripts) one teacher can ask the AI for in a day. Keeps cost in check."))
