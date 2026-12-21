"""Policy settings owned by WS4. Each one asked "is it needed?" first (ADR 0003).

Measurement settings come only from approved profiles, change from the next period, and stamp
exports "locally configured" when set below national level.
"""

from app.modules.learning_loop.bands import PROFILES
from app.modules.policy.registry import Effect, SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
SC = frozenset({Level.SCHOOL, Level.CLASS})
ASC = AS | {Level.CLASS}

START_DIAGNOSTIC = register(SettingDef(
    key="loop.start_of_period_diagnostic", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS4",
    description="Offer a short diagnostic at the start of each period, linked to catch-up "
                "practice (Korea's diagnose-and-supplement routine)."))

SESSION_GUIDE = register(SettingDef(
    key="loop.session_length_guide_minutes", type=int, default=20, minimum=5, maximum=45,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS4",
    description="Suggested length of one practice session. Rasikh suggests stopping here; the "
                "wellbeing cap (wellbeing.practice_session_cap_minutes) ends the session."))

FOCUS_COUNT = register(SettingDef(
    key="loop.focus_standards_per_pupil", type=int, default=3, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS4",
    description="How many focus standards Rasikh suggests per pupil after a check. The teacher "
                "can change any pupil's focus."))

ASK_CONFIDENCE = register(SettingDef(
    key="loop.ask_confidence", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS4",
    description="Ask pupils how sure they are after a practice answer (optional to answer). "
                "A study aid only: it never changes marks."))

ADAPT_IN_SESSION = register(SettingDef(
    key="loop.adapt_in_session", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=SC, owner="WS4",
    description="In practice, choose each next question from the pupil's answers so far in the "
                "same session (adaptive-live-v1): two right in a row, a little harder; one "
                "wrong, a little easier. Practice only; checks keep their fixed forms. Off "
                "means the order chosen at the start of the session stays."))

ARABIC_TRACKS = register(SettingDef(
    key="loop.arabic_tracks_offered", type=str, default="both",
    choices=("both", "native", "additional"),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="WS2/WS4",
    description="Which Arabic tracks a school offers: native speakers, Arabic as an additional "
                "language, or both. The school sets each pupil's track and records why."))

BAND_PROFILE = register(SettingDef(
    key="loop.band_profile", type=str, default=next(iter(PROFILES)),
    choices=tuple(PROFILES), setting_class=SettingClass.MEASUREMENT, levels=A,
    owner="WS4", effect=Effect.NEXT_PERIOD,
    description="Attainment band profile (number of bands and cut-offs). Authority only: it "
                "changes the measure. Placeholder until a partner sets the real cut-offs."))
