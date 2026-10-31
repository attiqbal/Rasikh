"""flashcard state

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learn_card_state',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=False),
    sa.Column('box', sa.SmallInteger(), server_default='1', nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reviews', sa.Integer(), server_default='0', nullable=False),
    sa.Column('lapses', sa.Integer(), server_default='0', nullable=False),
    sa.Column('schedule_version', sa.String(), server_default='leitner-v1', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('box between 1 and 5', name=op.f('ck_learn_card_state_box')),
    sa.ForeignKeyConstraint(['question_version_id'], ['question_bank_question_versions.id'], name=op.f('fk_learn_card_state_question_version_id_question_bank_question_versions')),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_card_state_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_card_state')),
    sa.UniqueConstraint('student_profile_id', 'question_version_id', name=op.f('uq_learn_card_state_student_profile_id_question_version_id'))
    )
    op.create_index(op.f('ix_learn_card_state_student_profile_id'), 'learn_card_state', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learn_card_state_student_profile_id'), table_name='learn_card_state')
    op.drop_table('learn_card_state')
