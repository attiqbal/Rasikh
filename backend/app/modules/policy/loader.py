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
    # Rasikh 2031 streams (append one line per stream).
    "app.modules.policy.catalogue_b12",
    # ---- B9 ----
    "app.modules.copilot.settings",
    "app.modules.early_warning.settings",
    # ---- end B9 ----
)


def load() -> None:
    for name in SETTINGS_MODULES:
        importlib.import_module(name)
