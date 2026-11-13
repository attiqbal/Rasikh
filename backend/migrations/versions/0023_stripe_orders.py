"""billing: orders paid through Stripe Checkout, and the webhook events already handled

Revision ID: 0023
Revises: 0022
"""
import sqlalchemy as sa
from alembic import op

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'billing_orders',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('student_profile_id', sa.Uuid(), nullable=True),
        sa.Column('package_id', sa.String(length=40), nullable=False),
        sa.Column('package_name', sa.String(length=60), nullable=False),
        sa.Column('price_cents', sa.Integer(), nullable=False),
        sa.Column('discount_cents', sa.Integer(), server_default='0', nullable=False),
        sa.Column('amount_cents', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=False),
        sa.Column('voucher_id', sa.Uuid(), nullable=True),
        sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
        sa.Column('stripe_session_id', sa.String(length=255), nullable=True),
        sa.Column('stripe_payment_intent', sa.String(length=255), nullable=True),
        sa.Column('grant_id', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status in ('pending','paid','expired','failed','refunded','disputed')",
            name=op.f('ck_billing_orders_status')),
        sa.CheckConstraint('amount_cents > 0 and price_cents >= amount_cents',
                           name=op.f('ck_billing_orders_amounts')),
        sa.ForeignKeyConstraint(['user_id'], ['identity_users.id'],
                                name=op.f('fk_billing_orders_user_id_identity_users')),
        sa.ForeignKeyConstraint(
            ['student_profile_id'], ['identity_student_profiles.id'],
            name=op.f('fk_billing_orders_student_profile_id_identity_student_profiles'),
            ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['package_id'], ['billing_packages.id'],
                                name=op.f('fk_billing_orders_package_id_billing_packages')),
        sa.ForeignKeyConstraint(['voucher_id'], ['billing_vouchers.id'],
                                name=op.f('fk_billing_orders_voucher_id_billing_vouchers')),
        sa.ForeignKeyConstraint(['grant_id'], ['billing_grants.id'],
                                name=op.f('fk_billing_orders_grant_id_billing_grants')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_orders')),
        sa.UniqueConstraint('stripe_session_id', name=op.f('uq_billing_orders_stripe_session_id')),
    )
    op.create_index(op.f('ix_billing_orders_student_profile_id'), 'billing_orders',
                    ['student_profile_id'])
    op.create_index(op.f('ix_billing_orders_stripe_payment_intent'), 'billing_orders',
                    ['stripe_payment_intent'])
    op.create_table(
        'billing_stripe_events',
        sa.Column('id', sa.String(length=255), nullable=False),
        sa.Column('type', sa.String(length=80), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_stripe_events')),
    )


def downgrade() -> None:
    op.drop_table('billing_stripe_events')
    op.drop_index(op.f('ix_billing_orders_stripe_payment_intent'), table_name='billing_orders')
    op.drop_index(op.f('ix_billing_orders_student_profile_id'), table_name='billing_orders')
    op.drop_table('billing_orders')
