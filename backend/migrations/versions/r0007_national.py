"""national (WS10): national releases (pooled school aggregates from locked national check-ins,
versioned, real or synthetic, never mixed) and their figures, with hidden-figure records. No pupil,
class or teacher is stored.

Chained on r0004 (WS5). If WS9's r0006 lands first, change only this down_revision to r0006.

Revision ID: r0007
Revises: r0006
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0007'
down_revision = 'r0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('national_releases',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('nation_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('data_kind', sa.String(length=10), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('school_year', sa.SmallInteger(), nullable=False),
    sa.Column('period_seq', sa.SmallInteger(), nullable=False),
    sa.Column('period_name_en', sa.String(length=40), nullable=False),
    sa.Column('period_name_ar', sa.String(length=40), nullable=False),
    sa.Column('version', sa.SmallInteger(), nullable=False),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('profile_key', sa.String(length=40), nullable=True),
    sa.Column('settings', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('schools_included', sa.Integer(), nullable=False),
    sa.Column('schools_left_out', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('snapshot_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('labels', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('generator', sa.String(length=32), nullable=True),
    sa.Column('seed', sa.Integer(), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(data_kind = 'real') = (created_by is not null)", name=op.f('ck_national_releases_creator')),
    sa.CheckConstraint("(data_kind = 'synthetic') = (generator is not null)", name=op.f('ck_national_releases_generator')),
    sa.CheckConstraint("data_kind in ('real','synthetic')", name=op.f('ck_national_releases_data_kind')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_national_releases_created_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_national_releases')),
    sa.UniqueConstraint('nation_id', 'client_key', name=op.f('uq_national_releases_nation_id_client_key')),
    sa.UniqueConstraint('nation_id', 'data_kind', 'subject', 'school_year', 'period_seq', 'version', name=op.f('uq_national_releases_nation_id_data_kind_subject_school_year_period_seq_version'))
    )
    op.create_index(op.f('ix_national_releases_nation_id'), 'national_releases', ['nation_id'], unique=False)
    op.create_table('national_cells',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('release_id', sa.Uuid(), nullable=False),
    sa.Column('breakdown', sa.String(length=12), nullable=False),
    sa.Column('value', sa.String(length=40), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('track', sa.String(length=12), nullable=False),
    sa.Column('standard_key', sa.String(length=36), nullable=False),
    sa.Column('standard_id', sa.Uuid(), nullable=True),
    sa.Column('schools', sa.Integer(), nullable=False),
    sa.Column('roster', sa.Integer(), nullable=False),
    sa.Column('sat', sa.Integer(), nullable=False),
    sa.Column('pupils', sa.Integer(), nullable=False),
    sa.Column('mean', sa.Float(), nullable=True),
    sa.Column('lower', sa.Float(), nullable=True),
    sa.Column('upper', sa.Float(), nullable=True),
    sa.Column('reaching', sa.Float(), nullable=True),
    sa.Column('reaching_lower', sa.Float(), nullable=True),
    sa.Column('reaching_upper', sa.Float(), nullable=True),
    sa.Column('participation', sa.Float(), nullable=True),
    sa.Column('low_participation', sa.Boolean(), nullable=False),
    sa.Column('integrity', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('suppressed', sa.String(length=10), nullable=True),
    sa.CheckConstraint("breakdown in ('nation','region','curriculum','voucher','school_type','school')", name=op.f('ck_national_cells_breakdown')),
    sa.CheckConstraint("suppressed is null or suppressed in ('pupils','schools','secondary')", name=op.f('ck_national_cells_suppressed')),
    sa.CheckConstraint('suppressed is null or (pupils = 0 and schools = 0 and mean is null and reaching is null and participation is null)', name=op.f('ck_national_cells_hidden_empty')),
    sa.ForeignKeyConstraint(['release_id'], ['national_releases.id'], name=op.f('fk_national_cells_release_id_national_releases'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], name=op.f('fk_national_cells_standard_id_standards_standards')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_national_cells')),
    sa.UniqueConstraint('release_id', 'breakdown', 'value', 'grade', 'track', 'standard_key', name=op.f('uq_national_cells_release_id_breakdown_value_grade_track_standard_key'))
    )
    op.create_index('ix_national_cells_lookup', 'national_cells', ['release_id', 'breakdown', 'grade'], unique=False)
    op.create_index(op.f('ix_national_cells_release_id'), 'national_cells', ['release_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_national_cells_release_id'), table_name='national_cells')
    op.drop_index('ix_national_cells_lookup', table_name='national_cells')
    op.drop_table('national_cells')
    op.drop_index(op.f('ix_national_releases_nation_id'), table_name='national_releases')
    op.drop_table('national_releases')
