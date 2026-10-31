"""practice learning signals: confidence, hint level used, tutor used

Revision ID: 0008
Revises: 0007

PERSONALIZED_LEARNING.md phase 1. Study aids only; they never change correctness or scores.
"""
import sqlalchemy as sa
from alembic import op


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None

T = 'assessment_practice_items'


def upgrade() -> None:
    op.add_column(T, sa.Column('confidence', sa.String(length=5), nullable=True))
    op.add_column(T, sa.Column('hint_level_used', sa.SmallInteger(), server_default='0',
                               nullable=False))
    op.add_column(T, sa.Column('tutor_used', sa.Boolean(), server_default='false', nullable=False))
    op.create_check_constraint(op.f('ck_assessment_practice_items_confidence'), T,
                               "confidence in ('sure','think','guess')")
    op.create_check_constraint(op.f('ck_assessment_practice_items_hint_level_used'), T,
                               'hint_level_used between 0 and 3')


def downgrade() -> None:
    op.drop_constraint(op.f('ck_assessment_practice_items_hint_level_used'), T, type_='check')
    op.drop_constraint(op.f('ck_assessment_practice_items_confidence'), T, type_='check')
    op.drop_column(T, 'tutor_used')
    op.drop_column(T, 'hint_level_used')
    op.drop_column(T, 'confidence')
