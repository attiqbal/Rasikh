"""spot the trap rounds

Revision ID: 0007
Revises: 0005

Numbered 0007 because the open Learn hub PR adds 0006 (lesson progress). Whichever of the two
merges second must point its down_revision at the other.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = '0007'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('learn_trap_rounds',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=False),
    sa.Column('menus', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('answer', sa.String(length=1), nullable=True),
    sa.Column('is_correct', sa.Boolean(), nullable=True),
    sa.Column('answered_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('guesses', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('spotted', sa.SmallInteger(), nullable=True),
    sa.Column('guessed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('method_version', sa.String(length=24), server_default='spot-trap-v1', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['question_version_id'], ['question_bank_question_versions.id'], name=op.f('fk_learn_trap_rounds_question_version_id_question_bank_question_versions')),
    sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'], name=op.f('fk_learn_trap_rounds_student_profile_id_identity_student_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learn_trap_rounds'))
    )
    op.create_index(op.f('ix_learn_trap_rounds_student_profile_id'), 'learn_trap_rounds', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_learn_trap_rounds_student_profile_id'), table_name='learn_trap_rounds')
    op.drop_table('learn_trap_rounds')
