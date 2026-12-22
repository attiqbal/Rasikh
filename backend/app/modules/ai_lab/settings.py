"""Settings for the AI lab's prompt studio. Whether a pupil may use it at all is B9's gate
(`contracts.ai_access`, feature `ai_subject_genai`: authority, school, the class teacher's
switch, the parent's yes and a hard floor below Grade 8). This only tunes the daily amount.

Not settings (never): pupil generative AI below Grade 8, marks or scores for prompts, prompt-
studio runs as evidence."""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

AS = frozenset({Level.NATION, Level.REGION, Level.SCHOOL})

RUNS_PER_DAY = register(SettingDef(
    key="ai_lab.prompt_runs_per_day", type=int, default=15, minimum=3, maximum=60,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="ai_lab",
    description="Most prompt-studio runs one person can make in a day (Doha time), pupil or "
                "teacher. Keeps cost in check and keeps pupils thinking about each prompt."))
