"""PDPPL export and erase for B7's tables, through B0's privacy registry. Packs hold
aggregates only and school entries hold no pupil data, so neither is registered."""

from app.modules.contracts.privacy import register_personal_data

register_personal_data("evidence_check_results", "pupil_id")
register_personal_data("evidence_profile_events", "pupil_id")
