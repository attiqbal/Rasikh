"""study plans per course: an enrolment names its exam; one active plan per student and course

Revision ID: 0025
Revises: 0024
"""
import sqlalchemy as sa
from alembic import op

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None

TABLE = 'study_planner_enrollments'
INDEX = 'uq_study_planner_one_active'


def upgrade() -> None:
    op.add_column(TABLE, sa.Column('exam', sa.String(16), nullable=False, server_default='sat'))
    op.drop_index(INDEX, table_name=TABLE)
    op.create_index(INDEX, TABLE, ['student_profile_id', 'exam'], unique=True,
                    postgresql_where=sa.text("status = 'active'"))


def downgrade() -> None:
    op.drop_index(INDEX, table_name=TABLE)
    op.create_index(INDEX, TABLE, ['student_profile_id'], unique=True,
                    postgresql_where=sa.text("status = 'active'"))
    op.drop_column(TABLE, 'exam')
