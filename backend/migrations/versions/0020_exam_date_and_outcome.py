"""identity: exam date, feedback email sent time and reported exam outcome on enrolments

Revision ID: 0018
Revises: 0019
"""
import sqlalchemy as sa
from alembic import op


revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None

E = 'identity_enrolments'


def upgrade() -> None:
    op.add_column(E, sa.Column('exam_date', sa.Date(), nullable=True))
    op.add_column(E, sa.Column('result_email_sent_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column(E, sa.Column('outcome', sa.String(length=12), nullable=True))
    op.add_column(E, sa.Column('outcome_reported_at', sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(op.f('ck_identity_enrolments_outcome'), E,
                               "outcome is null or outcome in ('passed','not_passed','declined')")


def downgrade() -> None:
    op.drop_constraint(op.f('ck_identity_enrolments_outcome'), E, type_='check')
    for col in ('outcome_reported_at', 'outcome', 'result_email_sent_at', 'exam_date'):
        op.drop_column(E, col)
