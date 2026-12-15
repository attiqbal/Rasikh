"""Policy settings owned by B10 (open standards, exam prep, agent API). Each asked "is it
needed?" first (ADR 0003); every one defaults to the safe side.

Not settings (never): letting an agent read pupils' personal data, a badge described as a
qualification or an NQF level, a predicted exam or certificate grade, or a launch from another
platform creating a Rasikh account.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}

LTI_ENABLED = register(SettingDef(
    key="interop.lti_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="Staff and pupils the school has linked may open Rasikh from the school's LMS "
                "or Teams through LTI 1.3. A launch never creates an account."))

QTI_IMPORT = register(SettingDef(
    key="interop.qti_import_enabled", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="Staff may import QTI 3 items into the school's staging area. Staged items "
                "reach pupils only after a teacher accepts each one."))

BADGES = register(SettingDef(
    key="interop.badges_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="Teachers may issue Open Badges 3.0 credentials for a standard the pupil "
                "secured in supervised, oral, project or teacher-marked work (never practice). "
                "A badge records a standard; it is not a qualification."))

AGENT_PERMITTED = register(SettingDef(
    key="interop.agent_api_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B10",
    description="Authority approval that lets schools register AI agents on Rasikh's agent "
                "API. Agents never receive pupils' personal data."))

AGENT_ENABLED = register(SettingDef(
    key="interop.agent_api_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    requires="interop.agent_api_permitted",
    description="The school's switch for registering AI agents with scoped, logged, expiring "
                "access to standards and the school's own non-personal data."))

AGENT_DAYS = register(SettingDef(
    key="interop.agent_token_days", type=int, default=90, minimum=1, maximum=365,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="Days an agent's access lasts before the school must renew it."))

EXAM_PREP = register(SettingDef(
    key="exam_prep.enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="Qualifying-exam preparation (SAT and others as they go live) on the exam "
                "engine for older secondary pupils. Practice only: results are never reported "
                "evidence, readiness guidance or a predicted grade."))

EXAM_PREP_FROM = register(SettingDef(
    key="exam_prep.from_grade", type=int, default=10, choices=(10, 11, 12),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B10",
    description="The first grade staff may enrol in qualifying-exam preparation."))
