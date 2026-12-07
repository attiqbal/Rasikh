"""learning loop (WS4): assessment windows, parallel forms, anchor items, class assignments,
sittings, answers, an answer-details table keyed by answer id (hints, time, confidence,
integrity flags), per-standard attainment, focus standards and track history

Depends on WS2's standards (r0001) and WS3's schools (r0002), and joins the two into one head.
Pupils are schools_pupils rows; staff are identity users.

Revision ID: r0003
Revises: r0001, r0002
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0003'
down_revision = ('r0001', 'r0002')
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learning_loop_forms',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('set_key', sa.String(length=64), nullable=False),
    sa.Column('label', sa.String(length=1), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('track', sa.String(length=12), nullable=True),
    sa.Column('provenance', sa.String(length=20), nullable=False),
    sa.Column('forms_version', sa.String(length=24), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("label in ('A','B')", name=op.f('ck_learning_loop_forms_label')),
    sa.CheckConstraint("provenance in ('official','placeholder','unofficial_mapping')", name=op.f('ck_learning_loop_forms_provenance')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_forms')),
    sa.UniqueConstraint('set_key', 'label', name=op.f('uq_learning_loop_forms_set_key_label'))
    )
    op.create_index(op.f('ix_learning_loop_forms_set_key'), 'learning_loop_forms', ['set_key'], unique=False)
    op.create_table('learning_loop_answer_details',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('answer_source', sa.String(length=10), nullable=False),
    sa.Column('answer_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=True),
    sa.Column('hints_used', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('time_ms', sa.Integer(), nullable=True),
    sa.Column('confidence', sa.String(length=5), nullable=True),
    sa.Column('rapid_guess', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('implausible_change', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('flags_version', sa.String(length=16), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("answer_source in ('loop','practice')", name=op.f('ck_learning_loop_answer_details_answer_source')),
    sa.CheckConstraint("confidence in ('sure','think','guess')", name=op.f('ck_learning_loop_answer_details_confidence')),
    sa.CheckConstraint('hints_used between 0 and 3', name=op.f('ck_learning_loop_answer_details_hints_used')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_answer_details_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_answer_details')),
    sa.UniqueConstraint('answer_source', 'answer_id', name=op.f('uq_learning_loop_answer_details_answer_source_answer_id'))
    )
    op.create_index(op.f('ix_learning_loop_answer_details_organisation_id'), 'learning_loop_answer_details', ['organisation_id'], unique=False)
    op.create_table('learning_loop_windows',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('scope_level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=True),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('supervised', sa.Boolean(), nullable=False),
    sa.Column('locked', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('measurement_profile', sa.String(length=32), nullable=False),
    sa.Column('form_set_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("kind in ('diagnostic','recheck','check_in')", name=op.f('ck_learning_loop_windows_kind')),
    sa.CheckConstraint('(scope_level = 3) = (organisation_id is not null)', name=op.f('ck_learning_loop_windows_school_window_has_org')),
    sa.CheckConstraint('closes_at > opens_at', name=op.f('ck_learning_loop_windows_closes_after_open')),
    sa.CheckConstraint('not locked or scope_level in (1,2)', name=op.f('ck_learning_loop_windows_only_authority_locks')),
    sa.CheckConstraint('scope_level in (1,2,3)', name=op.f('ck_learning_loop_windows_scope_level')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_learning_loop_windows_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_windows_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_windows')),
    sa.UniqueConstraint('scope_id', 'client_key', name=op.f('uq_learning_loop_windows_scope_id_client_key'))
    )
    op.create_index(op.f('ix_learning_loop_windows_organisation_id'), 'learning_loop_windows', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_windows_scope_id'), 'learning_loop_windows', ['scope_id'], unique=False)
    op.create_table('learning_loop_assignments',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('window_id', sa.Uuid(), nullable=True),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('notify_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(kind = 'practice') = (window_id is null)", name=op.f('ck_learning_loop_assignments_checks_have_window')),
    sa.CheckConstraint("kind in ('diagnostic','recheck','check_in','practice')", name=op.f('ck_learning_loop_assignments_kind')),
    sa.CheckConstraint('closes_at > opens_at', name=op.f('ck_learning_loop_assignments_closes_after_open')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_learning_loop_assignments_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_learning_loop_assignments_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_assignments_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['window_id'], ['learning_loop_windows.id'], name=op.f('fk_learning_loop_assignments_window_id_learning_loop_windows')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_assignments')),
    sa.UniqueConstraint('class_id', 'client_key', name=op.f('uq_learning_loop_assignments_class_id_client_key'))
    )
    op.create_index(op.f('ix_learning_loop_assignments_class_id'), 'learning_loop_assignments', ['class_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_assignments_organisation_id'), 'learning_loop_assignments', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_assignments_window_id'), 'learning_loop_assignments', ['window_id'], unique=False)
    op.create_table('learning_loop_track_history',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('track', sa.String(length=12), nullable=False),
    sa.Column('method', sa.String(length=16), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=False),
    sa.Column('set_by', sa.Uuid(), nullable=False),
    sa.Column('set_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("method in ('school','placement_test')", name=op.f('ck_learning_loop_track_history_method')),
    sa.CheckConstraint("track in ('native','additional')", name=op.f('ck_learning_loop_track_history_track')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_track_history_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learning_loop_track_history_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['set_by'], ['identity_users.id'], name=op.f('fk_learning_loop_track_history_set_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_track_history'))
    )
    op.create_index(op.f('ix_learning_loop_track_history_organisation_id'), 'learning_loop_track_history', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_track_history_pupil_id'), 'learning_loop_track_history', ['pupil_id'], unique=False)
    op.create_table('learning_loop_anchor_items',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('scope_level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('provenance', sa.String(length=20), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("provenance in ('official','placeholder','unofficial_mapping')", name=op.f('ck_learning_loop_anchor_items_provenance')),
    sa.CheckConstraint('scope_level in (1,2)', name=op.f('ck_learning_loop_anchor_items_authority_scope')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_learning_loop_anchor_items_created_by_identity_users')),
    sa.ForeignKeyConstraint(['question_version_id'], ['question_bank_question_versions.id'], name=op.f('fk_learning_loop_anchor_items_question_version_id_question_bank_question_versions')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learning_loop_anchor_items_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_anchor_items')),
    sa.UniqueConstraint('question_version_id', 'scope_id', name=op.f('uq_learning_loop_anchor_items_question_version_id_scope_id'))
    )
    op.create_index(op.f('ix_learning_loop_anchor_items_question_version_id'), 'learning_loop_anchor_items', ['question_version_id'], unique=False)
    op.create_table('learning_loop_form_items',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('form_id', sa.Uuid(), nullable=False),
    sa.Column('position', sa.SmallInteger(), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('is_anchor', sa.Boolean(), server_default='false', nullable=False),
    sa.ForeignKeyConstraint(['form_id'], ['learning_loop_forms.id'], name=op.f('fk_learning_loop_form_items_form_id_learning_loop_forms'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['question_version_id'], ['question_bank_question_versions.id'], name=op.f('fk_learning_loop_form_items_question_version_id_question_bank_question_versions')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learning_loop_form_items_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_form_items')),
    sa.UniqueConstraint('form_id', 'position', name=op.f('uq_learning_loop_form_items_form_id_position')),
    sa.UniqueConstraint('form_id', 'question_version_id', name=op.f('uq_learning_loop_form_items_form_id_question_version_id'))
    )
    op.create_index(op.f('ix_learning_loop_form_items_form_id'), 'learning_loop_form_items', ['form_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_form_items_question_version_id'), 'learning_loop_form_items', ['question_version_id'], unique=False)
    op.create_table('learning_loop_sittings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('assignment_id', sa.Uuid(), nullable=False),
    sa.Column('window_id', sa.Uuid(), nullable=True),
    sa.Column('form_id', sa.Uuid(), nullable=True),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('tier', sa.String(length=16), nullable=False),
    sa.Column('items', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='in_progress', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=16), nullable=False),
    sa.Column('integrity', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status in ('in_progress','submitted','capped','closed')", name=op.f('ck_learning_loop_sittings_status')),
    sa.CheckConstraint("tier in ('practice','school_check','national_check')", name=op.f('ck_learning_loop_sittings_tier')),
    sa.ForeignKeyConstraint(['assignment_id'], ['learning_loop_assignments.id'], name=op.f('fk_learning_loop_sittings_assignment_id_learning_loop_assignments')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_learning_loop_sittings_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['form_id'], ['learning_loop_forms.id'], name=op.f('fk_learning_loop_sittings_form_id_learning_loop_forms')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_sittings_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learning_loop_sittings_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['window_id'], ['learning_loop_windows.id'], name=op.f('fk_learning_loop_sittings_window_id_learning_loop_windows')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_sittings')),
    sa.UniqueConstraint('assignment_id', 'pupil_id', 'client_key', name=op.f('uq_learning_loop_sittings_assignment_id_pupil_id_client_key'))
    )
    op.create_index(op.f('ix_learning_loop_sittings_assignment_id'), 'learning_loop_sittings', ['assignment_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_sittings_class_id'), 'learning_loop_sittings', ['class_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_sittings_organisation_id'), 'learning_loop_sittings', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_sittings_pupil_id'), 'learning_loop_sittings', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_sittings_window_id'), 'learning_loop_sittings', ['window_id'], unique=False)
    op.create_table('learning_loop_answers',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('sitting_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('answer', sa.String(length=64), nullable=False),
    sa.Column('is_correct', sa.Boolean(), nullable=True),
    sa.Column('revision', sa.Integer(), server_default='1', nullable=False),
    sa.Column('wrong_to_right', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('first_answered_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_changed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_answers_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['question_version_id'], ['question_bank_question_versions.id'], name=op.f('fk_learning_loop_answers_question_version_id_question_bank_question_versions')),
    sa.ForeignKeyConstraint(['sitting_id'], ['learning_loop_sittings.id'], name=op.f('fk_learning_loop_answers_sitting_id_learning_loop_sittings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learning_loop_answers_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_answers')),
    sa.UniqueConstraint('sitting_id', 'question_version_id', name=op.f('uq_learning_loop_answers_sitting_id_question_version_id'))
    )
    op.create_index(op.f('ix_learning_loop_answers_organisation_id'), 'learning_loop_answers', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_answers_sitting_id'), 'learning_loop_answers', ['sitting_id'], unique=False)
    op.create_table('learning_loop_attainment',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('sitting_id', sa.Uuid(), nullable=False),
    sa.Column('window_id', sa.Uuid(), nullable=True),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('tier', sa.String(length=16), nullable=False),
    sa.Column('reportable', sa.Boolean(), nullable=False),
    sa.Column('n', sa.SmallInteger(), nullable=False),
    sa.Column('correct', sa.SmallInteger(), nullable=False),
    sa.Column('excluded', sa.SmallInteger(), nullable=False),
    sa.Column('share', sa.Float(), nullable=True),
    sa.Column('lower', sa.Float(), nullable=True),
    sa.Column('upper', sa.Float(), nullable=True),
    sa.Column('band', sa.SmallInteger(), nullable=True),
    sa.Column('band_best', sa.SmallInteger(), nullable=True),
    sa.Column('band_worst', sa.SmallInteger(), nullable=True),
    sa.Column('below_minimum', sa.Boolean(), nullable=False),
    sa.Column('low_n', sa.Boolean(), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('profile_key', sa.String(length=32), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=16), nullable=False),
    sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("not reportable or tier <> 'practice'", name=op.f('ck_learning_loop_attainment_practice_never_reported')),
    sa.CheckConstraint("tier in ('practice','school_check','national_check')", name=op.f('ck_learning_loop_attainment_tier')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_attainment_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learning_loop_attainment_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['sitting_id'], ['learning_loop_sittings.id'], name=op.f('fk_learning_loop_attainment_sitting_id_learning_loop_sittings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learning_loop_attainment_standard_id_standards_standards')),
    sa.ForeignKeyConstraint(['window_id'], ['learning_loop_windows.id'], name=op.f('fk_learning_loop_attainment_window_id_learning_loop_windows')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_attainment')),
    sa.UniqueConstraint('sitting_id', 'standard_id', 'method_version', name=op.f('uq_learning_loop_attainment_sitting_id_standard_id_method_version'))
    )
    op.create_index(op.f('ix_learning_loop_attainment_organisation_id'), 'learning_loop_attainment', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_attainment_pupil_id'), 'learning_loop_attainment', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_attainment_sitting_id'), 'learning_loop_attainment', ['sitting_id'], unique=False)
    op.create_table('learning_loop_focus',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('from_sitting_id', sa.Uuid(), nullable=True),
    sa.Column('position', sa.SmallInteger(), nullable=False),
    sa.Column('reason', sa.String(length=16), nullable=False),
    sa.Column('set_by', sa.String(length=8), nullable=False),
    sa.Column('set_by_user', sa.Uuid(), nullable=True),
    sa.Column('plan_version', sa.String(length=16), nullable=False),
    sa.Column('status', sa.String(length=8), server_default='active', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("reason in ('below_minimum','not_yet_secure','prerequisite','teacher')", name=op.f('ck_learning_loop_focus_reason')),
    sa.CheckConstraint("set_by in ('rasikh','teacher')", name=op.f('ck_learning_loop_focus_set_by')),
    sa.CheckConstraint("status in ('active','met','removed')", name=op.f('ck_learning_loop_focus_status')),
    sa.ForeignKeyConstraint(['from_sitting_id'], ['learning_loop_sittings.id'], name=op.f('fk_learning_loop_focus_from_sitting_id_learning_loop_sittings')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learning_loop_focus_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learning_loop_focus_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['set_by_user'], ['identity_users.id'], name=op.f('fk_learning_loop_focus_set_by_user_identity_users')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learning_loop_focus_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_loop_focus'))
    )
    op.create_index(op.f('ix_learning_loop_focus_organisation_id'), 'learning_loop_focus', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learning_loop_focus_pupil_id'), 'learning_loop_focus', ['pupil_id'], unique=False)
    op.create_index('uq_learning_loop_focus_active', 'learning_loop_focus', ['pupil_id', 'standard_id'], unique=True, postgresql_where=sa.text("status = 'active'"))


def downgrade() -> None:
    op.drop_index('uq_learning_loop_focus_active', table_name='learning_loop_focus', postgresql_where=sa.text("status = 'active'"))
    op.drop_index(op.f('ix_learning_loop_focus_pupil_id'), table_name='learning_loop_focus')
    op.drop_index(op.f('ix_learning_loop_focus_organisation_id'), table_name='learning_loop_focus')
    op.drop_table('learning_loop_focus')
    op.drop_index(op.f('ix_learning_loop_attainment_sitting_id'), table_name='learning_loop_attainment')
    op.drop_index(op.f('ix_learning_loop_attainment_pupil_id'), table_name='learning_loop_attainment')
    op.drop_index(op.f('ix_learning_loop_attainment_organisation_id'), table_name='learning_loop_attainment')
    op.drop_table('learning_loop_attainment')
    op.drop_index(op.f('ix_learning_loop_answers_sitting_id'), table_name='learning_loop_answers')
    op.drop_index(op.f('ix_learning_loop_answers_organisation_id'), table_name='learning_loop_answers')
    op.drop_table('learning_loop_answers')
    op.drop_index(op.f('ix_learning_loop_sittings_window_id'), table_name='learning_loop_sittings')
    op.drop_index(op.f('ix_learning_loop_sittings_pupil_id'), table_name='learning_loop_sittings')
    op.drop_index(op.f('ix_learning_loop_sittings_organisation_id'), table_name='learning_loop_sittings')
    op.drop_index(op.f('ix_learning_loop_sittings_class_id'), table_name='learning_loop_sittings')
    op.drop_index(op.f('ix_learning_loop_sittings_assignment_id'), table_name='learning_loop_sittings')
    op.drop_table('learning_loop_sittings')
    op.drop_index(op.f('ix_learning_loop_form_items_question_version_id'), table_name='learning_loop_form_items')
    op.drop_index(op.f('ix_learning_loop_form_items_form_id'), table_name='learning_loop_form_items')
    op.drop_table('learning_loop_form_items')
    op.drop_index(op.f('ix_learning_loop_anchor_items_question_version_id'), table_name='learning_loop_anchor_items')
    op.drop_table('learning_loop_anchor_items')
    op.drop_index(op.f('ix_learning_loop_track_history_pupil_id'), table_name='learning_loop_track_history')
    op.drop_index(op.f('ix_learning_loop_track_history_organisation_id'), table_name='learning_loop_track_history')
    op.drop_table('learning_loop_track_history')
    op.drop_index(op.f('ix_learning_loop_assignments_window_id'), table_name='learning_loop_assignments')
    op.drop_index(op.f('ix_learning_loop_assignments_organisation_id'), table_name='learning_loop_assignments')
    op.drop_index(op.f('ix_learning_loop_assignments_class_id'), table_name='learning_loop_assignments')
    op.drop_table('learning_loop_assignments')
    op.drop_index(op.f('ix_learning_loop_windows_scope_id'), table_name='learning_loop_windows')
    op.drop_index(op.f('ix_learning_loop_windows_organisation_id'), table_name='learning_loop_windows')
    op.drop_table('learning_loop_windows')
    op.drop_index(op.f('ix_learning_loop_answer_details_organisation_id'), table_name='learning_loop_answer_details')
    op.drop_table('learning_loop_answer_details')
    op.drop_index(op.f('ix_learning_loop_forms_set_key'), table_name='learning_loop_forms')
    op.drop_table('learning_loop_forms')
