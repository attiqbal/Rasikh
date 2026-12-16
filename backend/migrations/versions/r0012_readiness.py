"""readiness (WS6): pupils' secondary tracks (append-only history), pathway interests, and
stored readiness-v1 reviews

No column holds a percentage, predicted score or rank: reviews store counts of standards by
status, the guidance label and next steps, with their method version.

Revision ID: r0012
Revises: r0011
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0012'
down_revision = 'r0011'
branch_labels = None
depends_on = None


def _fk_user(table: str, column: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([column], ['identity_users.id'],
                                   name=op.f(f'fk_{table}_{column}_identity_users'))


def _fk(table: str, column: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([column], [f'{target}.id'],
                                   name=op.f(f'fk_{table}_{column}_{target}'))


def upgrade() -> None:
    t = 'readiness_stream_history'
    op.create_table(t,
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('stream', sa.String(length=12), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=False),
    sa.Column('set_by', sa.Uuid(), nullable=False),
    sa.Column('set_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("stream in ('literary','scientific','technical')", name=op.f(f'ck_{t}_stream')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'pupil_id', 'schools_pupils'),
    _fk_user(t, 'set_by'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'], unique=False)
    op.create_index(op.f(f'ix_{t}_pupil_id'), t, ['pupil_id'], unique=False)

    t = 'readiness_interests'
    op.create_table(t,
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('pathway_id', sa.String(length=40), nullable=False),
    sa.Column('chosen_at', sa.DateTime(timezone=True), nullable=False),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'pupil_id', 'schools_pupils'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    sa.UniqueConstraint('pupil_id', 'pathway_id', name='uq_readiness_interests_pupil_pathway'),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'], unique=False)
    op.create_index(op.f(f'ix_{t}_pupil_id'), t, ['pupil_id'], unique=False)

    t = 'readiness_reviews'
    op.create_table(t,
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('stream', sa.String(length=12), nullable=True),
    sa.Column('grades', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('counts', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('guidance', sa.String(length=24), nullable=False),
    sa.Column('next_steps', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('standards', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('profile_keys', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=16), nullable=False),
    sa.Column('evidence_key', sa.String(length=64), nullable=False),
    sa.Column('computed_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("guidance in ('not_enough_evidence','secure_so_far','mostly_secure',"
                       "'needs_support')", name=op.f(f'ck_{t}_guidance')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'pupil_id', 'schools_pupils'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    sa.UniqueConstraint('pupil_id', 'subject', 'method_version', 'evidence_key',
                        name='uq_readiness_reviews_evidence'),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'], unique=False)
    op.create_index(op.f(f'ix_{t}_pupil_id'), t, ['pupil_id'], unique=False)


def downgrade() -> None:
    for t in ('readiness_reviews', 'readiness_interests', 'readiness_stream_history'):
        op.drop_index(op.f(f'ix_{t}_pupil_id'), table_name=t)
        op.drop_index(op.f(f'ix_{t}_organisation_id'), table_name=t)
        op.drop_table(t)
