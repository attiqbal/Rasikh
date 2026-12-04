"""account audit fixes: change-email links, and a mark for the consent reminder email

Revision ID: 0029
Revises: 0028
"""
import sqlalchemy as sa
from alembic import op

revision = '0029'
down_revision = '0028'
branch_labels = None
depends_on = None

T = 'identity_email_tokens'
OLD = "purpose in ('verify_email','reset_password','guardian_consent','child_invite')"
NEW = ("purpose in ('verify_email','reset_password','guardian_consent','child_invite',"
       "'change_email')")


def upgrade() -> None:
    op.drop_constraint(op.f('ck_identity_email_tokens_purpose'), T, type_='check')
    op.create_check_constraint(op.f('ck_identity_email_tokens_purpose'), T, NEW)
    # When the "your student is still waiting for your consent" reminder went out (once).
    op.add_column('identity_student_profiles',
                  sa.Column('consent_reminded_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('identity_student_profiles', 'consent_reminded_at')
    op.execute(f"delete from {T} where purpose = 'change_email'")
    op.drop_constraint(op.f('ck_identity_email_tokens_purpose'), T, type_='check')
    op.create_check_constraint(op.f('ck_identity_email_tokens_purpose'), T, OLD)
