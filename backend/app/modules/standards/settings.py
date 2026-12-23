"""Settings owned by standards (WS2). Registered through app.modules.policy.loader."""

from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.standards.subjects import SUBJECTS
from app.modules.tenancy.scopes import Level

AS = frozenset({Level.NATION, Level.REGION, Level.SCHOOL})
ASC = AS | {Level.CLASS}

# Which Arabic standards results are reported against. A measurement setting: only approved
# frameworks are choices, and a change takes effect from the next assessment period.
ARABIC_FRAMEWORK = register(SettingDef(
    key="standards.arabic_framework", type=str, default="qa-arabic-moehe-2018",
    choices=("qa-arabic-moehe-2018",), setting_class=SettingClass.MEASUREMENT,
    effect=Effect.NEXT_PERIOD, levels=AS, owner="WS2",
    description="The Arabic standards framework that practice, check-ins and reports use. "
                "Only the 2018 Qatar national standards are approved so far."))

# The same choice for every other subject with official standards (Phase 3). Subjects that
# only have a placeholder framework get no setting: nothing can be measured against them.
FRAMEWORKS = {"arabic": ARABIC_FRAMEWORK}
for _subject in SUBJECTS.values():
    if _subject.code == "arabic" or not _subject.in_loop:
        continue
    FRAMEWORKS[_subject.code] = register(SettingDef(
        key=_subject.framework_setting, type=str, default=_subject.framework,
        choices=(_subject.framework,), setting_class=SettingClass.MEASUREMENT,
        effect=Effect.NEXT_PERIOD, levels=AS, owner="Phase 3",
        description=f"The {_subject.name_en} standards framework that practice, check-ins and "
                    f"reports use. Only the {_subject.framework.rsplit('-', 1)[1]} Qatar national "
                    "standards are approved so far."))

# Teachers like the textbook page next to an item; some schools use other books.
SHOW_TEXTBOOK_REFS = register(SettingDef(
    key="standards.show_textbook_refs", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS2",
    description="Show the ministry textbook reference (book, unit, page) beside items."))
