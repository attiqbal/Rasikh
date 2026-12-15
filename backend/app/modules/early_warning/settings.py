"""Early-warning settings (B9). Off by default: flags are about individual pupils, so a school (or
its authority) chooses to use them. Never settings: showing flags to pupils or parents, sending
them outside the school, ranking pupils by risk, using AI or personal traits to raise them."""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

ENABLED = register(SettingDef(
    key="early_warning.enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="B9",
    description="Explained early-warning flags for class staff: plain rules on missed work and "
                "falling check-ins, each with its reasons, and a follow-up a teacher records. "
                "No AI. Never shown to pupils or parents; never leaves the school."))
