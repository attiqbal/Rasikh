"""privacy retention: when an account was last used, warned and erased; old audit and consent
rows may be deleted once their retention period has passed

Revision ID: 0027
Revises: 0026
"""
import sqlalchemy as sa
from alembic import op

revision = '0027'
down_revision = '0026'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('identity_users',
                  sa.Column('last_active_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('identity_users',
                  sa.Column('inactivity_warned_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('identity_users',
                  sa.Column('purged_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('identity_student_profiles',
                  sa.Column('turning_18_notified_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('identity_student_profiles',
                  sa.Column('keep_guardian_linked', sa.Boolean(), nullable=False,
                            server_default=sa.false()))
    # Start every existing account from its latest sign-in, or from the day it was made.
    op.execute("""
        update identity_users u set last_active_at = greatest(
            u.created_at,
            coalesce((select max(s.last_seen_at) from identity_sessions s where s.user_id = u.id),
                     u.created_at))
    """)
    # The two history tables stay append-only, with one exception: a row may be deleted once the
    # retention policy says it must go (audit events after 24 months, consent records after 6
    # years). Updates are still refused.
    op.execute("""
        CREATE OR REPLACE FUNCTION append_only_guard() RETURNS trigger AS $$
        BEGIN
          -- Nested on purpose: each table has its own time column, and PL/pgSQL would look up
          -- both columns if the two tests shared one condition.
          IF TG_OP = 'DELETE' THEN
            IF TG_TABLE_NAME = 'admin_audit_events' THEN
              IF OLD.at < now() - interval '24 months' THEN
                RETURN OLD;
              END IF;
            ELSIF TG_TABLE_NAME = 'identity_consent_records' THEN
              IF OLD.recorded_at < now() - interval '6 years' THEN
                RETURN OLD;
              END IF;
            END IF;
          END IF;
          RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
        END;
        $$ LANGUAGE plpgsql
    """)


def downgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION append_only_guard() RETURNS trigger AS $$
        BEGIN
          RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
        END;
        $$ LANGUAGE plpgsql
    """)
    op.drop_column('identity_student_profiles', 'keep_guardian_linked')
    op.drop_column('identity_student_profiles', 'turning_18_notified_at')
    op.drop_column('identity_users', 'purged_at')
    op.drop_column('identity_users', 'inactivity_warned_at')
    op.drop_column('identity_users', 'last_active_at')
