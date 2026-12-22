"""Settings owned by B2 (lessons and resource library, Rasikh 2031). Each one asked "is it
needed?" first (ADR 0003); defaults are the safe choice.

Not settings (never): rating or ranking teachers by their lessons, pupil scores from lesson
views, showing teacher notes or check answers to pupils.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}

CORE_SECTIONS_REQUIRED = register(SettingDef(
    key="lessons.core_sections_required", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B2",
    description="Off by default: schools keep their own teaching methods (regulatory guide, "
                "LIC-5), so the Rosenshine parts are suggestions and a free plan is always "
                "allowed. On: a lesson on the Rosenshine template is published only when its "
                "core parts are filled in (daily review, small steps, worked example, check "
                "everyone with at least one question, independent practice)."))

SHARE_IN_SCHOOL = register(SettingDef(
    key="lessons.share_in_school", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B2",
    description="Teachers can open and copy other teachers' published lessons in the same "
                "school. Drafts stay private to their author either way."))

PUPILS_SEE_LESSONS = register(SettingDef(
    key="lessons.pupils_see_lessons", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B2",
    description="Pupils see the pupil view of lessons their teacher released to their class "
                "(pupil text, worked example, practice and attached resources). Teacher notes "
                "and check questions are never shown to pupils."))

PUPILS_SEE_RESOURCES = register(SettingDef(
    key="library.pupils_see_resources", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B2",
    description="Pupils see the resources their teacher marked as visible in the class's "
                "resource folder."))

# ---- simulations (item 22; PhET and GeoGebra approved by Atif, 21 Dec 2026, D6) ----
# On by default because they were approved; each still needs its privacy check, and an
# authority or school switches a source off if that check fails. Embeds carry no pupil data.
SIM_PHET = register(SettingDef(
    key="lessons.simulations_phet", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B2",
    description="Teachers can add PhET simulations (University of Colorado Boulder, free) to "
                "lessons. Pupils open them inside the lesson; no pupil data is sent."))

SIM_GEOGEBRA = register(SettingDef(
    key="lessons.simulations_geogebra", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B2",
    description="Teachers can add GeoGebra activities (free for schools) to lessons. Pupils "
                "open them inside the lesson; no pupil data is sent."))

# ---- handwriting (r0027) ----
LETTER_FORMATION_MAX_GRADE = register(SettingDef(
    key="lessons.letter_formation_max_grade", type=int, default=3, minimum=-1, maximum=12,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B2",
    description="Classes up to this grade (0 is KG) get letter-formation practice: pupils "
                "trace Arabic and English letters with a pencil, finger or mouse, and their "
                "teacher sees each pupil's latest try per letter. Practice only: never marked "
                "or reported. -1 switches it off."))
