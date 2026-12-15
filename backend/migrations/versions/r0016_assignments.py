"""assignments, gradebook and retrieval (B3, Rasikh 2031): rubrics (versioned, published ones
immutable), assignments tagged to standards, submissions, next-step feedback and the pupil's
responses, gradebook entries with an append-only audit, catch-up groups, and weekly retrieval sets.

When merging origin/rasikh-2031, change only `down_revision` below to the current head.

Revision ID: r0016
Revises: r0015
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0016'
down_revision = 'r0015'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('assignments_rubrics',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('family_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.SmallInteger(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('criteria', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('max_points', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status in ('draft','published')", name=op.f('ck_assignments_rubrics_status')),
    sa.CheckConstraint('max_points >= 1', name=op.f('ck_assignments_rubrics_max_points')),
    sa.CheckConstraint('version >= 1', name=op.f('ck_assignments_rubrics_version')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_assignments_rubrics_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_assignments_rubrics_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assignments_rubrics')),
    sa.UniqueConstraint('family_id', 'version', name='uq_assignments_rubrics_family_version'),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_assignments_rubrics_key')
    )
    op.create_index(op.f('ix_assignments_rubrics_family_id'), 'assignments_rubrics', ['family_id'], unique=False)
    op.create_index(op.f('ix_assignments_rubrics_organisation_id'), 'assignments_rubrics', ['organisation_id'], unique=False)
    op.create_table('assignments_assignments',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('subject', sa.String(length=32), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('instructions', sa.Text(), nullable=False),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('task_tags', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('rubric_id', sa.Uuid(), nullable=True),
    sa.Column('max_points', sa.Integer(), nullable=True),
    sa.Column('response_types', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('required_input', sa.String(length=8), nullable=True),
    sa.Column('estimated_minutes', sa.SmallInteger(), nullable=False),
    sa.Column('supervised', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('late_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("kind in ('classwork','homework')", name=op.f('ck_assignments_assignments_kind')),
    sa.CheckConstraint("not (supervised and kind = 'homework')", name=op.f('ck_assignments_assignments_supervised_in_class')),
    sa.CheckConstraint("required_input is null or required_input in ('text','ink','file')", name=op.f('ck_assignments_assignments_required_input')),
    sa.CheckConstraint("status in ('draft','published','closed')", name=op.f('ck_assignments_assignments_status')),
    sa.CheckConstraint('due_at > opens_at', name=op.f('ck_assignments_assignments_due_after_open')),
    sa.CheckConstraint('estimated_minutes between 1 and 240', name=op.f('ck_assignments_assignments_minutes')),
    sa.CheckConstraint('jsonb_array_length(standard_ids) between 1 and 5', name=op.f('ck_assignments_assignments_tagged')),
    sa.CheckConstraint('late_until is null or late_until >= due_at', name=op.f('ck_assignments_assignments_late_after_due')),
    sa.CheckConstraint('max_points is null or max_points >= 1', name=op.f('ck_assignments_assignments_max_points')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_assignments_assignments_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_assignments_assignments_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_assignments_assignments_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['rubric_id'], ['assignments_rubrics.id'], name=op.f('fk_assignments_assignments_rubric_id_assignments_rubrics')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assignments_assignments')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_assignments_assignments_key')
    )
    op.create_index(op.f('ix_assignments_assignments_class_id'), 'assignments_assignments', ['class_id'], unique=False)
    op.create_index(op.f('ix_assignments_assignments_organisation_id'), 'assignments_assignments', ['organisation_id'], unique=False)
    op.create_table('assignments_submissions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('round', sa.SmallInteger(), server_default='1', nullable=False),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('file_ids', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('ink_ids', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('transcripts', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('late', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("status in ('draft','submitted','returned')", name=op.f('ck_assignments_submissions_status')),
    sa.CheckConstraint('round >= 1', name=op.f('ck_assignments_submissions_round')),
    sa.CheckConstraint('text is null or char_length(text) <= 20000', name=op.f('ck_assignments_submissions_text_length')),
    sa.ForeignKeyConstraint(['assignment_id'], ['assignments_assignments.id'], name=op.f('fk_assignments_submissions_assignment_id_assignments_assignments')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_assignments_submissions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_assignments_submissions_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assignments_submissions')),
    sa.UniqueConstraint('assignment_id', 'pupil_id', name='uq_assignments_submissions_pupil')
    )
    op.create_index(op.f('ix_assignments_submissions_assignment_id'), 'assignments_submissions', ['assignment_id'], unique=False)
    op.create_index(op.f('ix_assignments_submissions_organisation_id'), 'assignments_submissions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_assignments_submissions_pupil_id'), 'assignments_submissions', ['pupil_id'], unique=False)
    op.create_table('gradebook_entries',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('points', sa.Integer(), nullable=True),
    sa.Column('max_points', sa.Integer(), nullable=False),
    sa.Column('by_standard', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('source', sa.String(length=8), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("(status = 'marked') = (points is not null)", name=op.f('ck_gradebook_entries_points_when_marked')),
    sa.CheckConstraint("source in ('rubric','teacher')", name=op.f('ck_gradebook_entries_source')),
    sa.CheckConstraint("status in ('marked','missing','excused')", name=op.f('ck_gradebook_entries_status')),
    sa.CheckConstraint('max_points >= 1', name=op.f('ck_gradebook_entries_max_points')),
    sa.CheckConstraint('points is null or (points >= 0 and points <= max_points)', name=op.f('ck_gradebook_entries_points_range')),
    sa.ForeignKeyConstraint(['assignment_id'], ['assignments_assignments.id'], name=op.f('fk_gradebook_entries_assignment_id_assignments_assignments')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_gradebook_entries_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_gradebook_entries_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_gradebook_entries_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['updated_by'], ['identity_users.id'], name=op.f('fk_gradebook_entries_updated_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_gradebook_entries')),
    sa.UniqueConstraint('assignment_id', 'pupil_id', name='uq_gradebook_entries_pupil')
    )
    op.create_index(op.f('ix_gradebook_entries_assignment_id'), 'gradebook_entries', ['assignment_id'], unique=False)
    op.create_index(op.f('ix_gradebook_entries_class_id'), 'gradebook_entries', ['class_id'], unique=False)
    op.create_index(op.f('ix_gradebook_entries_organisation_id'), 'gradebook_entries', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_gradebook_entries_pupil_id'), 'gradebook_entries', ['pupil_id'], unique=False)
    op.create_table('gradebook_groups',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('bar_percent', sa.SmallInteger(), nullable=False),
    sa.Column('pupil_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=6), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("kind in ('catch_up','enrichment')", name=op.f('ck_gradebook_groups_kind')),
    sa.CheckConstraint("status in ('open','done')", name=op.f('ck_gradebook_groups_status')),
    sa.CheckConstraint('bar_percent between 50 and 100', name=op.f('ck_gradebook_groups_bar')),
    sa.CheckConstraint('jsonb_array_length(pupil_ids) >= 1', name=op.f('ck_gradebook_groups_members')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_gradebook_groups_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_gradebook_groups_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_gradebook_groups_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_gradebook_groups_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_gradebook_groups')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_gradebook_groups_key')
    )
    op.create_index(op.f('ix_gradebook_groups_class_id'), 'gradebook_groups', ['class_id'], unique=False)
    op.create_index(op.f('ix_gradebook_groups_organisation_id'), 'gradebook_groups', ['organisation_id'], unique=False)
    op.create_table('retrieval_sets',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=32), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('loop_assignment_id', sa.Uuid(), nullable=True),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('proposed','published','skipped')", name=op.f('ck_retrieval_sets_status')),
    sa.CheckConstraint('jsonb_array_length(standard_ids) between 1 and 5', name=op.f('ck_retrieval_sets_size')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_retrieval_sets_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['decided_by'], ['identity_users.id'], name=op.f('fk_retrieval_sets_decided_by_identity_users')),
    sa.ForeignKeyConstraint(['loop_assignment_id'], ['learning_loop_assignments.id'], name=op.f('fk_retrieval_sets_loop_assignment_id_learning_loop_assignments')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_retrieval_sets_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_retrieval_sets')),
    sa.UniqueConstraint('class_id', 'subject', 'week_start', name='uq_retrieval_sets_class_subject_week')
    )
    op.create_index(op.f('ix_retrieval_sets_class_id'), 'retrieval_sets', ['class_id'], unique=False)
    op.create_index(op.f('ix_retrieval_sets_organisation_id'), 'retrieval_sets', ['organisation_id'], unique=False)
    op.create_table('assignments_feedback',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('submission_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('round', sa.SmallInteger(), nullable=False),
    sa.Column('rubric_id', sa.Uuid(), nullable=True),
    sa.Column('levels', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('points', sa.Integer(), nullable=True),
    sa.Column('max_points', sa.Integer(), nullable=True),
    sa.Column('comment', sa.String(length=1000), nullable=True),
    sa.Column('voice_file_id', sa.Uuid(), nullable=True),
    sa.Column('ink_file_id', sa.Uuid(), nullable=True),
    sa.Column('next_steps', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('released_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('comment is null or char_length(comment) <= 1000', name=op.f('ck_assignments_feedback_comment_length')),
    sa.CheckConstraint('jsonb_array_length(next_steps) between 1 and 3', name=op.f('ck_assignments_feedback_next_steps')),
    sa.CheckConstraint('points is null or (points >= 0 and points <= max_points)', name=op.f('ck_assignments_feedback_points_range')),
    sa.ForeignKeyConstraint(['assignment_id'], ['assignments_assignments.id'], name=op.f('fk_assignments_feedback_assignment_id_assignments_assignments')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_assignments_feedback_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_assignments_feedback_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_assignments_feedback_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['rubric_id'], ['assignments_rubrics.id'], name=op.f('fk_assignments_feedback_rubric_id_assignments_rubrics')),
    sa.ForeignKeyConstraint(['submission_id'], ['assignments_submissions.id'], name=op.f('fk_assignments_feedback_submission_id_assignments_submissions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assignments_feedback')),
    sa.UniqueConstraint('submission_id', 'round', name='uq_assignments_feedback_round')
    )
    op.create_index(op.f('ix_assignments_feedback_assignment_id'), 'assignments_feedback', ['assignment_id'], unique=False)
    op.create_index(op.f('ix_assignments_feedback_organisation_id'), 'assignments_feedback', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_assignments_feedback_pupil_id'), 'assignments_feedback', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_assignments_feedback_submission_id'), 'assignments_feedback', ['submission_id'], unique=False)
    op.create_table('gradebook_audit',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('entry_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=8), nullable=False),
    sa.Column('before', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('after', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
    sa.CheckConstraint("action in ('create','change')", name=op.f('ck_gradebook_audit_action')),
    sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'], name=op.f('fk_gradebook_audit_actor_id_identity_users')),
    sa.ForeignKeyConstraint(['entry_id'], ['gradebook_entries.id'], name=op.f('fk_gradebook_audit_entry_id_gradebook_entries')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_gradebook_audit_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_gradebook_audit'))
    )
    op.create_index(op.f('ix_gradebook_audit_entry_id'), 'gradebook_audit', ['entry_id'], unique=False)
    op.create_index(op.f('ix_gradebook_audit_organisation_id'), 'gradebook_audit', ['organisation_id'], unique=False)
    op.create_table('assignments_next_step_responses',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('feedback_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('step', sa.SmallInteger(), nullable=False),
    sa.Column('response', sa.String(length=1000), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('char_length(response) <= 1000', name=op.f('ck_assignments_next_step_responses_response_length')),
    sa.CheckConstraint('step between 0 and 2', name=op.f('ck_assignments_next_step_responses_step')),
    sa.ForeignKeyConstraint(['feedback_id'], ['assignments_feedback.id'], name=op.f('fk_assignments_next_step_responses_feedback_id_assignments_feedback')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_assignments_next_step_responses_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_assignments_next_step_responses_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_assignments_next_step_responses')),
    sa.UniqueConstraint('feedback_id', 'step', name='uq_assignments_next_step_responses_step')
    )
    op.create_index(op.f('ix_assignments_next_step_responses_feedback_id'), 'assignments_next_step_responses', ['feedback_id'], unique=False)
    op.create_index(op.f('ix_assignments_next_step_responses_organisation_id'), 'assignments_next_step_responses', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_assignments_next_step_responses_pupil_id'), 'assignments_next_step_responses', ['pupil_id'], unique=False)

    # Gradebook audit rows are never edited (no_update_guard comes from 0001). They may be
    # deleted only by the privacy erase job, with the pupil's other rows.
    op.execute("CREATE TRIGGER gradebook_audit_no_update BEFORE UPDATE "
               "ON gradebook_audit FOR EACH ROW EXECUTE FUNCTION no_update_guard()")

def downgrade() -> None:
    op.execute("DROP TRIGGER gradebook_audit_no_update ON gradebook_audit")
    op.drop_index(op.f('ix_assignments_next_step_responses_pupil_id'), table_name='assignments_next_step_responses')
    op.drop_index(op.f('ix_assignments_next_step_responses_organisation_id'), table_name='assignments_next_step_responses')
    op.drop_index(op.f('ix_assignments_next_step_responses_feedback_id'), table_name='assignments_next_step_responses')
    op.drop_table('assignments_next_step_responses')
    op.drop_index(op.f('ix_gradebook_audit_organisation_id'), table_name='gradebook_audit')
    op.drop_index(op.f('ix_gradebook_audit_entry_id'), table_name='gradebook_audit')
    op.drop_table('gradebook_audit')
    op.drop_index(op.f('ix_assignments_feedback_submission_id'), table_name='assignments_feedback')
    op.drop_index(op.f('ix_assignments_feedback_pupil_id'), table_name='assignments_feedback')
    op.drop_index(op.f('ix_assignments_feedback_organisation_id'), table_name='assignments_feedback')
    op.drop_index(op.f('ix_assignments_feedback_assignment_id'), table_name='assignments_feedback')
    op.drop_table('assignments_feedback')
    op.drop_index(op.f('ix_retrieval_sets_organisation_id'), table_name='retrieval_sets')
    op.drop_index(op.f('ix_retrieval_sets_class_id'), table_name='retrieval_sets')
    op.drop_table('retrieval_sets')
    op.drop_index(op.f('ix_gradebook_groups_organisation_id'), table_name='gradebook_groups')
    op.drop_index(op.f('ix_gradebook_groups_class_id'), table_name='gradebook_groups')
    op.drop_table('gradebook_groups')
    op.drop_index(op.f('ix_gradebook_entries_pupil_id'), table_name='gradebook_entries')
    op.drop_index(op.f('ix_gradebook_entries_organisation_id'), table_name='gradebook_entries')
    op.drop_index(op.f('ix_gradebook_entries_class_id'), table_name='gradebook_entries')
    op.drop_index(op.f('ix_gradebook_entries_assignment_id'), table_name='gradebook_entries')
    op.drop_table('gradebook_entries')
    op.drop_index(op.f('ix_assignments_submissions_pupil_id'), table_name='assignments_submissions')
    op.drop_index(op.f('ix_assignments_submissions_organisation_id'), table_name='assignments_submissions')
    op.drop_index(op.f('ix_assignments_submissions_assignment_id'), table_name='assignments_submissions')
    op.drop_table('assignments_submissions')
    op.drop_index(op.f('ix_assignments_assignments_organisation_id'), table_name='assignments_assignments')
    op.drop_index(op.f('ix_assignments_assignments_class_id'), table_name='assignments_assignments')
    op.drop_table('assignments_assignments')
    op.drop_index(op.f('ix_assignments_rubrics_organisation_id'), table_name='assignments_rubrics')
    op.drop_index(op.f('ix_assignments_rubrics_family_id'), table_name='assignments_rubrics')
    op.drop_table('assignments_rubrics')
