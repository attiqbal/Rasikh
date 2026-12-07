"""Policy settings owned by WS5 (reports). Each asked "is it needed?" first (ADR 0003).

Teacher-level results are off by default (red-team H3): when an authority or school turns them on,
leaders see them only above a minimum number of pupils, with uncertainty and context, never as a
ranking, and only after the teacher has seen their own pack (or a week has passed).
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
S = frozenset({Level.SCHOOL})

TEACHER_RESULTS = register(SettingDef(
    key="reports.leaders_see_teacher_results", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS5",
    description="Let school leaders see results by teacher (class groups pooled per teacher). "
                "Shown only above the minimum number of pupils, with uncertainty, never ranked, "
                "and the teacher sees their own pack first."))

TEACHER_RESULTS_MIN_N = register(SettingDef(
    key="reports.teacher_results_min_pupils", type=int, default=10, minimum=5, maximum=40,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS5",
    description="Fewest pupils with results before a teacher's results are shown to leaders. "
                "Below it the row says 'too few pupils to show'."))

READINESS_VIEW = register(SettingDef(
    key="reports.licence_readiness_view", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=S, owner="WS5",
    description="Show leaders the licence and fee readiness view: compulsory-subject results "
                "over successive periods, mapped to rating domains (unofficial, mapped by "
                "Rasikh)."))

PARENT_REPORT = register(SettingDef(
    key="reports.parent_report", type=str, default="each_period",
    choices=("each_period", "off"), setting_class=SettingClass.DISPLAY, levels=S, owner="WS5",
    description="Whether parents get a report after each period's snapshot."))

PARENT_LANGUAGES = register(SettingDef(
    key="reports.parent_report_languages", type=str, default="ar_en",
    choices=("ar_en", "ar", "en"), setting_class=SettingClass.DISPLAY, levels=S, owner="WS5",
    description="Languages of the parent report: Arabic and English, Arabic only, or English "
                "only."))

WELFARE_ABSENCE_DAYS = register(SettingDef(
    key="reports.welfare_no_practice_days", type=int, default=14, minimum=7, maximum=42,
    setting_class=SettingClass.DISPLAY, levels=S, owner="WS5",
    description="The welfare-team view lists pupils with no practice for this many days, so "
                "the school's own team can check in with them. Never leaves the school."))
