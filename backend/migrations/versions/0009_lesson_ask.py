"""lesson ask: tutor mode 'lesson' and a context reference

Revision ID: 0009
Revises: 0008
"""
import sqlalchemy as sa
from alembic import op


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None

T = 'ai_gateway_interactions'
CK = op.f('ck_ai_gateway_interactions_mode')


def upgrade() -> None:
    op.add_column(T, sa.Column('context_ref', sa.String(length=64), nullable=True))
    op.drop_constraint(CK, T, type_='check')
    op.create_check_constraint(CK, T, "mode in ('hint','explain','lesson')")


def downgrade() -> None:
    op.execute(f"delete from {T} where mode = 'lesson'")
    op.drop_constraint(CK, T, type_='check')
    op.create_check_constraint(CK, T, "mode in ('hint','explain')")
    op.drop_column(T, 'context_ref')
