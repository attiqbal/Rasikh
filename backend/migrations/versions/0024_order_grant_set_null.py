"""orders keep their record when the student (and so the grant) is deleted

Deleting a student cascades to their grants. An order points at its grant, so without this a parent
who had paid could not delete a student.

Revision ID: 0024
Revises: 0023
"""
from alembic import op

revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None

FK = 'fk_billing_orders_grant_id_billing_grants'


def upgrade() -> None:
    op.drop_constraint(FK, 'billing_orders', type_='foreignkey')
    op.create_foreign_key(FK, 'billing_orders', 'billing_grants', ['grant_id'], ['id'],
                          ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint(FK, 'billing_orders', type_='foreignkey')
    op.create_foreign_key(FK, 'billing_orders', 'billing_grants', ['grant_id'], ['id'])
