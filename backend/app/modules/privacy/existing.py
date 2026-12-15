"""Privacy registrations and data classifications for every table that existed before the 2031
build (B0). New streams classify and register their own tables next to their models.

Classification (NCSA C0-C3, docs/compliance/DATA_CLASSIFICATION.md): C3 for children's data,
welfare and health notes, answers and marks, credentials; C2 for staff and parent personal data
and school operations; C1 for configuration, reference data and aggregates; C0 for published
content. Retention is stated in words and enforced by the nightly job (app/privacy/job.py).
"""

import uuid
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import Classification as C
from app.modules.contracts.privacy import classify, register_personal_data

WITH_PUPIL = "erased with the pupil (consent withdrawn: next night; left: school's retention " \
             "days, default 90)"
WITH_ACCOUNT = "erased when the account is closed or purged (identity retention rules)"
CONFIG = "kept while the school or authority uses Rasikh; removed at contract end"
CONTENT = "kept while published; versions kept for audit"

CLASSES: dict[str, tuple[C, str]] = {
    # Inherited Examutor tables: consumer accounts and practice (learners are not school pupils).
    "admin_audit_events": (C.C2, "deleted after the audit period (admin_audit.purge_old)"),
    "ai_gateway_interactions": (C.C3, "tutor conversations purged on their retention date"),
    "core_idempotency_keys": (C.C1, "short-lived; purged by housekeeping"),
    "identity_users": (C.C3, WITH_ACCOUNT),
    "identity_student_profiles": (C.C3, WITH_ACCOUNT),
    "identity_consent_records": (C.C3, "kept as consent evidence for the legal period"),
    "identity_email_tokens": (C.C3, "expire within hours; purged by housekeeping"),
    "identity_enrolments": (C.C2, WITH_ACCOUNT),
    "identity_external_logins": (C.C3, WITH_ACCOUNT),
    "identity_login_states": (C.C3, "expire within minutes; purged by housekeeping"),
    "identity_sessions": (C.C3, "expire per session rules; purged by housekeeping"),
    "billing_grants": (C.C2, "kept for the tax and accounting period"),
    "billing_orders": (C.C2, "kept for the tax and accounting period"),
    "billing_redemptions": (C.C2, "kept for the tax and accounting period"),
    "billing_packages": (C.C0, CONTENT),
    "billing_settings": (C.C1, CONFIG),
    "billing_stripe_events": (C.C2, "kept for the tax and accounting period"),
    "billing_vouchers": (C.C2, "kept for the tax and accounting period"),
    "learn_card_state": (C.C3, WITH_ACCOUNT),
    "learn_deck_card_state": (C.C3, WITH_ACCOUNT),
    "learn_deck_quizzes": (C.C3, WITH_ACCOUNT),
    "learn_lesson_progress": (C.C3, WITH_ACCOUNT),
    "learn_trap_rounds": (C.C3, WITH_ACCOUNT),
    "learn_video_progress": (C.C3, WITH_ACCOUNT),
    "study_planner_enrollments": (C.C3, WITH_ACCOUNT),
    "study_planner_task_done": (C.C3, WITH_ACCOUNT),
    "assessment_exam_attempts": (C.C3, WITH_ACCOUNT),
    "assessment_exam_help_requests": (C.C3, WITH_ACCOUNT),
    "assessment_module_attempts": (C.C3, WITH_ACCOUNT),
    "assessment_response_events": (C.C3, WITH_ACCOUNT),
    "assessment_responses": (C.C3, WITH_ACCOUNT),
    "assessment_form_items": (C.C2, CONTENT + " (answer keys: restricted to the server)"),
    "assessment_form_modules": (C.C2, CONTENT),
    "assessment_form_routing": (C.C2, CONTENT),
    "assessment_forms": (C.C2, CONTENT),
    "assessment_practice_items": (C.C2, CONTENT),
    "assessment_practice_sets": (C.C2, CONTENT),
    "question_bank_item_flags": (C.C1, CONTENT),
    "question_bank_item_stats": (C.C1, "aggregates; kept with the item"),
    "question_bank_question_versions": (C.C2, CONTENT + " (answer keys: restricted)"),
    "question_bank_questions": (C.C2, CONTENT),
    "question_bank_reviews": (C.C2, CONTENT),
    "scoring_calibration_runs": (C.C1, "kept for method audit (invariant 3)"),
    "scoring_item_parameter_sets": (C.C1, "kept for method audit (invariant 3)"),
    "scoring_item_parameters": (C.C1, "kept for method audit (invariant 3)"),
    "scoring_score_reports": (C.C3, WITH_ACCOUNT),
    # Standards (published curriculum).
    "standards_competency_tags": (C.C0, CONTENT),
    "standards_domains": (C.C0, CONTENT),
    "standards_frameworks": (C.C0, CONTENT),
    "standards_item_links": (C.C1, CONTENT),
    "standards_outcomes": (C.C0, CONTENT),
    "standards_prerequisites": (C.C1, CONTENT),
    "standards_standard_tags": (C.C1, CONTENT),
    "standards_standards": (C.C0, CONTENT),
    "standards_strands": (C.C0, CONTENT),
    "standards_textbook_refs": (C.C0, CONTENT),
    "standards_object_tags": (C.C1, "deleted with the tagged object or its framework"),
    # Schools.
    "schools_authorities": (C.C1, CONFIG),
    "schools_organisations": (C.C1, CONFIG),
    "schools_calendars": (C.C1, CONFIG),
    "schools_terms": (C.C1, CONFIG),
    "schools_setting_values": (C.C1, CONFIG),
    "schools_setting_audit": (C.C2, "kept for the audit period with the school"),
    "schools_classes": (C.C2, CONFIG),
    "schools_join_codes": (C.C2, "expire within days; removed with the class"),
    "schools_memberships": (C.C2, "revoked on leaving; removed with the account"),
    "schools_pupils": (C.C3, WITH_PUPIL),
    "schools_roster": (C.C3, WITH_PUPIL),
    "schools_parent_links": (C.C3, WITH_PUPIL),
    "schools_pupil_consents": (C.C3, "kept as consent evidence (ids only) after erasure"),
    "schools_expected_pupils": (C.C3, "removed with the class; claim cleared on erasure"),
    "schools_join_requests": (C.C3, "30 days after refusal, collection or expiry"),
    # Learning loop and the modules built on it.
    "learning_loop_windows": (C.C1, CONFIG),
    "learning_loop_forms": (C.C2, CONTENT),
    "learning_loop_form_items": (C.C2, CONTENT),
    "learning_loop_anchor_items": (C.C2, CONTENT),
    "learning_loop_assignments": (C.C2, CONFIG),
    "learning_loop_sittings": (C.C3, WITH_PUPIL),
    "learning_loop_answers": (C.C3, WITH_PUPIL),
    "learning_loop_answer_details": (C.C3, WITH_PUPIL),
    "learning_loop_attainment": (C.C3, WITH_PUPIL),
    "learning_loop_focus": (C.C3, WITH_PUPIL),
    "learning_loop_track_history": (C.C3, WITH_PUPIL),
    "learner_intelligence_focus_draws": (C.C3, WITH_PUPIL),
    "learner_intelligence_mastery": (C.C3, WITH_PUPIL),
    "learner_intelligence_suggestions": (C.C2, "class-level; kept with the class"),
    "reports_snapshots": (C.C2, "kept for the school's reporting period"),
    "reports_snapshot_cells": (C.C1, "aggregates with small-number suppression"),
    "reports_snapshot_pupils": (C.C3, WITH_PUPIL),
    "reports_exclusions": (C.C3, WITH_PUPIL),
    "reports_support_plans": (C.C3, WITH_PUPIL),
    "reports_support_events": (C.C3, WITH_PUPIL),
    "reports_pack_views": (C.C2, "kept for the school's reporting period"),
    "reports_self_review_notes": (C.C2, "kept for the school's reporting period"),
    "national_releases": (C.C1, "aggregates; kept as published"),
    "national_cells": (C.C1, "aggregates with small-number suppression; kept as published"),
    "readiness_interests": (C.C3, WITH_PUPIL),
    "readiness_reviews": (C.C3, WITH_PUPIL),
    "readiness_stream_history": (C.C3, WITH_PUPIL),
    "reading_fluency_windows": (C.C1, CONFIG),
    "reading_fluency_readings": (C.C3, WITH_PUPIL),
    "reading_fluency_recordings": (C.C3, "audio deleted at delete_after; row erased with the "
                                          "pupil"),
    "reading_fluency_audio_consents": (C.C3, WITH_PUPIL),
    "thinking_skills_reflections": (C.C3, WITH_PUPIL),
    "thinking_skills_routine_sessions": (C.C2, "class-level; kept with the class"),
    "feedback_tasks": (C.C2, CONFIG),
    "feedback_submissions": (C.C3, WITH_PUPIL),
    "feedback_ai_requests": (C.C3, WITH_PUPIL),
    "feedback_feedback": (C.C3, WITH_PUPIL),
    "feedback_ai_consents": (C.C3, WITH_PUPIL),
    # B0's own tables.
    "files_objects": (C.C3, "a pupil's files: erased with the pupil; others: their "
                            "delete_after, else with the object that owns them"),
    "privacy_jobs": (C.C2, "kept 3 years as evidence of requests handled (ids and counts)"),
    "privacy_permits": (C.C1, "kept while valid and 5 years after"),
    "privacy_breaches": (C.C3, "kept 5 years after closing"),
    "privacy_access_log": (C.C3, "1 year, or erased with the pupil"),
}


