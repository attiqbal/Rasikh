"""teacher-approved AI feedback (WS13): writing tasks, pupil drafts, teacher-released feedback
with any AI draft kept beside it, the log of every AI draft request, and parents' AI consent

No column holds a mark, score or band: nothing here is attainment or reported evidence.

Revision ID: r0009
Revises: r0008
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0009'
down_revision = 'r0008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('feedback_tasks',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('set_by', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('subject', sa.String(length=32), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('instructions', sa.Text(), nullable=False),
    sa.Column('criteria', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=True),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("language in ('ar','en')", name=op.f('ck_feedback_tasks_language')),
    sa.ForeignKeyConstraint(['set_by'], ['identity_users.id'], name=op.f('fk_feedback_tasks_set_by_identity_users')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_feedback_tasks_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_tasks')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_feedback_tasks_client_key')
    )
    op.create_index(op.f('ix_feedback_tasks_class_id'), 'feedback_tasks', ['class_id'], unique=False)
    op.create_index(op.f('ix_feedback_tasks_organisation_id'), 'feedback_tasks', ['organisation_id'], unique=False)
    op.create_table('feedback_submissions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('task_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('draft_no', sa.SmallInteger(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('safeguarding_flag', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['pupil_id'], ['identity_users.id'], name=op.f('fk_feedback_submissions_pupil_id_identity_users')),
    sa.ForeignKeyConstraint(['task_id'], ['feedback_tasks.id'], name=op.f('fk_feedback_submissions_task_id_feedback_tasks')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_submissions')),
    sa.UniqueConstraint('task_id', 'pupil_id', 'client_key', name='uq_feedback_submissions_client_key'),
    sa.UniqueConstraint('task_id', 'pupil_id', 'draft_no', name='uq_feedback_submissions_draft')
    )
    op.create_index(op.f('ix_feedback_submissions_organisation_id'), 'feedback_submissions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_feedback_submissions_pupil_id'), 'feedback_submissions', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_feedback_submissions_task_id'), 'feedback_submissions', ['task_id'], unique=False)
    op.create_table('feedback_ai_requests',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('submission_id', sa.Uuid(), nullable=False),
    sa.Column('requested_by', sa.Uuid(), nullable=False),
    sa.Column('prompt_version', sa.String(length=24), nullable=False),
    sa.Column('model', sa.String(length=48), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('reason', sa.String(length=48), nullable=True),
    sa.Column('fields_sent', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('chars_sent', sa.Integer(), server_default='0', nullable=False),
    sa.Column('masked_count', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("outcome in ('served','failed','rejected','refused','capped')", name=op.f('ck_feedback_ai_requests_outcome')),
    sa.ForeignKeyConstraint(['requested_by'], ['identity_users.id'], name=op.f('fk_feedback_ai_requests_requested_by_identity_users')),
    sa.ForeignKeyConstraint(['submission_id'], ['feedback_submissions.id'], name=op.f('fk_feedback_ai_requests_submission_id_feedback_submissions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_ai_requests'))
    )
    op.create_index(op.f('ix_feedback_ai_requests_class_id'), 'feedback_ai_requests', ['class_id'], unique=False)
    op.create_index(op.f('ix_feedback_ai_requests_organisation_id'), 'feedback_ai_requests', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_feedback_ai_requests_submission_id'), 'feedback_ai_requests', ['submission_id'], unique=False)
    op.create_table('feedback_feedback',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('submission_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('ai_draft', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('ai_draft_text', sa.Text(), nullable=True),
    sa.Column('ai_request_id', sa.Uuid(), nullable=True),
    sa.Column('body', sa.Text(), nullable=True),
    sa.Column('origin', sa.String(length=12), nullable=False),
    sa.Column('edit_share', sa.Float(), nullable=True),
    sa.Column('version', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('previous', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('released_by', sa.Uuid(), nullable=True),
    sa.Column('released_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('release_key', sa.String(length=64), nullable=True),
    sa.Column('seen_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("origin in ('ai_unchanged','ai_edited','teacher')", name=op.f('ck_feedback_feedback_origin')),
    sa.CheckConstraint("status <> 'released' OR body IS NOT NULL", name=op.f('ck_feedback_feedback_released_has_body')),
    sa.CheckConstraint("status in ('ai_draft','released')", name=op.f('ck_feedback_feedback_status')),
    sa.ForeignKeyConstraint(['ai_request_id'], ['feedback_ai_requests.id'], name=op.f('fk_feedback_feedback_ai_request_id_feedback_ai_requests')),
    sa.ForeignKeyConstraint(['released_by'], ['identity_users.id'], name=op.f('fk_feedback_feedback_released_by_identity_users')),
    sa.ForeignKeyConstraint(['submission_id'], ['feedback_submissions.id'], name=op.f('fk_feedback_feedback_submission_id_feedback_submissions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_feedback')),
    sa.UniqueConstraint('submission_id', name='uq_feedback_feedback_submission')
    )
    op.create_index(op.f('ix_feedback_feedback_organisation_id'), 'feedback_feedback', ['organisation_id'], unique=False)
    op.create_table('feedback_ai_consents',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('granted', sa.Boolean(), nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_feedback_ai_consents_parent_id_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['identity_users.id'], name=op.f('fk_feedback_ai_consents_pupil_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_ai_consents'))
    )
    op.create_index(op.f('ix_feedback_ai_consents_organisation_id'), 'feedback_ai_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_feedback_ai_consents_pupil_id'), 'feedback_ai_consents', ['pupil_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_feedback_ai_consents_pupil_id'), table_name='feedback_ai_consents')
    op.drop_index(op.f('ix_feedback_ai_consents_organisation_id'), table_name='feedback_ai_consents')
    op.drop_table('feedback_ai_consents')
    op.drop_index(op.f('ix_feedback_feedback_organisation_id'), table_name='feedback_feedback')
    op.drop_table('feedback_feedback')
    op.drop_index(op.f('ix_feedback_ai_requests_submission_id'), table_name='feedback_ai_requests')
    op.drop_index(op.f('ix_feedback_ai_requests_organisation_id'), table_name='feedback_ai_requests')
    op.drop_index(op.f('ix_feedback_ai_requests_class_id'), table_name='feedback_ai_requests')
    op.drop_table('feedback_ai_requests')
    op.drop_index(op.f('ix_feedback_submissions_task_id'), table_name='feedback_submissions')
    op.drop_index(op.f('ix_feedback_submissions_pupil_id'), table_name='feedback_submissions')
    op.drop_index(op.f('ix_feedback_submissions_organisation_id'), table_name='feedback_submissions')
    op.drop_table('feedback_submissions')
    op.drop_index(op.f('ix_feedback_tasks_organisation_id'), table_name='feedback_tasks')
    op.drop_index(op.f('ix_feedback_tasks_class_id'), table_name='feedback_tasks')
    op.drop_table('feedback_tasks')
