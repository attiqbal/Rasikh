"""B10 open standards and exams (Rasikh 2031): LTI 1.3 platforms, login states, user links and
launch audit; QTI import runs and staged items; CASE export log; Open Badges achievements and
awards; agent API clients and call log; qualifying-exam prep enrolments on the exam engine.

Also widens identity consent methods with 'school': for a school pupil's exam-prep study profile,
consent is the school's recorded pupil consent (schools_pupil_consents); the identity record
names the staff member who enrolled the pupil and points at that basis.

Revision ID: r0023
Revises: r0022
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0023'
down_revision = 'r0022'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('interop_case_exports',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('framework_code', sa.String(length=64), nullable=False),
    sa.Column('framework_hash', sa.String(length=64), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('requested_by', sa.Uuid(), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['requested_by'], ['identity_users.id'], name=op.f('fk_interop_case_exports_requested_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_case_exports'))
    )
    op.create_index(op.f('ix_interop_case_exports_framework_code'), 'interop_case_exports', ['framework_code'], unique=False)
    op.create_table('interop_agent_clients',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('purpose', sa.String(length=300), nullable=False),
    sa.Column('scopes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('token_prefix', sa.String(length=12), nullable=False),
    sa.Column('token_hash', sa.String(length=200), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_by', sa.Uuid(), nullable=True),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_interop_agent_clients_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_agent_clients_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['revoked_by'], ['identity_users.id'], name=op.f('fk_interop_agent_clients_revoked_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_agent_clients')),
    sa.UniqueConstraint('token_prefix', name=op.f('uq_interop_agent_clients_token_prefix'))
    )
    op.create_index(op.f('ix_interop_agent_clients_organisation_id'), 'interop_agent_clients', ['organisation_id'], unique=False)
    op.create_table('interop_badge_achievements',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('framework_code', sa.String(length=64), nullable=False),
    sa.Column('standard_code', sa.String(length=32), nullable=False),
    sa.Column('name_ar', sa.String(length=200), nullable=True),
    sa.Column('name_en', sa.String(length=200), nullable=True),
    sa.Column('criteria_ar', sa.Text(), nullable=True),
    sa.Column('criteria_en', sa.Text(), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('retired_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_interop_badge_achievements_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_badge_achievements_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_badge_achievements')),
    sa.UniqueConstraint('organisation_id', 'standard_code', name='uq_interop_badge_achievements_standard')
    )
    op.create_index(op.f('ix_interop_badge_achievements_organisation_id'), 'interop_badge_achievements', ['organisation_id'], unique=False)
    op.create_table('interop_lti_platforms',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('issuer', sa.String(length=255), nullable=False),
    sa.Column('client_id', sa.String(length=255), nullable=False),
    sa.Column('deployment_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('auth_login_url', sa.String(length=500), nullable=False),
    sa.Column('jwks_url', sa.String(length=500), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='active', nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('active','disabled')", name=op.f('ck_interop_lti_platforms_status')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_interop_lti_platforms_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_lti_platforms_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_lti_platforms')),
    sa.UniqueConstraint('issuer', 'client_id', name='uq_interop_lti_platforms_issuer_client')
    )
    op.create_index(op.f('ix_interop_lti_platforms_organisation_id'), 'interop_lti_platforms', ['organisation_id'], unique=False)
    op.create_table('interop_qti_import_runs',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('started_by', sa.Uuid(), nullable=False),
    sa.Column('filename', sa.String(length=200), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('items_found', sa.Integer(), nullable=False),
    sa.Column('items_staged', sa.Integer(), nullable=False),
    sa.Column('errors', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_qti_import_runs_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['started_by'], ['identity_users.id'], name=op.f('fk_interop_qti_import_runs_started_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_qti_import_runs'))
    )
    op.create_index(op.f('ix_interop_qti_import_runs_organisation_id'), 'interop_qti_import_runs', ['organisation_id'], unique=False)
    op.create_table('exam_prep_enrolments',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('exam_code', sa.String(length=16), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('enrolled_by', sa.Uuid(), nullable=False),
    sa.Column('enrolled_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ended_by', sa.Uuid(), nullable=True),
    sa.CheckConstraint('(ended_at is null) = (ended_by is null)', name=op.f('ck_exam_prep_enrolments_ended_pair')),
    sa.ForeignKeyConstraint(['ended_by'], ['identity_users.id'], name=op.f('fk_exam_prep_enrolments_ended_by_identity_users')),
    sa.ForeignKeyConstraint(['enrolled_by'], ['identity_users.id'], name=op.f('fk_exam_prep_enrolments_enrolled_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_exam_prep_enrolments_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_exam_prep_enrolments_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_exam_prep_enrolments_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_exam_prep_enrolments'))
    )
    op.create_index(op.f('ix_exam_prep_enrolments_organisation_id'), 'exam_prep_enrolments', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_exam_prep_enrolments_pupil_id'), 'exam_prep_enrolments', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_exam_prep_enrolments_student_profile_id'), 'exam_prep_enrolments', ['student_profile_id'], unique=False)
    op.create_index('uq_exam_prep_enrolments_live', 'exam_prep_enrolments', ['pupil_id', 'exam_code'], unique=True, postgresql_where=sa.text('ended_at is null'))
    op.create_table('interop_agent_calls',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('client_id', sa.Uuid(), nullable=True),
    sa.Column('organisation_id', sa.Uuid(), nullable=True),
    sa.Column('scope', sa.String(length=40), nullable=False),
    sa.Column('route', sa.String(length=120), nullable=False),
    sa.Column('status_code', sa.SmallInteger(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['client_id'], ['interop_agent_clients.id'], name=op.f('fk_interop_agent_calls_client_id_interop_agent_clients'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_agent_calls_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_agent_calls'))
    )
    op.create_index(op.f('ix_interop_agent_calls_client_id'), 'interop_agent_calls', ['client_id'], unique=False)
    op.create_index(op.f('ix_interop_agent_calls_organisation_id'), 'interop_agent_calls', ['organisation_id'], unique=False)
    op.create_table('interop_badge_awards',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('achievement_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('evidence_source', sa.String(length=12), nullable=False),
    sa.Column('evidence_ref', sa.String(length=100), nullable=True),
    sa.Column('awarded_by', sa.Uuid(), nullable=False),
    sa.Column('awarded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_by', sa.Uuid(), nullable=True),
    sa.Column('revoke_reason', sa.String(length=200), nullable=True),
    sa.CheckConstraint("evidence_source in ('teacher','supervised','oral','project')", name=op.f('ck_interop_badge_awards_evidence_source')),
    sa.CheckConstraint('(revoked_at is null) = (revoked_by is null)', name=op.f('ck_interop_badge_awards_revoked_pair')),
    sa.ForeignKeyConstraint(['achievement_id'], ['interop_badge_achievements.id'], name=op.f('fk_interop_badge_awards_achievement_id_interop_badge_achievements')),
    sa.ForeignKeyConstraint(['awarded_by'], ['identity_users.id'], name=op.f('fk_interop_badge_awards_awarded_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_badge_awards_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_interop_badge_awards_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['revoked_by'], ['identity_users.id'], name=op.f('fk_interop_badge_awards_revoked_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_badge_awards'))
    )
    op.create_index(op.f('ix_interop_badge_awards_achievement_id'), 'interop_badge_awards', ['achievement_id'], unique=False)
    op.create_index(op.f('ix_interop_badge_awards_organisation_id'), 'interop_badge_awards', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_interop_badge_awards_pupil_id'), 'interop_badge_awards', ['pupil_id'], unique=False)
    op.create_index('uq_interop_badge_awards_live', 'interop_badge_awards', ['achievement_id', 'pupil_id'], unique=True, postgresql_where=sa.text('revoked_at is null'))
    op.create_table('interop_lti_launches',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('platform_id', sa.Uuid(), nullable=False),
    sa.Column('subject_hash', sa.String(length=64), nullable=True),
    sa.Column('message_type', sa.String(length=64), nullable=True),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('reason', sa.String(length=80), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("outcome in ('signed_in','unlinked','refused')", name=op.f('ck_interop_lti_launches_outcome')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_lti_launches_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['platform_id'], ['interop_lti_platforms.id'], name=op.f('fk_interop_lti_launches_platform_id_interop_lti_platforms'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_lti_launches'))
    )
    op.create_index(op.f('ix_interop_lti_launches_organisation_id'), 'interop_lti_launches', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_interop_lti_launches_platform_id'), 'interop_lti_launches', ['platform_id'], unique=False)
    op.create_table('interop_lti_login_states',
    sa.Column('state_hash', sa.String(length=64), nullable=False),
    sa.Column('platform_id', sa.Uuid(), nullable=False),
    sa.Column('nonce', sa.String(length=64), nullable=False),
    sa.Column('target_link_uri', sa.String(length=500), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('handoff_hash', sa.String(length=64), nullable=True),
    sa.Column('handoff_expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('handoff_used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('person_id', sa.Uuid(), nullable=True),
    sa.Column('subject', sa.String(length=255), nullable=True),
    sa.ForeignKeyConstraint(['platform_id'], ['interop_lti_platforms.id'], name=op.f('fk_interop_lti_login_states_platform_id_interop_lti_platforms'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_interop_lti_login_states_person_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('state_hash', name=op.f('pk_interop_lti_login_states')),
    sa.UniqueConstraint('nonce', name=op.f('uq_interop_lti_login_states_nonce')),
    sa.UniqueConstraint('handoff_hash', name=op.f('uq_interop_lti_login_states_handoff_hash'))
    )
    op.create_index(op.f('ix_interop_lti_login_states_platform_id'), 'interop_lti_login_states', ['platform_id'], unique=False)
    op.create_table('interop_lti_user_links',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('platform_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=255), nullable=False),
    sa.Column('person_id', sa.Uuid(), nullable=False),
    sa.Column('linked_by', sa.Uuid(), nullable=False),
    sa.Column('linked_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['linked_by'], ['identity_users.id'], name=op.f('fk_interop_lti_user_links_linked_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_lti_user_links_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_interop_lti_user_links_person_id_identity_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['platform_id'], ['interop_lti_platforms.id'], name=op.f('fk_interop_lti_user_links_platform_id_interop_lti_platforms'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_lti_user_links')),
    sa.UniqueConstraint('platform_id', 'subject', name='uq_interop_lti_user_links_subject')
    )
    op.create_index(op.f('ix_interop_lti_user_links_organisation_id'), 'interop_lti_user_links', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_interop_lti_user_links_person_id'), 'interop_lti_user_links', ['person_id'], unique=False)
    op.create_index(op.f('ix_interop_lti_user_links_platform_id'), 'interop_lti_user_links', ['platform_id'], unique=False)
    op.create_table('interop_qti_items',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('run_id', sa.Uuid(), nullable=False),
    sa.Column('identifier', sa.String(length=100), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('language', sa.String(length=8), nullable=True),
    sa.Column('interaction', sa.String(length=12), nullable=False),
    sa.Column('content', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('standard_codes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='staged', nullable=False),
    sa.Column('reviewed_by', sa.Uuid(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("interaction in ('choice','text_entry')", name=op.f('ck_interop_qti_items_interaction')),
    sa.CheckConstraint("status in ('staged','accepted','rejected')", name=op.f('ck_interop_qti_items_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_interop_qti_items_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['reviewed_by'], ['identity_users.id'], name=op.f('fk_interop_qti_items_reviewed_by_identity_users')),
    sa.ForeignKeyConstraint(['run_id'], ['interop_qti_import_runs.id'], name=op.f('fk_interop_qti_items_run_id_interop_qti_import_runs'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interop_qti_items')),
    sa.UniqueConstraint('organisation_id', 'identifier', 'content_hash', name='uq_interop_qti_items_identity')
    )
    op.create_index(op.f('ix_interop_qti_items_organisation_id'), 'interop_qti_items', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_interop_qti_items_run_id'), 'interop_qti_items', ['run_id'], unique=False)
    op.drop_constraint(op.f('ck_identity_consent_records_method'), 'identity_consent_records', type_='check')
    op.create_check_constraint('method', 'identity_consent_records',
                               "method in ('email_link','in_app','support','school')")


def downgrade() -> None:
    op.drop_constraint(op.f('ck_identity_consent_records_method'), 'identity_consent_records', type_='check')
    op.create_check_constraint('method', 'identity_consent_records',
                               "method in ('email_link','in_app','support')")
    op.drop_index(op.f('ix_interop_qti_items_run_id'), table_name='interop_qti_items')
    op.drop_index(op.f('ix_interop_qti_items_organisation_id'), table_name='interop_qti_items')
    op.drop_table('interop_qti_items')
    op.drop_index(op.f('ix_interop_lti_user_links_platform_id'), table_name='interop_lti_user_links')
    op.drop_index(op.f('ix_interop_lti_user_links_person_id'), table_name='interop_lti_user_links')
    op.drop_index(op.f('ix_interop_lti_user_links_organisation_id'), table_name='interop_lti_user_links')
    op.drop_table('interop_lti_user_links')
    op.drop_index(op.f('ix_interop_lti_login_states_platform_id'), table_name='interop_lti_login_states')
    op.drop_table('interop_lti_login_states')
    op.drop_index(op.f('ix_interop_lti_launches_platform_id'), table_name='interop_lti_launches')
    op.drop_index(op.f('ix_interop_lti_launches_organisation_id'), table_name='interop_lti_launches')
    op.drop_table('interop_lti_launches')
    op.drop_index('uq_interop_badge_awards_live', table_name='interop_badge_awards', postgresql_where=sa.text('revoked_at is null'))
    op.drop_index(op.f('ix_interop_badge_awards_pupil_id'), table_name='interop_badge_awards')
    op.drop_index(op.f('ix_interop_badge_awards_organisation_id'), table_name='interop_badge_awards')
    op.drop_index(op.f('ix_interop_badge_awards_achievement_id'), table_name='interop_badge_awards')
    op.drop_table('interop_badge_awards')
    op.drop_index(op.f('ix_interop_agent_calls_organisation_id'), table_name='interop_agent_calls')
    op.drop_index(op.f('ix_interop_agent_calls_client_id'), table_name='interop_agent_calls')
    op.drop_table('interop_agent_calls')
    op.drop_index('uq_exam_prep_enrolments_live', table_name='exam_prep_enrolments', postgresql_where=sa.text('ended_at is null'))
    op.drop_index(op.f('ix_exam_prep_enrolments_student_profile_id'), table_name='exam_prep_enrolments')
    op.drop_index(op.f('ix_exam_prep_enrolments_pupil_id'), table_name='exam_prep_enrolments')
    op.drop_index(op.f('ix_exam_prep_enrolments_organisation_id'), table_name='exam_prep_enrolments')
    op.drop_table('exam_prep_enrolments')
    op.drop_index(op.f('ix_interop_qti_import_runs_organisation_id'), table_name='interop_qti_import_runs')
    op.drop_table('interop_qti_import_runs')
    op.drop_index(op.f('ix_interop_lti_platforms_organisation_id'), table_name='interop_lti_platforms')
    op.drop_table('interop_lti_platforms')
    op.drop_index(op.f('ix_interop_badge_achievements_organisation_id'), table_name='interop_badge_achievements')
    op.drop_table('interop_badge_achievements')
    op.drop_index(op.f('ix_interop_agent_clients_organisation_id'), table_name='interop_agent_clients')
    op.drop_table('interop_agent_clients')
    op.drop_index(op.f('ix_interop_case_exports_framework_code'), table_name='interop_case_exports')
    op.drop_table('interop_case_exports')
