"""Settings owned by B12 (Rasikh 2031 experience: ink, handwriting, voice, large type).

Each one asked "is it needed?" first (ADR 0003). Defaults are the safe choice for children:
pupils' handwriting and voice never leave the device (web/lib/handwriting.ts, web/lib/voice.ts).

Not settings (never): sending pupils' ink or voice to a cloud recogniser, recognition that marks
answers, streaks or rankings on the Today view.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}

HANDWRITING_RECOGNITION = register(SettingDef(
    key="experience.handwriting_recognition", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B12",
    description="Offer pupils 'read my writing': on-device handwriting recognition that shows the "
                "text back for the pupil to confirm. It never marks anything. Off means pupils "
                "type what they wrote, or the teacher reads the ink."))

VOICE_STAFF_CLOUD = register(SettingDef(
    key="experience.voice_staff_cloud", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B12",
    description="Let staff use the browser's own speech service where on-device recognition is "
                "missing. That service may send audio to the browser maker, so it needs the "
                "school's processor agreement first. Never available to pupils."))

LARGE_TYPE_MAX_GRADE = register(SettingDef(
    key="experience.large_type_max_grade", type=int, default=2, minimum=0, maximum=6,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B12",
    description="Pupils up to this grade (0 = KG) see large type and larger touch targets by "
                "default. Each pupil can still change it on their device."))
