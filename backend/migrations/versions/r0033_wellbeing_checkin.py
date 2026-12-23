"""wellbeing: the pupil check-in (belonging, worry, sleep) and parents' choices about it.

Revision ID: r0033
Revises: r0032
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0033'
down_revision = 'r0032'
branch_labels = None
depends_on = None

C, P = 'wellbeing_checkins', 'wellbeing_consents'
ORGS, PUPILS, USERS = 'schools_organisations', 'schools_pupils', 'identity_users'


def _fk(table: str, col: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([col], [f'{target}.id'], name=op.f(f'fk_{table}_{col}_{target}'))


def _id() -> sa.Column[object]:
    return sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False)


def upgrade() -> None:
    op.create_table(
        C, _id(),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=False),
        sa.Column('week', sa.Date(), nullable=False),
        sa.Column('belonging', sa.SmallInteger(), nullable=True),
        sa.Column('worry', sa.SmallInteger(), nullable=True),
        sa.Column('sleep', sa.SmallInteger(), nullable=True),
        sa.Column('wants_talk', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('method_version', sa.String(length=16), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('answered_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('followed_up_by', sa.Uuid(), nullable=True),
        sa.Column('followed_up_at', sa.DateTime(timezone=True), nullable=True),
        *(sa.CheckConstraint(f'{q} between 1 and 3', name=op.f(f'ck_{C}_{q}'))
          for q in ('belonging', 'worry', 'sleep')),
        sa.CheckConstraint('wants_talk or belonging is not null or worry is not null '
                           'or sleep is not null', name=op.f(f'ck_{C}_says_something')),
        sa.CheckConstraint('(followed_up_at is null) = (followed_up_by is null)',
                           name=op.f(f'ck_{C}_followed_up')),
        _fk(C, 'organisation_id', ORGS), _fk(C, 'pupil_id', PUPILS),
        _fk(C, 'followed_up_by', USERS),
        sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{C}')),
        sa.UniqueConstraint('pupil_id', 'client_key', name='uq_wellbeing_checkins_key'),
        sa.UniqueConstraint('pupil_id', 'week', name='uq_wellbeing_checkins_week'))
    for col in ('organisation_id', 'pupil_id', 'answered_at'):
        op.create_index(op.f(f'ix_{C}_{col}'), C, [col])
    op.create_table(
        P, _id(),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=False),
        sa.Column('parent_id', sa.Uuid(), nullable=False),
        sa.Column('granted', sa.Boolean(), nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), nullable=False),
        _fk(P, 'organisation_id', ORGS), _fk(P, 'pupil_id', PUPILS), _fk(P, 'parent_id', USERS),
        sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{P}')))
    for col in ('organisation_id', 'pupil_id'):
        op.create_index(op.f(f'ix_{P}_{col}'), P, [col])


def downgrade() -> None:
    op.drop_table(P)
    op.drop_table(C)
