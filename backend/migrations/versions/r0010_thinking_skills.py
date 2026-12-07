"""thinking skills (WS12): pupils' plan and review reflections (reflect-v1) and the teacher's
class-level thinking routine sessions

No scores and nothing reported. Chained on r0006 for now; re-chain on the latest Rasikh revision
at consolidation (docs/architecture/RASIKH_MIGRATIONS.md).

Revision ID: r0010
Revises: r0006
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0010'
down_revision = 'r0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('thinking_skills_reflections',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('phase', sa.String(length=8), nullable=False),
    sa.Column('plan_id', sa.Uuid(), nullable=True),
    sa.Column('goal_code', sa.String(length=24), nullable=True),
    sa.Column('strategy_code', sa.String(length=24), nullable=True),
    sa.Column('outcome_code', sa.String(length=12), nullable=True),
    sa.Column('next_code', sa.String(length=24), nullable=True),
    sa.Column('note', sa.String(length=280), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('framework_version', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(phase = 'plan' and goal_code is not null and strategy_code is not null and plan_id is null and outcome_code is null) or (phase = 'review' and plan_id is not null and outcome_code is not null)", name=op.f('ck_thinking_skills_reflections_shape')),
    sa.CheckConstraint("phase in ('plan','review')", name=op.f('ck_thinking_skills_reflections_phase')),
    sa.CheckConstraint('note is null or char_length(note) <= 280', name=op.f('ck_thinking_skills_reflections_note_length')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_thinking_skills_reflections_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_thinking_skills_reflections_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['plan_id'], ['thinking_skills_reflections.id'], name=op.f('fk_thinking_skills_reflections_plan_id_thinking_skills_reflections')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_thinking_skills_reflections_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_thinking_skills_reflections')),
    sa.UniqueConstraint('plan_id', name='uq_thinking_skills_reflections_plan'),
    sa.UniqueConstraint('pupil_id', 'client_key', name='uq_thinking_skills_reflections_key')
    )
    op.create_index(op.f('ix_thinking_skills_reflections_class_id'), 'thinking_skills_reflections', ['class_id'], unique=False)
    op.create_index(op.f('ix_thinking_skills_reflections_organisation_id'), 'thinking_skills_reflections', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_thinking_skills_reflections_pupil_id'), 'thinking_skills_reflections', ['pupil_id'], unique=False)
    op.create_table('thinking_skills_routine_sessions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('routine_code', sa.String(length=32), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=True),
    sa.Column('moves', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('planned_for', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=8), server_default='planned', nullable=False),
    sa.Column('teacher_note', sa.String(length=500), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('framework_version', sa.String(length=32), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status in ('planned','done','skipped')", name=op.f('ck_thinking_skills_routine_sessions_status')),
    sa.CheckConstraint('teacher_note is null or char_length(teacher_note) <= 500', name=op.f('ck_thinking_skills_routine_sessions_note_length')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_thinking_skills_routine_sessions_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_thinking_skills_routine_sessions_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_thinking_skills_routine_sessions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_thinking_skills_routine_sessions_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_thinking_skills_routine_sessions')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_thinking_skills_routine_sessions_key')
    )
    op.create_index(op.f('ix_thinking_skills_routine_sessions_class_id'), 'thinking_skills_routine_sessions', ['class_id'], unique=False)
    op.create_index(op.f('ix_thinking_skills_routine_sessions_organisation_id'), 'thinking_skills_routine_sessions', ['organisation_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_thinking_skills_routine_sessions_organisation_id'), table_name='thinking_skills_routine_sessions')
    op.drop_index(op.f('ix_thinking_skills_routine_sessions_class_id'), table_name='thinking_skills_routine_sessions')
    op.drop_table('thinking_skills_routine_sessions')
    op.drop_index(op.f('ix_thinking_skills_reflections_pupil_id'), table_name='thinking_skills_reflections')
    op.drop_index(op.f('ix_thinking_skills_reflections_organisation_id'), table_name='thinking_skills_reflections')
    op.drop_index(op.f('ix_thinking_skills_reflections_class_id'), table_name='thinking_skills_reflections')
    op.drop_table('thinking_skills_reflections')
