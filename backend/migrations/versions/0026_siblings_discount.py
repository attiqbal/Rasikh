"""siblings discount: a billing settings table, and each order says which discount it used

Revision ID: 0026
Revises: 0025
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'billing_settings',
        sa.Column('key', sa.String(40), primary_key=True),
        sa.Column('value', postgresql.JSONB(), nullable=False),
        sa.Column('updated_by', sa.Uuid(), sa.ForeignKey('identity_users.id', ondelete='SET NULL'),
                  nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
    )
    op.add_column('billing_orders', sa.Column('discount_kind', sa.String(10), nullable=True))
    op.add_column('billing_orders', sa.Column('discount_rule', sa.String(40), nullable=True))
    op.execute("update billing_orders set discount_kind = 'voucher' where voucher_id is not null")
    op.create_check_constraint(
        op.f('ck_billing_orders_discount_kind'), 'billing_orders',
        "discount_kind is null or discount_kind in ('voucher','siblings')")


def downgrade() -> None:
    op.drop_constraint(op.f('ck_billing_orders_discount_kind'), 'billing_orders', type_='check')
    op.drop_column('billing_orders', 'discount_rule')
    op.drop_column('billing_orders', 'discount_kind')
    op.drop_table('billing_settings')
