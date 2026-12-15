"""timetable (Rasikh 2031 B1): subjects, teacher allocations, periods, lesson slots and staff
import records

No pupil data. Import records keep row numbers and problem codes only, never emails.

Revision ID: r0014
Revises: r0012
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0014'
down_revision = 'r0012'
branch_labels = None
depends_on = None


def _fk(table: str, column: str, target: str, ondelete: str | None = None
        ) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([column], [f'{target}.id'], ondelete=ondelete,
                                   name=op.f(f'fk_{table}_{column}_{target}'))


def _id() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'),
                     nullable=False)


def _created() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                     nullable=False)


def _org_index(t: str) -> None:
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'], unique=False)


def upgrade() -> None:
    t = 'timetable_subjects'
    op.create_table(t,
    _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('name_ar', sa.String(length=80), nullable=True),
    sa.Column('standards_subject', sa.String(length=24), nullable=True),
    _created(),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    _fk(t, 'organisation_id', 'schools_organisations'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    sa.UniqueConstraint('organisation_id', 'code',
                        name=op.f(f'uq_{t}_organisation_id_code')),
    )
    _org_index(t)

    t = 'timetable_allocations'
    op.create_table(t,
    _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('subject_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('periods_per_week', sa.SmallInteger(), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    _created(),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('periods_per_week between 0 and 40',
                       name=op.f(f'ck_{t}_periods_per_week')),
    _fk(t, 'organisation_id', 'schools_organisations'),
    _fk(t, 'class_id', 'schools_classes', 'CASCADE'),
    _fk(t, 'subject_id', 'timetable_subjects'),
    _fk(t, 'teacher_id', 'identity_users', 'CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    )
    _org_index(t)
    for c in ('class_id', 'subject_id', 'teacher_id'):
        op.create_index(op.f(f'ix_{t}_{c}'), t, [c], unique=False)
    op.create_index('uq_timetable_allocations_active', t,
                    ['class_id', 'subject_id', 'teacher_id'], unique=True,
                    postgresql_where=sa.text('ended_at is null'))

    t = 'timetable_periods'
    op.create_table(t,
    _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('weekday', sa.SmallInteger(), nullable=False),
    sa.Column('seq', sa.SmallInteger(), nullable=False),
    sa.Column('label', sa.String(length=40), nullable=False),
    sa.Column('starts_at', sa.Time(), nullable=False),
    sa.Column('ends_at', sa.Time(), nullable=False),
    sa.Column('kind', sa.String(length=8), server_default='lesson', nullable=False),
    sa.CheckConstraint('weekday between 1 and 7', name=op.f(f'ck_{t}_weekday')),
    sa.CheckConstraint('seq between 1 and 20', name=op.f(f'ck_{t}_seq')),
    sa.CheckConstraint('starts_at < ends_at', name=op.f(f'ck_{t}_times')),
    sa.CheckConstraint("kind in ('lesson','break')", name=op.f(f'ck_{t}_kind')),
    _fk(t, 'organisation_id', 'schools_organisations'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    sa.UniqueConstraint('organisation_id', 'academic_year', 'weekday', 'seq',
                        name=op.f(f'uq_{t}_organisation_id_academic_year_weekday_seq')),
    )
    _org_index(t)

    t = 'timetable_slots'
    op.create_table(t,
    _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('period_id', sa.Uuid(), nullable=False),
    sa.Column('allocation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('week', sa.String(length=3), server_default='all', nullable=False),
    sa.Column('room', sa.String(length=40), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    _created(),
    sa.CheckConstraint("week in ('all','A','B')", name=op.f(f'ck_{t}_week')),
    _fk(t, 'organisation_id', 'schools_organisations'),
    _fk(t, 'period_id', 'timetable_periods', 'CASCADE'),
    _fk(t, 'allocation_id', 'timetable_allocations', 'CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    sa.UniqueConstraint('period_id', 'class_id', 'week', name='uq_timetable_slots_class'),
    sa.UniqueConstraint('period_id', 'teacher_id', 'week', name='uq_timetable_slots_teacher'),
    )
    _org_index(t)
    for c in ('period_id', 'allocation_id', 'class_id', 'teacher_id'):
        op.create_index(op.f(f'ix_{t}_{c}'), t, [c], unique=False)

    t = 'timetable_staff_imports'
    op.create_table(t,
    _id(),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    _created(),
    sa.Column('applied', sa.Boolean(), nullable=False),
    sa.Column('rows_total', sa.SmallInteger(), nullable=False),
    sa.Column('rows_ok', sa.SmallInteger(), nullable=False),
    sa.Column('problems', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    _fk(t, 'organisation_id', 'schools_organisations'),
    sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
    )
    _org_index(t)


def downgrade() -> None:
    for t in ('timetable_staff_imports', 'timetable_slots', 'timetable_periods',
              'timetable_allocations', 'timetable_subjects'):
        op.drop_table(t)
