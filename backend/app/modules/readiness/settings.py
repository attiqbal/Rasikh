"""Policy settings owned by WS6 (readiness). Each one asked "is it needed?" first (ADR 0003).

Not settings (never): a predicted or estimated certificate percentage ("certificate_prediction"
is a never-setting), ranks, comparisons of a pupil's numbers with a university bar, or hiding
pathways from a pupil because of their results.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}

ENABLED = register(SettingDef(
    key="readiness.enabled", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS6",
    description="Show Grade 11-12 pupils and their teachers readiness guidance for the "
                "certificate subjects, built from supervised checks only."))

FROM_GRADE = register(SettingDef(
    key="readiness.from_grade", type=int, default=11, choices=(10, 11, 12),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS6",
    description="The first grade whose standards readiness covers, and the first grade that "
                "sees it. Grade 11 by default: the certificate tracks' own standards start "
                "there."))

MIN_CHECKED = register(SettingDef(
    key="readiness.min_checked_percent", type=int, default=30, minimum=10, maximum=60,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS6",
    description="Below this share of a subject's in-scope standards with a clear supervised "
                "result, guidance says 'not enough evidence yet' instead of a label."))

# Atif, 8 Dec 2026: parents do not see readiness guidance. Off, and only the education
# authority can change it: a school cannot switch it on for its parents.
PARENTS = register(SettingDef(
    key="readiness.parents_see", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="WS6",
    description="Parents see their own child's readiness guidance, as the pupil does. Off: "
                "readiness supports the pupil and teacher in school and is not sent home. "
                "Only the education authority may change it; schools cannot."))

ENTRY_BARS = register(SettingDef(
    key="readiness.show_entry_bars", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS6",
    description="Pupils see published, sourced university and scholarship entry bars beside "
                "their pathways. They are never compared with the pupil's own results."))

STEM_FROM = register(SettingDef(
    key="readiness.stem_awareness_from_grade", type=int, default=9, minimum=7, maximum=10,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS6",
    description="From this grade pupils see the STEM awareness page: which pathways each "
                "Grade 10 track usually opens, bridge routes, and the maths, science and "
                "computing standards they have secured. Information only; never a "
                "recommendation."))
