"""identity: Sign in with Google, and parents inviting a child to their own login by email

Revision ID: 0015
Revises: 0014
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None

T = 'identity_email_tokens'
OLD = "purpose in ('verify_email','reset_password','guardian_consent')"
NEW = "purpose in ('verify_email','reset_password','guardian_consent','child_invite')"


def upgrade() -> None:
    op.add_column('identity_student_profiles',
                  sa.Column('invite_email', sa.String(length=320), nullable=True))
    op.drop_constraint(op.f('ck_identity_email_tokens_purpose'), T, type_='check')
    op.create_check_constraint(op.f('ck_identity_email_tokens_purpose'), T, NEW)
    op.create_table(
        'identity_external_logins',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('provider', sa.String(length=16), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.CheckConstraint("provider in ('google')",
                           name=op.f('ck_identity_external_logins_provider')),
        sa.ForeignKeyConstraint(['user_id'], ['identity_users.id'],
                                name=op.f('fk_identity_external_logins_user_id_identity_users'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_identity_external_logins')),
        sa.UniqueConstraint('provider', 'subject', name='uq_identity_external_logins_subject'),
    )
    op.create_index(op.f('ix_identity_external_logins_user_id'), 'identity_external_logins',
                    ['user_id'])
    op.create_table(
        'identity_login_states',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('state_hash', sa.String(length=64), nullable=False),
        sa.Column('nonce', sa.String(length=64), nullable=False),
        sa.Column('code_verifier', sa.String(length=128), nullable=False),
        sa.Column('intent', sa.String(length=16), nullable=False),
        sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("intent in ('sign_in','sign_up','accept_invite')",
                           name=op.f('ck_identity_login_states_intent')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_identity_login_states')),
        sa.UniqueConstraint('state_hash', name=op.f('uq_identity_login_states_state_hash')),
    )


def downgrade() -> None:
    op.drop_table('identity_login_states')
    op.drop_index(op.f('ix_identity_external_logins_user_id'), 'identity_external_logins')
    op.drop_table('identity_external_logins')
    op.execute(f"delete from {T} where purpose = 'child_invite'")
    op.drop_constraint(op.f('ck_identity_email_tokens_purpose'), T, type_='check')
    op.create_check_constraint(op.f('ck_identity_email_tokens_purpose'), T, OLD)
    op.drop_column('identity_student_profiles', 'invite_email')
