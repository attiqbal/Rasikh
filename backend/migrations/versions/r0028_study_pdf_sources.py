"""Study space: PDFs as notebook sources. The PDF's text is read on the server and kept as a
snapshot of passages with page numbers; the file is not stored. Widens the source kinds.

Revision ID: r0028
Revises: r0027
"""
from alembic import op

revision = 'r0028'
down_revision = 'r0027'
branch_labels = None
depends_on = None

OLD = "kind in ('lesson','resource','standard','note')"
NEW = "kind in ('lesson','resource','standard','note','pdf')"


def upgrade() -> None:
    op.drop_constraint(op.f('ck_study_sources_kind'), 'study_sources', type_='check')
    op.create_check_constraint(op.f('ck_study_sources_kind'), 'study_sources', NEW)


def downgrade() -> None:
    op.execute("DELETE FROM study_sources WHERE kind = 'pdf'")
    op.drop_constraint(op.f('ck_study_sources_kind'), 'study_sources', type_='check')
    op.create_check_constraint(op.f('ck_study_sources_kind'), 'study_sources', OLD)
