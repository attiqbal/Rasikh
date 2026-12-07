"""Policy settings owned by the reading fluency module (P5). Audio recording is off at every
level by default and needs three yeses: the authority permits it, the school or class switches it
on, and a parent consents for their own child (service.py)."""

from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.reading_fluency.benchmarks import PROFILES
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})
ASC = AS | {Level.CLASS}

BENCHMARK_PROFILE = register(SettingDef(
    key="fluency.benchmark_profile", type=str, default=next(iter(PROFILES)),
    choices=tuple(PROFILES), setting_class=SettingClass.MEASUREMENT, levels=A, owner="P5",
    effect=Effect.NEXT_PERIOD,
    description="Reading fluency benchmark profile (cut-offs per kind and grade). Authority "
                "only: it changes the measure. Placeholder until a partner sets real ones."))

READINGS_PER_WEEK = register(SettingDef(
    key="fluency.max_readings_per_pupil_per_week", type=int, default=4, minimum=1, maximum=8,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="P5",
    description="Most one-minute readings a pupil is asked for in seven days, all kinds "
                "together. Keeps young pupils from being over-tested."))

RELISTEN_WEEKS = register(SettingDef(
    key="fluency.relisten_after_weeks", type=int, default=6, minimum=2, maximum=12,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="P5",
    description="Rasikh suggests listening to a pupil again after this many weeks; pupils who "
                "need support are suggested at half the interval."))

AUDIO_PERMITTED = register(SettingDef(
    key="fluency.audio_recording_permitted", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="P5",
    description="The authority permits schools to record pupils reading aloud (with parent "
                "consent). Off by default; Rasikh never needs audio to score a reading."))

AUDIO_ENABLED = register(SettingDef(
    key="fluency.audio_recording_enabled", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="P5",
    requires="fluency.audio_recording_permitted",
    description="The school or class records readings, for pupils whose parent consented. "
                "Recordings are for the teacher to listen back; they are never sent to an AI."))

AUDIO_RETENTION = register(SettingDef(
    key="fluency.audio_retention_days", type=int, default=30, minimum=1, maximum=90,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="P5",
    description="Days a recording is kept before it is deleted. The scores stay; the audio "
                "goes."))
