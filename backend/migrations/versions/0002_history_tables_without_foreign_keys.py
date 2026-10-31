"""Consent history and audit events must survive deletion of the rows they mention.

Both tables are append-only (database trigger), so a cascading delete or SET NULL would be
blocked. Dropping the foreign keys keeps the records as proof, as the retention policy says.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

# SQLAlchemy shortened the long generated name from migration 0001 to fit 63 characters.
CONSENT_FK = "fk_identity_consent_records_student_profile_id_identity_eab5"

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "identity_consent_records",
        sa.Column("seq", sa.BigInteger(), sa.Identity(always=True), nullable=False),
    )
    op.create_unique_constraint(
        "uq_identity_consent_records_seq", "identity_consent_records", ["seq"]
    )
    op.drop_constraint(
        CONSENT_FK, "identity_consent_records", type_="foreignkey",
    )
    op.drop_constraint(
        "fk_admin_audit_events_actor_user_id_identity_users", "admin_audit_events",
        type_="foreignkey",
    )


def downgrade() -> None:
    op.create_foreign_key(
        "fk_admin_audit_events_actor_user_id_identity_users", "admin_audit_events",
        "identity_users", ["actor_user_id"], ["id"], ondelete="SET NULL",
    )
    op.create_foreign_key(
        CONSENT_FK, "identity_consent_records", "identity_student_profiles", ["student_profile_id"], ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_identity_consent_records_seq", "identity_consent_records", type_="unique")
    op.drop_column("identity_consent_records", "seq")
