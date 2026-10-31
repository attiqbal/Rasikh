"""lesson progress

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learn_lesson_progress',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('lesson_id', sa.String(length=48), nullable=False),
    sa.Column('lesson_version', sa.Integer(), nullable=False),
    sa.Column('furthest_block', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_lesson_progress_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_lesson_progress')),
    sa.UniqueConstraint('student_profile_id', 'lesson_id', name=op.f('uq_learn_lesson_progress_student_profile_id_lesson_id'))
    )
    op.create_index(op.f('ix_learn_lesson_progress_student_profile_id'), 'learn_lesson_progress', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learn_lesson_progress_student_profile_id'), table_name='learn_lesson_progress')
    op.drop_table('learn_lesson_progress')
