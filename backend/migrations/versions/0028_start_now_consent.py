"""billing orders record the start-now and refund terms the buyer accepted at checkout

Revision ID: 0028
Revises: 0027
"""
import sqlalchemy as sa
from alembic import op

revision = '0028'
down_revision = '0027'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Which version of the "start access now, lose the 14-day cancellation right, no refund once
    # more than 20% is used" wording the buyer ticked (null for orders made before it existed).
    op.add_column('billing_orders', sa.Column('start_now_terms', sa.String(40), nullable=True))


def downgrade() -> None:
    op.drop_column('billing_orders', 'start_now_terms')
