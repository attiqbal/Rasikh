"""rasikh WS1: each account's interface language (English or Arabic)

The language a question is written in is not stored here: it is the item's `lang` field, inside
the version's content, so it is hashed and frozen with the version (invariant 4).

Revision ID: r0005
Revises: 0030 (to become r0000 once the rasikh base revision lands; fix only this line)
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0005'
down_revision = '0030'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('identity_users', sa.Column(
        'locale', sa.String(2), nullable=False, server_default='en'))
    op.create_check_constraint('locale', 'identity_users', "locale in ('en','ar')")


def downgrade() -> None:
    op.drop_constraint(op.f('ck_identity_users_locale'), 'identity_users', type_='check')
    op.drop_column('identity_users', 'locale')
