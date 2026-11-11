"""study decks: card schedule and deck quizzes

Revision ID: 0018
Revises: 0017
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learn_deck_card_state',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('exam_code', sa.String(length=16), nullable=False),
    sa.Column('deck_id', sa.String(length=64), nullable=False),
    sa.Column('card_id', sa.String(length=32), nullable=False),
    sa.Column('card_version', sa.Integer(), nullable=False),
    sa.Column('interval_days', sa.Float(), nullable=False),
    sa.Column('ease', sa.Float(), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('reviews', sa.Integer(), server_default='0', nullable=False),
    sa.Column('lapses', sa.Integer(), server_default='0', nullable=False),
    sa.Column('last_rating', sa.String(length=8), nullable=False),
    sa.Column('last_reviewed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('schedule_version', sa.String(length=24), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("last_rating in ('again','hard','good','easy')", name=op.f('ck_learn_deck_card_state_rating')),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_deck_card_state_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_deck_card_state')),
    sa.UniqueConstraint('student_profile_id', 'card_id', name=op.f('uq_learn_deck_card_state_student_profile_id_card_id'))
    )
    op.create_index(op.f('ix_learn_deck_card_state_student_profile_id'), 'learn_deck_card_state', ['student_profile_id'], unique=False)
    op.create_table('learn_deck_quizzes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('exam_code', sa.String(length=16), nullable=False),
    sa.Column('deck_id', sa.String(length=64), nullable=False),
    sa.Column('deck_version', sa.Integer(), nullable=False),
    sa.Column('questions', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('answers', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('correct', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_deck_quizzes_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_deck_quizzes'))
    )
    op.create_index(op.f('ix_learn_deck_quizzes_student_profile_id'), 'learn_deck_quizzes', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learn_deck_quizzes_student_profile_id'), table_name='learn_deck_quizzes')
    op.drop_table('learn_deck_quizzes')
    op.drop_index(op.f('ix_learn_deck_card_state_student_profile_id'), table_name='learn_deck_card_state')
    op.drop_table('learn_deck_card_state')
