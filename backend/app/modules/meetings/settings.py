"""Policy settings owned by B8 (meetings). Each one asked "is it needed?" first (ADR 0003).

Not settings (never): the lobby (waiting room) and "nobody joins before the host" are always on
for pupils; a provider's attendance is never final without a teacher; provider secrets are never
stored in Rasikh's tables; providers never receive pupil names or emails.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
S = frozenset({Level.SCHOOL})

ALL_PROVIDERS = "zoom,teams,meet,manual"

PROVIDERS = register(SettingDef(
    key="meetings.providers_allowed", type=str, default=ALL_PROVIDERS,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="Comma-separated video providers a school may use: zoom, teams, meet (Google "
                "Meet), manual (a pasted link). An authority can narrow the list, for example "
                "for data residency; a school can narrow it further."))

RECORDING_PERMITTED = register(SettingDef(
    key="meetings.cloud_recording_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B8",
    description="Authority approval that lets schools record live lessons to the provider's "
                "cloud. Recordings show children's faces and voices: off by default."))

RECORDING = register(SettingDef(
    key="meetings.cloud_recording_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=S, owner="B8",
    requires="meetings.cloud_recording_permitted",
    description="The school's switch for recording live lessons, once its authority permits "
                "it. Recordings are listed to the class's staff only and stay at the provider."))

ATTENDANCE = register(SettingDef(
    key="meetings.attendance_reconciliation", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B8",
    description="Offer teachers a proposed attendance list after a live lesson, built from "
                "Rasikh join clicks and the provider's participant report. The teacher "
                "confirms it; nothing is recorded as attendance until they do. Off by default "
                "(attendance default is an open decision for Atif)."))
