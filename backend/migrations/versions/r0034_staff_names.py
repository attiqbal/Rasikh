"""The name a school gives a member of staff, so families and colleagues see a name instead of a
sign-in email. Kept on the school's own membership row, so it goes when the membership goes.

Revision ID: r0034
Revises: r0033
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0034'
down_revision = 'r0033'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('schools_memberships', sa.Column('display_name', sa.String(80)))


def downgrade() -> None:
    op.drop_column('schools_memberships', 'display_name')
