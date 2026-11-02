"""study plans: enrolments and finished tasks

Revision ID: 0010
Revises: 0009
"""
import sqlalchemy as sa
from alembic import op


revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'study_planner_enrollments',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('student_profile_id', sa.Uuid(), nullable=False),
        sa.Column('plan_id', sa.String(length=40), nullable=False),
        sa.Column('plan_version', sa.Integer(), nullable=False),
        sa.Column('schedule_version', sa.String(length=40), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('test_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=12), server_default='active', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status in ('active','completed','cancelled')",
                           name=op.f('ck_study_planner_enrollments_status')),
        sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'],
                                name=op.f('fk_study_planner_enrollments_student_profile_id_identity_student_profiles'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_study_planner_enrollments')),
    )
    op.create_index(op.f('ix_study_planner_enrollments_student_profile_id'),
                    'study_planner_enrollments', ['student_profile_id'])
    op.create_index('uq_study_planner_one_active', 'study_planner_enrollments',
                    ['student_profile_id'], unique=True,
                    postgresql_where=sa.text("status = 'active'"))
    op.create_table(
        'study_planner_task_done',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('enrollment_id', sa.Uuid(), nullable=False),
        sa.Column('task_key', sa.String(length=16), nullable=False),
        sa.Column('done_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.ForeignKeyConstraint(['enrollment_id'], ['study_planner_enrollments.id'],
                                name=op.f('fk_study_planner_task_done_enrollment_id_study_planner_enrollments'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_study_planner_task_done')),
        sa.UniqueConstraint('enrollment_id', 'task_key',
                            name=op.f('uq_study_planner_task_done_enrollment_id_task_key')),
    )
    op.create_index(op.f('ix_study_planner_task_done_enrollment_id'),
                    'study_planner_task_done', ['enrollment_id'])


def downgrade() -> None:
    op.drop_table('study_planner_task_done')
    op.drop_table('study_planner_enrollments')
