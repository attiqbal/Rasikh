"""identity: account type (parent or learner) and per-exam enrolments

Existing accounts all came through the parent/guardian sign-up, so they become 'parent'. Every
existing student is enrolled in the SAT, the only course so far.

Revision ID: 0012
Revises: 0011
"""
import sqlalchemy as sa
from alembic import op


revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

E = 'identity_enrolments'


def upgrade() -> None:
    op.add_column('identity_users', sa.Column('account_type', sa.String(length=8),
                                              server_default='parent', nullable=False))
    op.create_check_constraint(op.f('ck_identity_users_account_type'), 'identity_users',
                               "account_type in ('parent','learner')")
    op.create_table(
        E,
        sa.Column('student_profile_id', sa.Uuid(), nullable=False),
        sa.Column('exam_code', sa.String(length=16), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.ForeignKeyConstraint(['student_profile_id'], ['identity_student_profiles.id'],
                                name=op.f('fk_identity_enrolments_student_profile_id_identity_student_profiles'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('student_profile_id', 'exam_code',
                                name=op.f('pk_identity_enrolments')),
    )
    op.execute(f"insert into {E} (student_profile_id, exam_code) "
               "select id, 'sat' from identity_student_profiles")


def downgrade() -> None:
    op.drop_table(E)
    op.drop_constraint(op.f('ck_identity_users_account_type'), 'identity_users', type_='check')
    op.drop_column('identity_users', 'account_type')
