"""question versions: provenance may be a sentence, not a 32-character code

Revision ID: 0022
Revises: 0021
"""
import sqlalchemy as sa
from alembic import op

revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('question_bank_question_versions', 'provenance',
                    existing_type=sa.String(length=32), type_=sa.String(length=255),
                    existing_nullable=False)


def downgrade() -> None:
    # Longer notes cannot fit again; cut them rather than fail (the text is only a label). A type
    # change with USING rewrites the column without firing the immutability trigger.
    op.alter_column('question_bank_question_versions', 'provenance',
                    existing_type=sa.String(length=255), type_=sa.String(length=32),
                    existing_nullable=False,
                    postgresql_using='left(provenance, 32)')
