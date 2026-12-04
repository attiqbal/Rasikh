"""billing orders: paid-but-not-granted state, a note, the Stripe URL and refunded amount

Revision ID: 0030
Revises: 0029
"""
import sqlalchemy as sa
from alembic import op

revision = '0030'
down_revision = '0029'
branch_labels = None
depends_on = None

OLD = "status in ('pending','paid','expired','failed','refunded','disputed')"
NEW = ("status in ('pending','paid','expired','failed','refunded','disputed',"
       "'paid_unfulfilled')")


def upgrade() -> None:
    op.alter_column('billing_orders', 'status', type_=sa.String(16), existing_nullable=False,
                    existing_server_default=sa.text("'pending'"))
    op.drop_constraint(op.f('ck_billing_orders_status'), 'billing_orders', type_='check')
    op.create_check_constraint('status', 'billing_orders', NEW)
    # Why an order needs the owner's attention (null for a normal order).
    op.add_column('billing_orders', sa.Column('note', sa.String(200), nullable=True))
    # The Stripe page of a pending order, so a second click returns the same page.
    op.add_column('billing_orders', sa.Column('stripe_url', sa.String(1000), nullable=True))
    op.add_column('billing_orders', sa.Column(
        'refunded_cents', sa.Integer, nullable=False, server_default='0'))
    op.create_index('ix_billing_orders_status', 'billing_orders', ['status'])


def downgrade() -> None:
    op.drop_index('ix_billing_orders_status', table_name='billing_orders')
    op.drop_column('billing_orders', 'refunded_cents')
    op.drop_column('billing_orders', 'stripe_url')
    op.drop_column('billing_orders', 'note')
    op.execute("update billing_orders set status = 'failed' where status = 'paid_unfulfilled'")
    op.drop_constraint(op.f('ck_billing_orders_status'), 'billing_orders', type_='check')
    op.create_check_constraint('status', 'billing_orders', OLD)
    op.alter_column('billing_orders', 'status', type_=sa.String(10), existing_nullable=False,
                    existing_server_default=sa.text("'pending'"))
