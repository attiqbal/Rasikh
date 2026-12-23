"""safeguarding: the ministry's Student Protection and Care Policy (MoEHE circular 15 of 2025).
Named protection officers, the school's own dates for the yearly report, the remaining kinds of
concern, who an allegation is about, which outside body a case went to, investigation steps.

Revision ID: r0032
Revises: r0031
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0032'
down_revision = 'r0031'
branch_labels = None
depends_on = None

C, A, E = 'safeguarding_concerns', 'safeguarding_actions', 'safeguarding_escalations'
OF, Y = 'safeguarding_officers', 'safeguarding_protection_years'
ORGS, USERS = 'schools_organisations', 'identity_users'
OLD_CATEGORY = ("category in ('self_harm','abuse','bullying','distress','inappropriate_contact',"
                "'attendance','other','behaviour')")
NEW_CATEGORY = OLD_CATEGORY[:-1] + (",'neglect','peer_abuse','inappropriate_content',"
                                    "'staff_allegation','critical_incident')")
OLD_KIND = ("kind in ('raised','triage','assign','note','escalate','access_grant',"
            "'access_revoke','close','reopen')")
NEW_KIND = OLD_KIND[:-1] + ",'investigation')"


def _swap(table: str, name: str, rule: str) -> None:
    op.drop_constraint(op.f(f'ck_{table}_{name}'), table, type_='check')
    op.create_check_constraint(op.f(f'ck_{table}_{name}'), table, rule)


def _fk(table: str, col: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([col], [f'{target}.id'], name=op.f(f'fk_{table}_{col}_{target}'))


def upgrade() -> None:
    _swap(C, 'category', NEW_CATEGORY)
    _swap(A, 'kind', NEW_KIND)
    op.add_column(C, sa.Column('about_person', sa.Uuid(), nullable=True))
    op.create_foreign_key(op.f(f'fk_{C}_about_person_{USERS}'), C, USERS, ['about_person'], ['id'])
    op.add_column(E, sa.Column('agency_key', sa.String(length=12), nullable=True))
    op.create_check_constraint(
        op.f(f'ck_{E}_agency_key'), E,
        "agency_key is null or agency_key in "
        "('scap','police','aman','hmc','phcc','ministry','other')")
    op.create_table(
        OF,
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('person_id', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('name', sa.String(length=80), nullable=False),
        sa.Column('phone', sa.String(length=24), nullable=True),
        sa.Column('covers', sa.String(length=120), nullable=True),
        sa.Column('accreditation', sa.String(length=120), nullable=True),
        sa.Column('trained_on', sa.Date(), nullable=True),
        sa.Column('ministry_told_on', sa.Date(), nullable=True),
        sa.Column('started_on', sa.Date(), nullable=False),
        sa.Column('ended_on', sa.Date(), nullable=True),
        sa.Column('appointed_by', sa.Uuid(), nullable=False),
        sa.Column('ended_by', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.CheckConstraint("kind in ('officer','deputy')", name=op.f(f'ck_{OF}_kind')),
        sa.CheckConstraint('ended_on is null or ended_on >= started_on',
                           name=op.f(f'ck_{OF}_ends_after_start')),
        _fk(OF, 'organisation_id', ORGS), _fk(OF, 'person_id', USERS),
        _fk(OF, 'appointed_by', USERS), _fk(OF, 'ended_by', USERS),
        sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{OF}')),
        sa.UniqueConstraint('organisation_id', 'client_key',
                            name=op.f(f'uq_{OF}_organisation_id_client_key')))
    op.create_index(op.f(f'ix_{OF}_organisation_id'), OF, ['organisation_id'])
    op.create_index(f'uq_{OF}_current', OF, ['organisation_id', 'person_id'], unique=True,
                    postgresql_where=sa.text('ended_on is null'))
    op.create_table(
        Y,
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('school_year', sa.String(length=9), nullable=False),
        sa.Column('shared_with_staff_on', sa.Date(), nullable=True),
        sa.Column('shared_with_families_on', sa.Date(), nullable=True),
        sa.Column('pupils_taught_on', sa.Date(), nullable=True),
        sa.Column('staff_trained_on', sa.Date(), nullable=True),
        sa.Column('staff_trained', sa.SmallInteger(), nullable=True),
        sa.Column('backgrounds_checked_on', sa.Date(), nullable=True),
        sa.Column('policy_reviewed_on', sa.Date(), nullable=True),
        sa.Column('updated_by', sa.Uuid(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('staff_trained is null or staff_trained >= 0',
                           name=op.f(f'ck_{Y}_staff_trained')),
        _fk(Y, 'organisation_id', ORGS), _fk(Y, 'updated_by', USERS),
        sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{Y}')),
        sa.UniqueConstraint('organisation_id', 'school_year',
                            name=op.f(f'uq_{Y}_organisation_id_school_year')))
    op.create_index(op.f(f'ix_{Y}_organisation_id'), Y, ['organisation_id'])


def downgrade() -> None:
    # Fails while any case uses a new kind of concern or step: a child protection record is never
    # relabelled or dropped to go back a version.
    op.drop_table(Y)
    op.drop_table(OF)
    op.drop_constraint(op.f(f'ck_{E}_agency_key'), E, type_='check')
    op.drop_column(E, 'agency_key')
    op.drop_constraint(op.f(f'fk_{C}_about_person_{USERS}'), C, type_='foreignkey')
    op.drop_column(C, 'about_person')
    _swap(A, 'kind', OLD_KIND)
    _swap(C, 'category', OLD_CATEGORY)
