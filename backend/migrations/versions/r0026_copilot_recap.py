"""Copilot lesson recaps: the teacher copilot can draft a recap of a closure lesson (B8) for the
teacher to edit and save on the session. Widens the copilot draft kinds.

Revision ID: r0026
Revises: r0025
"""
from alembic import op

revision = 'r0026'
down_revision = 'r0025'
branch_labels = None
depends_on = None

OLD = "kind in ('lesson_plan','differentiated_task','parent_message')"
NEW = "kind in ('lesson_plan','differentiated_task','parent_message','lesson_recap')"


def upgrade() -> None:
    op.drop_constraint(op.f('ck_copilot_drafts_kind'), 'copilot_drafts', type_='check')
    op.create_check_constraint(op.f('ck_copilot_drafts_kind'), 'copilot_drafts', NEW)


def downgrade() -> None:
    op.execute("DELETE FROM copilot_drafts WHERE kind = 'lesson_recap'")
    op.drop_constraint(op.f('ck_copilot_drafts_kind'), 'copilot_drafts', type_='check')
    op.create_check_constraint(op.f('ck_copilot_drafts_kind'), 'copilot_drafts', OLD)
