"""exam help: "Ask examiner" requests during a mock

Revision ID: 0011
Revises: 0010
"""
import sqlalchemy as sa
from alembic import op


revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

T = 'assessment_exam_help_requests'


def upgrade() -> None:
    op.create_table(
        T,
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('exam_attempt_id', sa.Uuid(), nullable=False),
        sa.Column('section', sa.String(length=16), nullable=True),
        sa.Column('module_no', sa.SmallInteger(), nullable=True),
        sa.Column('seconds_left', sa.Integer(), nullable=True),
        sa.Column('topic', sa.String(length=12), nullable=False),
        sa.Column('message', sa.String(length=500), nullable=False),
        sa.Column('status', sa.String(length=6), server_default='open', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.CheckConstraint("topic in ('timing','calculator','tools','break','connection','device',"
                           "'unwell','other')", name=op.f('ck_assessment_exam_help_requests_topic')),
        sa.CheckConstraint("status in ('open','closed')",
                           name=op.f('ck_assessment_exam_help_requests_status')),
        sa.ForeignKeyConstraint(['exam_attempt_id'], ['assessment_exam_attempts.id'],
                                name=op.f('fk_assessment_exam_help_requests_exam_attempt_id_assessment_exam_attempts'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_assessment_exam_help_requests')),
    )
    op.create_index(op.f('ix_assessment_exam_help_requests_exam_attempt_id'), T,
                    ['exam_attempt_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_assessment_exam_help_requests_exam_attempt_id'), table_name=T)
    op.drop_table(T)
