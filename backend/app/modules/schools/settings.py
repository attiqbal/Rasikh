"""Settings owned by WS3 (schools). Before adding one, ask whether it is needed (ADR 0003).

Not here on purpose:
- Data retention: the plan gives it to the authority and school "within the legal limit", but the
  default and the limit need legal advice first. Until then the platform retention policy
  (docs/legal/data-retention-policy.md) applies to everyone.
- Under-13 access: Atif and legal advice decide it for the platform first, so it is not a school
  setting (`pupils.REAL_PUPILS_ENABLED`).
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

JOIN_CODE_DAYS = register(SettingDef(
    key="schools.join_code_days", type=int, default=7, minimum=1, maximum=30,
    setting_class=SettingClass.DISPLAY,
    levels=frozenset({Level.NATION, Level.REGION, Level.SCHOOL}), owner="WS3",
    description="How many days a class join code works before it expires."))
