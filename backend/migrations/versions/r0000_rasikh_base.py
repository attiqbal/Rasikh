"""rasikh base: start of the Rasikh migration series (no schema change)

Rasikh migrations are r0001 upward on the "rasikh" branch label, chained from this revision.
Numbers are reserved in docs/architecture/RASIKH_MIGRATIONS.md. There must only ever be one
head (tests/test_rasikh_migrations.py).

Revision ID: r0000
Revises: 0030
"""

revision = 'r0000'
down_revision = '0030'
branch_labels = ('rasikh',)
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
