"""evidence_pack (B7): supervised in-class and oral checks and their results (corrections keep
the old row), the learner-profile evidence store behind contracts.evidence, the school's own
rating levels, plan text and checklist answers, and frozen school evidence packs (aggregates
only, with a SHA-256).

Data classification (DATA-1, DATA-6): check results and profile events are personal data about
children (PDPPL Art. 16 special nature: children), school-internal, kept while the pupil is on
roll and erased through the privacy registry; staff notes never leave the school. School entries
and packs hold no pupil data (school-confidential); packs are kept for the licence cycle.

Revision ID: r0020
Revises: r0013
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0020'
down_revision = 'r0013'
branch_labels = None
depends_on = None


def _fk(table: str, column: str, target: str, ondelete: str | None = None) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([column], [f'{target}.id'], ondelete=ondelete,
                                   name=op.f(f'fk_{table}_{column}_{target}'))


def _pk(t: str) -> sa.PrimaryKeyConstraint:
    return sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}'))


def _id() -> sa.Column:
    return sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False)


def _created() -> sa.Column:
    return sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                     nullable=False)


def upgrade() -> None:
    t = 'evidence_checks'
    op.create_table(t, _id(),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('mode', sa.String(length=10), nullable=False),
    sa.Column('conditions', sa.String(length=10), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('standard_ids', postgresql.ARRAY(sa.Uuid()), nullable=False),
    sa.Column('supervised', sa.Boolean(), nullable=False),
    sa.Column('reportable', sa.Boolean(), nullable=False),
    sa.Column('method_version', sa.String(length=32), nullable=False),
    sa.Column('held_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('voided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('void_reason', sa.String(length=200), nullable=True),
    _created(),
    sa.CheckConstraint("kind in ('in_class','oral')", name=op.f(f'ck_{t}_kind')),
    sa.CheckConstraint("mode in ('written','practical','observed','spoken')", name=op.f(f'ck_{t}_mode')),
    sa.CheckConstraint("(kind = 'oral') = (mode = 'spoken')", name=op.f(f'ck_{t}_oral_is_spoken')),
    sa.CheckConstraint("conditions in ('closed','open_book')", name=op.f(f'ck_{t}_conditions')),
    sa.CheckConstraint('not reportable or supervised', name=op.f(f'ck_{t}_only_supervised_reportable')),
    sa.CheckConstraint('cardinality(standard_ids) between 1 and 5', name=op.f(f'ck_{t}_standards_count')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'teacher_id', 'identity_users'),
    _pk(t),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f(f'uq_{t}_organisation_id_client_key')),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'])
    op.create_index(op.f(f'ix_{t}_class_id'), t, ['class_id'])
    op.create_index('ix_evidence_checks_org_held', t, ['organisation_id', 'held_at'])

    t = 'evidence_check_results'
    op.create_table(t, _id(),
    sa.Column('check_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('score', sa.Float(), nullable=True),
    sa.Column('next_step', sa.String(length=280), nullable=True),
    sa.Column('note', sa.String(length=280), nullable=True),
    sa.Column('work_ref_kind', sa.String(length=32), nullable=True),
    sa.Column('work_ref_id', sa.Uuid(), nullable=True),
    sa.Column('explained', sa.String(length=6), nullable=True),
    sa.Column('recorded_by', sa.Uuid(), nullable=False),
    sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('superseded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('supersedes_id', sa.Uuid(), nullable=True),
    sa.CheckConstraint("outcome in ('secure','developing','not_yet','absent')", name=op.f(f'ck_{t}_outcome')),
    sa.CheckConstraint("explained is null or explained in ('yes','partly','no')", name=op.f(f'ck_{t}_explained')),
    sa.CheckConstraint("(outcome = 'absent') = (score is null)", name=op.f(f'ck_{t}_absent_has_no_score')),
    sa.CheckConstraint('(work_ref_kind is null) = (work_ref_id is null)', name=op.f(f'ck_{t}_work_ref_pair')),
    sa.CheckConstraint('explained is null or work_ref_id is not null', name=op.f(f'ck_{t}_explained_needs_work')),
    _fk(t, 'check_id', 'evidence_checks', 'CASCADE'), _fk(t, 'organisation_id', 'schools_organisations'),
    _fk(t, 'pupil_id', 'schools_pupils', 'CASCADE'), _fk(t, 'recorded_by', 'identity_users'),
    _fk(t, 'supersedes_id', 'evidence_check_results'),
    _pk(t),
    )
    op.create_index(op.f(f'ix_{t}_check_id'), t, ['check_id'])
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'])
    op.create_index('ix_evidence_check_results_pupil_standard', t, ['pupil_id', 'standard_id'])
    op.create_index('uq_evidence_check_results_live', t, ['check_id', 'pupil_id', 'standard_id'],
                    unique=True, postgresql_where=sa.text('superseded_at is null'))

    t = 'evidence_packs'
    op.create_table(t, _id(),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('school_year', sa.SmallInteger(), nullable=False),
    sa.Column('seq', sa.SmallInteger(), nullable=False),
    sa.Column('pack_version', sa.String(length=32), nullable=False),
    sa.Column('map_version', sa.String(length=32), nullable=False),
    sa.Column('settings_fingerprint', sa.String(length=64), nullable=False),
    sa.Column('content', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('built_by', sa.Uuid(), nullable=False),
    sa.Column('built_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('withdrawn_at', sa.DateTime(timezone=True), nullable=True),
    _created(),
    sa.CheckConstraint("status in ('built','withdrawn')", name=op.f(f'ck_{t}_status')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'built_by', 'identity_users'),
    _pk(t),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f(f'uq_{t}_organisation_id_client_key')),
    sa.UniqueConstraint('organisation_id', 'school_year', 'seq', name=op.f(f'uq_{t}_organisation_id_school_year_seq')),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'])

    t = 'evidence_profile_events'
    op.create_table(t, _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('standard_code', sa.String(length=48), nullable=False),
    sa.Column('framework_id', sa.Uuid(), nullable=True),
    sa.Column('source', sa.String(length=12), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('origin_kind', sa.String(length=32), nullable=True),
    sa.Column('origin_id', sa.Uuid(), nullable=True),
    sa.Column('method', sa.String(length=32), nullable=True),
    _created(),
    sa.CheckConstraint("source in ('practice','teacher','supervised','oral','project')", name=op.f(f'ck_{t}_source')),
    sa.CheckConstraint('score between 0 and 1', name=op.f(f'ck_{t}_score')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'pupil_id', 'schools_pupils', 'CASCADE'),
    _pk(t),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'])
    op.create_index('ix_evidence_profile_events_pupil_code', t, ['pupil_id', 'standard_code', 'at'])
    op.create_index('uq_evidence_profile_events_origin', t,
                    ['origin_kind', 'origin_id', 'pupil_id', 'standard_code'], unique=True,
                    postgresql_where=sa.text('origin_id is not null'))

    t = 'evidence_school_entries'
    op.create_table(t, _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('school_year', sa.SmallInteger(), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('code', sa.String(length=16), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=True),
    sa.Column('status', sa.String(length=16), nullable=True),
    sa.Column('text', sa.String(length=4000), nullable=True),
    sa.Column('revision', sa.SmallInteger(), nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("kind in ('criterion_level','plan_section','checklist')", name=op.f(f'ck_{t}_kind')),
    sa.CheckConstraint('level is null or level between 1 and 4', name=op.f(f'ck_{t}_level')),
    sa.CheckConstraint("(kind = 'criterion_level') = (level is not null)", name=op.f(f'ck_{t}_level_only_for_criteria')),
    sa.CheckConstraint("status is null or status in ('in_place','in_progress','not_started','not_applicable')", name=op.f(f'ck_{t}_status')),
    _fk(t, 'organisation_id', 'schools_organisations'), _fk(t, 'updated_by', 'identity_users'),
    _pk(t),
    sa.UniqueConstraint('organisation_id', 'school_year', 'kind', 'code', name=op.f(f'uq_{t}_organisation_id_school_year_kind_code')),
    )
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'])


def downgrade() -> None:
    for t in ('evidence_school_entries', 'evidence_profile_events', 'evidence_packs',
              'evidence_check_results', 'evidence_checks'):
        op.drop_table(t)
