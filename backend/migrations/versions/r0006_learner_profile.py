"""learner profile (WS9): weekly study-aid mastery snapshots, logged focus draws, class and
small-group suggestions; learning_loop_focus may now hold the reason 'review'

Nothing here is reported evidence: mastery snapshots have no reportable column.

Revision ID: r0006
Revises: r0004 (WS5; chained after it so the series keeps one head)
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0006'
down_revision = 'r0004'
branch_labels = None
depends_on = None

FOCUS_REASONS_OLD = "reason in ('below_minimum','not_yet_secure','prerequisite','teacher')"
FOCUS_REASONS_NEW = ("reason in ('below_minimum','not_yet_secure','prerequisite','teacher',"
                     "'review')")


def upgrade() -> None:
    op.create_table('learner_intelligence_mastery',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('n', sa.SmallInteger(), nullable=False),
    sa.Column('correct', sa.SmallInteger(), nullable=False),
    sa.Column('share', sa.Float(), nullable=True),
    sa.Column('band', sa.SmallInteger(), nullable=True),
    sa.Column('early', sa.Boolean(), nullable=False),
    sa.Column('secure', sa.Boolean(), nullable=False),
    sa.Column('review_due', sa.Boolean(), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('profile_key', sa.String(length=32), nullable=False),
    sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learner_intelligence_mastery_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learner_intelligence_mastery_standard_id_standards_standards')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learner_intelligence_mastery_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learner_intelligence_mastery')),
    sa.UniqueConstraint('pupil_id', 'standard_id', 'week_start', 'method_version', name='uq_learner_intelligence_mastery_pupil_week'),
    )
    op.create_index(op.f('ix_learner_intelligence_mastery_organisation_id'), 'learner_intelligence_mastery', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learner_intelligence_mastery_pupil_id'), 'learner_intelligence_mastery', ['pupil_id'], unique=False)

    op.create_table('learner_intelligence_focus_draws',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('mastery_version', sa.String(length=24), nullable=False),
    sa.Column('signals_version', sa.String(length=16), nullable=False),
    sa.Column('profile_key', sa.String(length=32), nullable=False),
    sa.Column('seed', sa.BigInteger(), nullable=False),
    sa.Column('candidates', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('picks', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=16), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=16), nullable=False),
    sa.Column('notify_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('applied','awaiting_teacher','approved','declined','teacher_kept')", name=op.f('ck_learner_intelligence_focus_draws_status')),
    sa.ForeignKeyConstraint(['decided_by'], ['identity_users.id'], name=op.f('fk_learner_intelligence_focus_draws_decided_by_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_learner_intelligence_focus_draws_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learner_intelligence_focus_draws_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_learner_intelligence_focus_draws_class_id_schools_classes')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learner_intelligence_focus_draws')),
    sa.UniqueConstraint('pupil_id', 'class_id', 'week_start', 'method_version', name='uq_learner_intelligence_focus_draws_pupil_week'),
    )
    op.create_index(op.f('ix_learner_intelligence_focus_draws_class_id'), 'learner_intelligence_focus_draws', ['class_id'], unique=False)
    op.create_index(op.f('ix_learner_intelligence_focus_draws_organisation_id'), 'learner_intelligence_focus_draws', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_learner_intelligence_focus_draws_pupil_id'), 'learner_intelligence_focus_draws', ['pupil_id'], unique=False)

    op.create_table('learner_intelligence_suggestions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.SmallInteger(), nullable=False),
    sa.Column('pupils', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('outline', sa.String(length=48), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='suggested', nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('class','small_group')", name=op.f('ck_learner_intelligence_suggestions_kind')),
    sa.CheckConstraint("status in ('suggested','approved','edited','dismissed')", name=op.f('ck_learner_intelligence_suggestions_status')),
    sa.ForeignKeyConstraint(['decided_by'], ['identity_users.id'], name=op.f('fk_learner_intelligence_suggestions_decided_by_identity_users')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_learner_intelligence_suggestions_standard_id_standards_standards')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_learner_intelligence_suggestions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_learner_intelligence_suggestions_class_id_schools_classes')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learner_intelligence_suggestions')),
    sa.UniqueConstraint('class_id', 'week_start', 'kind', 'standard_id', 'seq', name='uq_learner_intelligence_suggestions_class_week'),
    )
    op.create_index(op.f('ix_learner_intelligence_suggestions_class_id'), 'learner_intelligence_suggestions', ['class_id'], unique=False)
    op.create_index(op.f('ix_learner_intelligence_suggestions_organisation_id'), 'learner_intelligence_suggestions', ['organisation_id'], unique=False)

    op.drop_constraint(op.f('ck_learning_loop_focus_reason'), 'learning_loop_focus', type_='check')
    op.create_check_constraint(op.f('ck_learning_loop_focus_reason'), 'learning_loop_focus',
                               FOCUS_REASONS_NEW)


def downgrade() -> None:
    op.execute("update learning_loop_focus set status = 'removed' where reason = 'review'")
    op.execute("update learning_loop_focus set reason = 'not_yet_secure' where reason = 'review'")
    op.drop_constraint(op.f('ck_learning_loop_focus_reason'), 'learning_loop_focus', type_='check')
    op.create_check_constraint(op.f('ck_learning_loop_focus_reason'), 'learning_loop_focus',
                               FOCUS_REASONS_OLD)
    op.drop_index(op.f('ix_learner_intelligence_suggestions_organisation_id'), table_name='learner_intelligence_suggestions')
    op.drop_index(op.f('ix_learner_intelligence_suggestions_class_id'), table_name='learner_intelligence_suggestions')
    op.drop_table('learner_intelligence_suggestions')
    op.drop_index(op.f('ix_learner_intelligence_focus_draws_pupil_id'), table_name='learner_intelligence_focus_draws')
    op.drop_index(op.f('ix_learner_intelligence_focus_draws_organisation_id'), table_name='learner_intelligence_focus_draws')
    op.drop_index(op.f('ix_learner_intelligence_focus_draws_class_id'), table_name='learner_intelligence_focus_draws')
    op.drop_table('learner_intelligence_focus_draws')
    op.drop_index(op.f('ix_learner_intelligence_mastery_pupil_id'), table_name='learner_intelligence_mastery')
    op.drop_index(op.f('ix_learner_intelligence_mastery_organisation_id'), table_name='learner_intelligence_mastery')
    op.drop_table('learner_intelligence_mastery')