def _clear_join_requests(db: Session, pupil_id: uuid.UUID) -> int:
    from app.modules.schools.models import ExpectedPupil, JoinRequest

    a = db.execute(update(JoinRequest).where(JoinRequest.pupil_id == pupil_id)
                   .values(pupil_id=None))
    b = db.execute(update(ExpectedPupil).where(ExpectedPupil.claimed_by == pupil_id)
                   .values(claimed_by=None))
    return int(getattr(a, "rowcount", 0) or 0) + int(getattr(b, "rowcount", 0) or 0)


def _files_export(db: Session, pupil_id: uuid.UUID) -> list[dict[str, Any]]:
    from app.modules.files.service import DbFileStore

    return list(DbFileStore(db).export_pupil(pupil_id))


def _files_erase(db: Session, pupil_id: uuid.UUID) -> int:
    from app.modules.files.service import DbFileStore

    return DbFileStore(db).erase_pupil(pupil_id)


# Order matters only for erase (run in reverse): a table registered later is erased earlier.
PUPIL_TABLES = (
    "schools_join_requests",
    "learning_loop_track_history", "learning_loop_sittings", "learning_loop_attainment",
    "learning_loop_focus",
    "learner_intelligence_mastery", "learner_intelligence_focus_draws",
    "reports_snapshot_pupils", "reports_exclusions", "reports_support_plans",
    "readiness_interests", "readiness_reviews", "readiness_stream_history",
    "reading_fluency_audio_consents", "reading_fluency_readings", "reading_fluency_recordings",
    "thinking_skills_reflections",
    "privacy_access_log",
)


def register() -> None:
    for table, (level, retention) in CLASSES.items():
        classify(table, level, retention)
    for table in PUPIL_TABLES:
        if table == "schools_join_requests":
            register_personal_data(table, "pupil_id", erase_fn=_clear_join_requests)
        else:
            register_personal_data(table, "pupil_id")
    # WS13 feedback rows point at the pupil's sign-in account.
    register_personal_data("feedback_ai_consents", "pupil_id", keyed_by="user")
    register_personal_data("feedback_submissions", "pupil_id", keyed_by="user")
    register_personal_data("schools_pupil_consents", "pupil_id",
                           keep_on_erase="consent evidence (ids only), append-only by law")
    register_personal_data("files_objects", "pupil_id", export_fn=_files_export,
                           erase_fn=_files_erase)


register()
