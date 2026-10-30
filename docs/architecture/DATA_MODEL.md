# Data model (migration 0001)

PostgreSQL 16, SQLAlchemy 2 (typed), Alembic. Each module owns the tables whose names start with its name and defines them in `app/modules/<module>/models.py` (platform tables in `app/core/models.py`). Modules refer to each other's tables only by foreign-key string and go through service interfaces for behaviour. IDs are random UUIDs (`gen_random_uuid()`), except append-only logs which use a big serial. All times are `timestamptz` assigned by the database clock where they matter (invariant 5).

| Module | Tables |
| --- | --- |
| identity | `identity_users`, `identity_student_profiles`, `identity_sessions`, `identity_email_tokens`, `identity_consent_records` |
| question_bank | `question_bank_questions`, `question_bank_question_versions`, `question_bank_reviews`, `question_bank_item_stats`, `question_bank_item_flags` |
| assessment | `assessment_forms`, `assessment_form_modules`, `assessment_form_items`, `assessment_form_routing`, `assessment_exam_attempts`, `assessment_module_attempts`, `assessment_responses`, `assessment_response_events` |
| scoring | `scoring_item_parameter_sets`, `scoring_item_parameters`, `scoring_calibration_runs`, `scoring_score_reports` |
| admin_audit | `admin_audit_events` |
| platform | `core_idempotency_keys` |

Not yet modelled (added with their PRs): practice sets and learner skill evidence (learner_intelligence), study plans, AI tutor interactions and prompt versions, billing and entitlements, curriculum reference tables (skills still live in `content/sat/blueprint`).

## Guarantees enforced by the database
- **Immutable questions (inv. 4):** a trigger rejects any change to the content, key, version or difficulty of a version once it is `approved`, `published` or `retired`, rejects deleting such a version, and rejects moving a published or retired version back. An edit is a new version row.
- **Append-only history:** `admin_audit_events` and `identity_consent_records` cannot be updated or deleted. `assessment_response_events` and `scoring_score_reports` cannot be updated (response events can be deleted so a privacy erasure still works).
- **Server clock (inv. 5):** `started_at` defaults to the database time; a check requires `deadline_at > started_at`.
- **Idempotent saves (inv. 6):** one `assessment_responses` row per (module attempt, question version), with a revision counter; `core_idempotency_keys` stores the first result of each keyed request per user.
- **Ownership (inv. 7):** all learner data reaches a user through `identity_student_profiles` (`guardian_user_id` or `login_user_id`); a profile must have at least one owner. Deleting a profile cascades to its attempts, responses and reports.
- **Versioned grading (inv. 3):** module attempts store `routing_policy_version` and inputs; score reports store the score, routing, parameter-set, anchors and SPR-normaliser versions. Only one parameter set can be `active`, and it needs a named approver and time.
- **Minimal personal data:** profiles hold an age band and the month they turn 18, never a birth date; sessions store a token hash, not the token.

## Importing the bank
`uv run python -m app.modules.question_bank.importer` loads `content/sat/items/*.json` (idempotent). Draft versions are refreshed if the file changed; frozen versions are never touched, and a changed frozen item fails the import until its `version` is bumped.

## Tests
`backend/tests/test_db_schema.py` runs against a fresh database built by the real migrations (migrations round-trip, models match migrations, importer, each guard above). CI runs it against a PostgreSQL 16 service; locally it needs a server (see `docker-compose.yml`) and skips if none is reachable.
