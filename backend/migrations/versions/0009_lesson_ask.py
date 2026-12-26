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
# conv() is what op.f() returns. Called here, op.f() needs a running migration, which made
# `alembic heads` and `alembic history` fail while they were only reading this file.
CK = sa.sql.naming.conv('ck_ai_gateway_interactions_mode')


def upgrade() -> None:
    op.add_column(T, sa.Column('context_ref', sa.String(length=64), nullable=True))
    op.drop_constraint(CK, T, type_='check')
    op.create_check_constraint(CK, T, "mode in ('hint','explain','lesson')")


def downgrade() -> None:
    op.execute(f"delete from {T} where mode = 'lesson'")
    op.drop_constraint(CK, T, type_='check')
    op.create_check_constraint(CK, T, "mode in ('hint','explain')")
    op.drop_column(T, 'context_ref')
