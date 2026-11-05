"""video progress: how much of each lecture video a student has watched

Revision ID: 0014
Revises: 0013
"""
import sqlalchemy as sa
from alembic import op


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learn_video_progress',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('video_label', sa.String(length=64), nullable=False),
    sa.Column('seconds_watched', sa.Integer(), server_default='0', nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_video_progress_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_video_progress')),
    sa.UniqueConstraint('student_profile_id', 'video_label', name=op.f('uq_learn_video_progress_student_profile_id_video_label'))
    )
    op.create_index(op.f('ix_learn_video_progress_student_profile_id'), 'learn_video_progress', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learn_video_progress_student_profile_id'), table_name='learn_video_progress')
    op.drop_table('learn_video_progress')
