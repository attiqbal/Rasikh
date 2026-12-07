"""reports (WS5): period-end snapshots (versioned, with settings and integrity data), aggregate
cells, frozen per-pupil results (school only), exclusions with who and why, teacher pack views
(teacher sees first), support plans and their history, and self-review notes

Revision ID: r0004
Revises: r0003
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0004'
down_revision = 'r0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('reports_self_review_notes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('school_year', sa.SmallInteger(), nullable=False),
    sa.Column('criterion', sa.String(length=8), nullable=False),
    sa.Column('judgement', sa.String(length=2000), server_default='', nullable=False),
    sa.Column('actions', sa.String(length=2000), server_default='', nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revision', sa.Integer(), server_default='1', nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_self_review_notes_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['updated_by'], ['identity_users.id'], name=op.f('fk_reports_self_review_notes_updated_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_self_review_notes')),
    sa.UniqueConstraint('organisation_id', 'school_year', 'criterion', name=op.f('uq_reports_self_review_notes_organisation_id_school_year_criterion'))
    )
    op.create_index(op.f('ix_reports_self_review_notes_organisation_id'), 'reports_self_review_notes', ['organisation_id'], unique=False)
    op.create_table('reports_snapshots',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('school_year', sa.SmallInteger(), nullable=False),
    sa.Column('period_seq', sa.SmallInteger(), nullable=False),
    sa.Column('period_name_en', sa.String(length=40), nullable=False),
    sa.Column('period_name_ar', sa.String(length=40), nullable=False),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('ends_on', sa.Date(), nullable=False),
    sa.Column('version', sa.SmallInteger(), nullable=False),
    sa.Column('evidence', sa.String(length=20), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('settings', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=16), nullable=False),
    sa.Column('locally_configured', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('profile_keys', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('school', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('integrity', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("evidence in ('reported','placeholder_preview')", name=op.f('ck_reports_snapshots_evidence')),
    sa.CheckConstraint('ends_on > starts_on', name=op.f('ck_reports_snapshots_ends_after_start')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_reports_snapshots_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_snapshots_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_snapshots')),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f('uq_reports_snapshots_organisation_id_client_key')),
    sa.UniqueConstraint('organisation_id', 'subject', 'school_year', 'period_seq', 'version', name=op.f('uq_reports_snapshots_organisation_id_subject_school_year_period_seq_version'))
    )
    op.create_index(op.f('ix_reports_snapshots_organisation_id'), 'reports_snapshots', ['organisation_id'], unique=False)
    op.create_table('reports_pack_views',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('snapshot_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('first_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_reports_pack_views_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_pack_views_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['snapshot_id'], ['reports_snapshots.id'], name=op.f('fk_reports_pack_views_snapshot_id_reports_snapshots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['teacher_id'], ['identity_users.id'], name=op.f('fk_reports_pack_views_teacher_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_pack_views')),
    sa.UniqueConstraint('snapshot_id', 'teacher_id', 'class_id', name=op.f('uq_reports_pack_views_snapshot_id_teacher_id_class_id'))
    )
    op.create_index(op.f('ix_reports_pack_views_organisation_id'), 'reports_pack_views', ['organisation_id'], unique=False)
    op.create_table('reports_support_plans',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=False),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('actions', sa.String(length=500), nullable=False),
    sa.Column('review_on', sa.Date(), nullable=False),
    sa.Column('parent_agreed_on', sa.Date(), nullable=True),
    sa.Column('status', sa.String(length=8), server_default='open', nullable=False),
    sa.Column('closed_reason', sa.String(length=16), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("(status = 'closed') = (closed_at is not null)", name=op.f('ck_reports_support_plans_closed_has_time')),
    sa.CheckConstraint("closed_reason is null or closed_reason in ('met','moved_school','escalated','other')", name=op.f('ck_reports_support_plans_closed_reason')),
    sa.CheckConstraint("status in ('open','closed')", name=op.f('ck_reports_support_plans_status')),
    sa.CheckConstraint('level between 1 and 3', name=op.f('ck_reports_support_plans_level')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_reports_support_plans_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_reports_support_plans_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_support_plans_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reports_support_plans_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_support_plans'))
    )
    op.create_index(op.f('ix_reports_support_plans_organisation_id'), 'reports_support_plans', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reports_support_plans_pupil_id'), 'reports_support_plans', ['pupil_id'], unique=False)
    op.create_index('uq_reports_support_plans_open', 'reports_support_plans', ['pupil_id', 'subject'], unique=True, postgresql_where=sa.text("status = 'open'"))
    op.create_table('reports_snapshot_cells',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('snapshot_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('level', sa.String(length=8), nullable=False),
    sa.Column('tier_scope', sa.String(length=10), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=True),
    sa.Column('class_id', sa.Uuid(), nullable=True),
    sa.Column('track', sa.String(length=12), nullable=True),
    sa.Column('standard_id', sa.Uuid(), nullable=True),
    sa.Column('roster', sa.Integer(), nullable=False),
    sa.Column('sat', sa.Integer(), nullable=False),
    sa.Column('pupils_with_result', sa.Integer(), nullable=False),
    sa.Column('answers', sa.Integer(), nullable=False),
    sa.Column('correct', sa.Integer(), nullable=False),
    sa.Column('mean_share', sa.Float(), nullable=True),
    sa.Column('lower', sa.Float(), nullable=True),
    sa.Column('upper', sa.Float(), nullable=True),
    sa.Column('below_minimum', sa.Integer(), nullable=False),
    sa.Column('below_lower', sa.Float(), nullable=True),
    sa.Column('below_upper', sa.Float(), nullable=True),
    sa.Column('bands', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('small_group', sa.Boolean(), nullable=False),
    sa.Column('integrity', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('teacher_ids', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.CheckConstraint("(level = 'class') = (class_id is not null)", name=op.f('ck_reports_snapshot_cells_class_cells')),
    sa.CheckConstraint("level in ('school','grade','class')", name=op.f('ck_reports_snapshot_cells_level')),
    sa.CheckConstraint("tier_scope in ('reported','national')", name=op.f('ck_reports_snapshot_cells_tier_scope')),
    sa.CheckConstraint('pupils_with_result <= sat', name=op.f('ck_reports_snapshot_cells_results_within_sat')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_reports_snapshot_cells_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_snapshot_cells_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['snapshot_id'], ['reports_snapshots.id'], name=op.f('fk_reports_snapshot_cells_snapshot_id_reports_snapshots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_reports_snapshot_cells_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_snapshot_cells'))
    )
    op.create_index('ix_reports_snapshot_cells_lookup', 'reports_snapshot_cells', ['snapshot_id', 'level', 'tier_scope'], unique=False)
    op.create_index(op.f('ix_reports_snapshot_cells_organisation_id'), 'reports_snapshot_cells', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reports_snapshot_cells_snapshot_id'), 'reports_snapshot_cells', ['snapshot_id'], unique=False)
    op.create_table('reports_support_events',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('plan_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.SmallInteger(), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("kind in ('opened','level_changed','reviewed','parent_agreed','closed')", name=op.f('ck_reports_support_events_kind')),
    sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'], name=op.f('fk_reports_support_events_actor_id_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_support_events_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['plan_id'], ['reports_support_plans.id'], name=op.f('fk_reports_support_events_plan_id_reports_support_plans'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_support_events')),
    sa.UniqueConstraint('plan_id', 'seq', name=op.f('uq_reports_support_events_plan_id_seq'))
    )
    op.create_index(op.f('ix_reports_support_events_organisation_id'), 'reports_support_events', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reports_support_events_plan_id'), 'reports_support_events', ['plan_id'], unique=False)
    op.create_table('reports_exclusions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('sitting_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('reason', sa.String(length=24), nullable=False),
    sa.Column('excluded_by', sa.Uuid(), nullable=False),
    sa.Column('excluded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('withdrawn_by', sa.Uuid(), nullable=True),
    sa.Column('withdrawn_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("reason in ('absent_or_ill','accommodation_not_given','technical_problem','new_arrival','other')", name=op.f('ck_reports_exclusions_reason')),
    sa.ForeignKeyConstraint(['excluded_by'], ['identity_users.id'], name=op.f('fk_reports_exclusions_excluded_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_exclusions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reports_exclusions_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['sitting_id'], ['learning_loop_sittings.id'], name=op.f('fk_reports_exclusions_sitting_id_learning_loop_sittings')),
    sa.ForeignKeyConstraint(['withdrawn_by'], ['identity_users.id'], name=op.f('fk_reports_exclusions_withdrawn_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_exclusions'))
    )
    op.create_index(op.f('ix_reports_exclusions_organisation_id'), 'reports_exclusions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reports_exclusions_sitting_id'), 'reports_exclusions', ['sitting_id'], unique=False)
    op.create_index('uq_reports_exclusions_active', 'reports_exclusions', ['sitting_id'], unique=True, postgresql_where=sa.text('withdrawn_at is null'))
    op.create_table('reports_snapshot_pupils',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('snapshot_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('track', sa.String(length=12), nullable=True),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('sitting_id', sa.Uuid(), nullable=False),
    sa.Column('tier', sa.String(length=16), nullable=False),
    sa.Column('n', sa.SmallInteger(), nullable=False),
    sa.Column('correct', sa.SmallInteger(), nullable=False),
    sa.Column('share', sa.Float(), nullable=False),
    sa.Column('lower', sa.Float(), nullable=False),
    sa.Column('upper', sa.Float(), nullable=False),
    sa.Column('band', sa.SmallInteger(), nullable=False),
    sa.Column('band_best', sa.SmallInteger(), nullable=False),
    sa.Column('band_worst', sa.SmallInteger(), nullable=False),
    sa.Column('below_minimum', sa.Boolean(), nullable=False),
    sa.Column('low_n', sa.Boolean(), nullable=False),
    sa.Column('profile_key', sa.String(length=32), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_reports_snapshot_pupils_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_reports_snapshot_pupils_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reports_snapshot_pupils_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['sitting_id'], ['learning_loop_sittings.id'], name=op.f('fk_reports_snapshot_pupils_sitting_id_learning_loop_sittings')),
    sa.ForeignKeyConstraint(['snapshot_id'], ['reports_snapshots.id'], name=op.f('fk_reports_snapshot_pupils_snapshot_id_reports_snapshots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_reports_snapshot_pupils_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports_snapshot_pupils')),
    sa.UniqueConstraint('snapshot_id', 'pupil_id', 'standard_id', name=op.f('uq_reports_snapshot_pupils_snapshot_id_pupil_id_standard_id'))
    )
    op.create_index(op.f('ix_reports_snapshot_pupils_class_id'), 'reports_snapshot_pupils', ['class_id'], unique=False)
    op.create_index(op.f('ix_reports_snapshot_pupils_organisation_id'), 'reports_snapshot_pupils', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reports_snapshot_pupils_pupil_id'), 'reports_snapshot_pupils', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_reports_snapshot_pupils_snapshot_id'), 'reports_snapshot_pupils', ['snapshot_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_reports_snapshot_pupils_snapshot_id'), table_name='reports_snapshot_pupils')
    op.drop_index(op.f('ix_reports_snapshot_pupils_pupil_id'), table_name='reports_snapshot_pupils')
    op.drop_index(op.f('ix_reports_snapshot_pupils_organisation_id'), table_name='reports_snapshot_pupils')
    op.drop_index(op.f('ix_reports_snapshot_pupils_class_id'), table_name='reports_snapshot_pupils')
    op.drop_table('reports_snapshot_pupils')
    op.drop_index('uq_reports_exclusions_active', table_name='reports_exclusions', postgresql_where=sa.text('withdrawn_at is null'))
    op.drop_index(op.f('ix_reports_exclusions_sitting_id'), table_name='reports_exclusions')
    op.drop_index(op.f('ix_reports_exclusions_organisation_id'), table_name='reports_exclusions')
    op.drop_table('reports_exclusions')
    op.drop_index(op.f('ix_reports_support_events_plan_id'), table_name='reports_support_events')
    op.drop_index(op.f('ix_reports_support_events_organisation_id'), table_name='reports_support_events')
    op.drop_table('reports_support_events')
    op.drop_index(op.f('ix_reports_snapshot_cells_snapshot_id'), table_name='reports_snapshot_cells')
    op.drop_index(op.f('ix_reports_snapshot_cells_organisation_id'), table_name='reports_snapshot_cells')
    op.drop_index('ix_reports_snapshot_cells_lookup', table_name='reports_snapshot_cells')
    op.drop_table('reports_snapshot_cells')
    op.drop_index('uq_reports_support_plans_open', table_name='reports_support_plans', postgresql_where=sa.text("status = 'open'"))
    op.drop_index(op.f('ix_reports_support_plans_pupil_id'), table_name='reports_support_plans')
    op.drop_index(op.f('ix_reports_support_plans_organisation_id'), table_name='reports_support_plans')
    op.drop_table('reports_support_plans')
    op.drop_index(op.f('ix_reports_pack_views_organisation_id'), table_name='reports_pack_views')
    op.drop_table('reports_pack_views')
    op.drop_index(op.f('ix_reports_snapshots_organisation_id'), table_name='reports_snapshots')
    op.drop_table('reports_snapshots')
    op.drop_index(op.f('ix_reports_self_review_notes_organisation_id'), table_name='reports_self_review_notes')
    op.drop_table('reports_self_review_notes')
