"""Settings owned by standards (WS2). Registered through app.modules.policy.loader."""

from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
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

# Teachers like the textbook page next to an item; some schools use other books.
SHOW_TEXTBOOK_REFS = register(SettingDef(
    key="standards.show_textbook_refs", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="WS2",
    description="Show the ministry textbook reference (book, unit, page) beside items."))
