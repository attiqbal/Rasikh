"""ai layer (B9, Rasikh 2031): class AI controls (teacher allow/restrict, append-only), per-task
tutor settings, parents' pupil-AI consents, tutor sessions and turns (hint logs), lesson questions
with checked citations, copilot drafts and jobs, early-warning flags and follow-ups

No column holds a mark, score, band or rank. Class, lesson and assignment ids are plain UUIDs
(their tables belong to other streams). Pupils' words are masked and kept until `expires_at`.

Revision ID: r0022
Revises: r0012
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0022'
down_revision = 'r0012'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('copilot_class_controls',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('feature', sa.String(length=16), nullable=False),
    sa.Column('allowed', sa.Boolean(), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('set_by', sa.Uuid(), nullable=False),
    sa.Column('set_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.CheckConstraint("feature in ('task_tutor','ask_lesson','handwriting_read','ai_subject_genai')", name=op.f('ck_copilot_class_controls_feature')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_class_controls_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['set_by'], ['identity_users.id'], name=op.f('fk_copilot_class_controls_set_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_class_controls')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_copilot_class_controls_client_key')
    )
    op.create_index(op.f('ix_copilot_class_controls_class_id'), 'copilot_class_controls', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_class_controls_organisation_id'), 'copilot_class_controls', ['organisation_id'], unique=False)
    op.create_table('copilot_drafts',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=True),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('kind', sa.String(length=24), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('subject', sa.String(length=32), nullable=False),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('notes', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('reason', sa.String(length=48), nullable=True),
    sa.Column('draft', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('draft_text', sa.Text(), nullable=True),
    sa.Column('final_text', sa.Text(), nullable=True),
    sa.Column('edit_share', sa.Float(), nullable=True),
    sa.Column('prompt_version', sa.String(length=24), nullable=False),
    sa.Column('model', sa.String(length=48), nullable=False),
    sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
    sa.Column('chars_sent', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("kind in ('lesson_plan','differentiated_task','parent_message')", name=op.f('ck_copilot_drafts_kind')),
    sa.CheckConstraint("status in ('refused','failed','draft','used','discarded')", name=op.f('ck_copilot_drafts_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_drafts_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['teacher_id'], ['identity_users.id'], name=op.f('fk_copilot_drafts_teacher_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_drafts')),
    sa.UniqueConstraint('teacher_id', 'client_key', name='uq_copilot_drafts_client_key')
    )
    op.create_index(op.f('ix_copilot_drafts_class_id'), 'copilot_drafts', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_drafts_organisation_id'), 'copilot_drafts', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_drafts_requested_at'), 'copilot_drafts', ['requested_at'], unique=False)
    op.create_index(op.f('ix_copilot_drafts_teacher_id'), 'copilot_drafts', ['teacher_id'], unique=False)
    op.create_table('copilot_jobs',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('template', sa.String(length=24), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('subject', sa.String(length=32), nullable=False),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('notes', sa.Text(), nullable=False),
    sa.Column('steps', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('proposed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('signed_off_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status in ('proposed','done','cancelled')", name=op.f('ck_copilot_jobs_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_jobs_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['teacher_id'], ['identity_users.id'], name=op.f('fk_copilot_jobs_teacher_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_jobs')),
    sa.UniqueConstraint('teacher_id', 'client_key', name='uq_copilot_jobs_client_key')
    )
    op.create_index(op.f('ix_copilot_jobs_class_id'), 'copilot_jobs', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_jobs_organisation_id'), 'copilot_jobs', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_jobs_teacher_id'), 'copilot_jobs', ['teacher_id'], unique=False)
    op.create_table('copilot_task_settings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('mode', sa.String(length=8), nullable=False),
    sa.Column('hints', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('withheld', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('set_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("mode in ('off','hints')", name=op.f('ck_copilot_task_settings_mode')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_task_settings_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['set_by'], ['identity_users.id'], name=op.f('fk_copilot_task_settings_set_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_task_settings')),
    sa.UniqueConstraint('assignment_id', name='uq_copilot_task_settings_assignment_id')
    )
    op.create_index(op.f('ix_copilot_task_settings_class_id'), 'copilot_task_settings', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_task_settings_organisation_id'), 'copilot_task_settings', ['organisation_id'], unique=False)
    op.create_table('copilot_lesson_questions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('lesson_id', sa.Uuid(), nullable=False),
    sa.Column('lesson_version', sa.Integer(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=True),
    sa.Column('asked_by', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('question', sa.Text(), nullable=True),
    sa.Column('outcome', sa.String(length=12), nullable=False),
    sa.Column('reason', sa.String(length=48), nullable=True),
    sa.Column('answer', sa.Text(), nullable=True),
    sa.Column('citations', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('closest_section', sa.String(length=40), nullable=True),
    sa.Column('prompt_version', sa.String(length=24), nullable=False),
    sa.Column('model', sa.String(length=48), nullable=False),
    sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("outcome in ('served','not_covered','fell_back','refused','capped','safety')", name=op.f('ck_copilot_lesson_questions_outcome')),
    sa.ForeignKeyConstraint(['asked_by'], ['identity_users.id'], name=op.f('fk_copilot_lesson_questions_asked_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_lesson_questions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_copilot_lesson_questions_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_lesson_questions')),
    sa.UniqueConstraint('asked_by', 'client_key', name='uq_copilot_lesson_questions_client_key')
    )
    op.create_index(op.f('ix_copilot_lesson_questions_class_id'), 'copilot_lesson_questions', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_lesson_questions_expires_at'), 'copilot_lesson_questions', ['expires_at'], unique=False)
    op.create_index(op.f('ix_copilot_lesson_questions_lesson_id'), 'copilot_lesson_questions', ['lesson_id'], unique=False)
    op.create_index(op.f('ix_copilot_lesson_questions_organisation_id'), 'copilot_lesson_questions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_lesson_questions_pupil_id'), 'copilot_lesson_questions', ['pupil_id'], unique=False)
    op.create_table('copilot_pupil_consents',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('granted', sa.Boolean(), nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_pupil_consents_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_copilot_pupil_consents_parent_id_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_copilot_pupil_consents_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_pupil_consents'))
    )
    op.create_index(op.f('ix_copilot_pupil_consents_organisation_id'), 'copilot_pupil_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_pupil_consents_pupil_id'), 'copilot_pupil_consents', ['pupil_id'], unique=False)
    op.create_table('copilot_tutor_sessions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('top_level', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_tutor_sessions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_copilot_tutor_sessions_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_tutor_sessions')),
    sa.UniqueConstraint('assignment_id', 'pupil_id', name='uq_copilot_tutor_sessions_assignment_pupil')
    )
    op.create_index(op.f('ix_copilot_tutor_sessions_assignment_id'), 'copilot_tutor_sessions', ['assignment_id'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_sessions_class_id'), 'copilot_tutor_sessions', ['class_id'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_sessions_organisation_id'), 'copilot_tutor_sessions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_sessions_pupil_id'), 'copilot_tutor_sessions', ['pupil_id'], unique=False)
    op.create_table('early_warning_flags',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('rules_version', sa.String(length=12), nullable=False),
    sa.Column('reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('raised_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("status in ('open','followed_up')", name=op.f('ck_early_warning_flags_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_early_warning_flags_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_early_warning_flags_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_early_warning_flags')),
    sa.UniqueConstraint('class_id', 'pupil_id', 'week_start', name='uq_early_warning_flags_class_pupil_week')
    )
    op.create_index(op.f('ix_early_warning_flags_class_id'), 'early_warning_flags', ['class_id'], unique=False)
    op.create_index(op.f('ix_early_warning_flags_organisation_id'), 'early_warning_flags', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_early_warning_flags_pupil_id'), 'early_warning_flags', ['pupil_id'], unique=False)
    op.create_table('copilot_tutor_turns',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('source', sa.String(length=8), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('reason', sa.String(length=48), nullable=True),
    sa.Column('prompt_version', sa.String(length=24), nullable=False),
    sa.Column('model', sa.String(length=48), nullable=False),
    sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('hint', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("outcome in ('served','fell_back','refused','capped','safety')", name=op.f('ck_copilot_tutor_turns_outcome')),
    sa.CheckConstraint("source in ('ai','teacher','generic','safety','none')", name=op.f('ck_copilot_tutor_turns_source')),
    sa.CheckConstraint('level between 0 and 3', name=op.f('ck_copilot_tutor_turns_level')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_copilot_tutor_turns_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_copilot_tutor_turns_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['session_id'], ['copilot_tutor_sessions.id'], name=op.f('fk_copilot_tutor_turns_session_id_copilot_tutor_sessions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_copilot_tutor_turns')),
    sa.UniqueConstraint('session_id', 'client_key', name='uq_copilot_tutor_turns_client_key')
    )
    op.create_index(op.f('ix_copilot_tutor_turns_expires_at'), 'copilot_tutor_turns', ['expires_at'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_turns_organisation_id'), 'copilot_tutor_turns', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_turns_pupil_id'), 'copilot_tutor_turns', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_copilot_tutor_turns_session_id'), 'copilot_tutor_turns', ['session_id'], unique=False)
    op.create_table('early_warning_followups',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('flag_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=24), nullable=False),
    sa.Column('note', sa.String(length=300), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("action in ('talked_with_pupil','contacted_family','adjusted_teaching','referred_welfare','no_action_needed')", name=op.f('ck_early_warning_followups_action')),
    sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'], name=op.f('fk_early_warning_followups_actor_id_identity_users')),
    sa.ForeignKeyConstraint(['flag_id'], ['early_warning_flags.id'], name=op.f('fk_early_warning_followups_flag_id_early_warning_flags')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_early_warning_followups_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_early_warning_followups_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_early_warning_followups')),
    sa.UniqueConstraint('flag_id', 'client_key', name='uq_early_warning_followups_client_key')
    )
    op.create_index(op.f('ix_early_warning_followups_flag_id'), 'early_warning_followups', ['flag_id'], unique=False)
    op.create_index(op.f('ix_early_warning_followups_organisation_id'), 'early_warning_followups', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_early_warning_followups_pupil_id'), 'early_warning_followups', ['pupil_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_early_warning_followups_pupil_id'), table_name='early_warning_followups')
    op.drop_index(op.f('ix_early_warning_followups_organisation_id'), table_name='early_warning_followups')
    op.drop_index(op.f('ix_early_warning_followups_flag_id'), table_name='early_warning_followups')
    op.drop_table('early_warning_followups')
    op.drop_index(op.f('ix_copilot_tutor_turns_session_id'), table_name='copilot_tutor_turns')
    op.drop_index(op.f('ix_copilot_tutor_turns_pupil_id'), table_name='copilot_tutor_turns')
    op.drop_index(op.f('ix_copilot_tutor_turns_organisation_id'), table_name='copilot_tutor_turns')
    op.drop_index(op.f('ix_copilot_tutor_turns_expires_at'), table_name='copilot_tutor_turns')
    op.drop_table('copilot_tutor_turns')
    op.drop_index(op.f('ix_early_warning_flags_pupil_id'), table_name='early_warning_flags')
    op.drop_index(op.f('ix_early_warning_flags_organisation_id'), table_name='early_warning_flags')
    op.drop_index(op.f('ix_early_warning_flags_class_id'), table_name='early_warning_flags')
    op.drop_table('early_warning_flags')
    op.drop_index(op.f('ix_copilot_tutor_sessions_pupil_id'), table_name='copilot_tutor_sessions')
    op.drop_index(op.f('ix_copilot_tutor_sessions_organisation_id'), table_name='copilot_tutor_sessions')
    op.drop_index(op.f('ix_copilot_tutor_sessions_class_id'), table_name='copilot_tutor_sessions')
    op.drop_index(op.f('ix_copilot_tutor_sessions_assignment_id'), table_name='copilot_tutor_sessions')
    op.drop_table('copilot_tutor_sessions')
    op.drop_index(op.f('ix_copilot_pupil_consents_pupil_id'), table_name='copilot_pupil_consents')
    op.drop_index(op.f('ix_copilot_pupil_consents_organisation_id'), table_name='copilot_pupil_consents')
    op.drop_table('copilot_pupil_consents')
    op.drop_index(op.f('ix_copilot_lesson_questions_pupil_id'), table_name='copilot_lesson_questions')
    op.drop_index(op.f('ix_copilot_lesson_questions_organisation_id'), table_name='copilot_lesson_questions')
    op.drop_index(op.f('ix_copilot_lesson_questions_lesson_id'), table_name='copilot_lesson_questions')
    op.drop_index(op.f('ix_copilot_lesson_questions_expires_at'), table_name='copilot_lesson_questions')
    op.drop_index(op.f('ix_copilot_lesson_questions_class_id'), table_name='copilot_lesson_questions')
    op.drop_table('copilot_lesson_questions')
    op.drop_index(op.f('ix_copilot_task_settings_organisation_id'), table_name='copilot_task_settings')
    op.drop_index(op.f('ix_copilot_task_settings_class_id'), table_name='copilot_task_settings')
    op.drop_table('copilot_task_settings')
    op.drop_index(op.f('ix_copilot_jobs_teacher_id'), table_name='copilot_jobs')
    op.drop_index(op.f('ix_copilot_jobs_organisation_id'), table_name='copilot_jobs')
    op.drop_index(op.f('ix_copilot_jobs_class_id'), table_name='copilot_jobs')
    op.drop_table('copilot_jobs')
    op.drop_index(op.f('ix_copilot_drafts_teacher_id'), table_name='copilot_drafts')
    op.drop_index(op.f('ix_copilot_drafts_requested_at'), table_name='copilot_drafts')
    op.drop_index(op.f('ix_copilot_drafts_organisation_id'), table_name='copilot_drafts')
    op.drop_index(op.f('ix_copilot_drafts_class_id'), table_name='copilot_drafts')
    op.drop_table('copilot_drafts')
    op.drop_index(op.f('ix_copilot_class_controls_organisation_id'), table_name='copilot_class_controls')
    op.drop_index(op.f('ix_copilot_class_controls_class_id'), table_name='copilot_class_controls')
    op.drop_table('copilot_class_controls')
