"""tutor interactions

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('ai_gateway_interactions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('student_profile_id', sa.Uuid(), nullable=False),
    sa.Column('question_version_id', sa.Uuid(), nullable=True),
    sa.Column('mode', sa.String(length=8), nullable=False),
    sa.Column('level', sa.Integer(), server_default='0', nullable=False),
    sa.Column('prompt_version', sa.String(length=24), nullable=False),
    sa.Column('model', sa.String(length=48), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('fallback_reason', sa.String(length=48), nullable=True),
    sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
    sa.Column('student_message', sa.Text(), nullable=True),
    sa.Column('reply', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("mode in ('hint','explain')", name=op.f('ck_ai_gateway_interactions_mode')),
    sa.CheckConstraint("outcome in ('served','fell_back','refused','capped')", name=op.f('ck_ai_gateway_interactions_outcome')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ai_gateway_interactions'))
    )
    op.create_index(op.f('ix_ai_gateway_interactions_student_profile_id'), 'ai_gateway_interactions', ['student_profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ai_gateway_interactions_student_profile_id'), table_name='ai_gateway_interactions')
    op.drop_table('ai_gateway_interactions')
