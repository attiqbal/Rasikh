"""Imports every module's settings so the registry is complete. Add your module's settings
file here when you register settings (WS2 standards, WS3 schools, WS4 assessment, ...)."""

import importlib

SETTINGS_MODULES = (
    "app.modules.policy.catalogue",
    "app.modules.standards.settings",
    "app.modules.schools.settings",
    "app.modules.learning_loop.settings",
    "app.modules.reports.settings",
    "app.modules.learner_intelligence.settings",
    "app.modules.thinking_skills.settings",
    "app.modules.reading_fluency.settings",
    "app.modules.readiness.settings",
    "app.modules.feedback.settings",
    "app.modules.national.settings",
    # ---- Rasikh 2031 streams: one catalogue file each (append only) ----
    "app.modules.policy.catalogue_b1",  # B1 timetable
    "app.modules.policy.catalogue_b12",  # B12
    # --- b2031/B4 (staff sign-in, MFA, roster import) ---
    "app.modules.policy.catalogue_b4",
    # --- end B4 ---
    # --- B2 (lessons and library) ---
    "app.modules.policy.catalogue_b2",
    # --- end B2 ---
    "app.modules.policy.catalogue_b3",
    "app.modules.policy.catalogue_b6",
    # --- B5 families and messages (Rasikh 2031) ---
    "app.modules.policy.catalogue_b5",
    # --- end B5 ---
    "app.modules.policy.catalogue_b7",
    # ---- B8 (Rasikh 2031): begin ----
    "app.modules.meetings.settings",
    "app.modules.continuity.settings",
    # ---- B8 (Rasikh 2031): end ----
    # ---- B9 ----
    "app.modules.copilot.settings",
    "app.modules.early_warning.settings",
    # ---- end B9 ----
    "app.modules.policy.catalogue_b10",
    "app.modules.study_space.settings",  # study space (notebook)
    "app.modules.ai_lab.settings",  # AI lab prompt studio (B11)
    "app.modules.pathways.settings",  # learner pathways (the eight learning outcomes)
    "app.modules.policy.catalogue_questions",  # questions schools write
)


def load() -> None:
    for name in SETTINGS_MODULES:
        importlib.import_module(name)
