"""reading fluency (P5): KG-3 one-minute reading checks marked by the teacher, reading weeks
(windows) that make supervised readings check evidence, append-only parent consents to audio
recording, and recording references with a delete-after time (no audio in the database)

Revision ID: r0011
Revises: r0010
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0011'
down_revision = 'r0010'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('reading_fluency_audio_consents',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=8), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("action in ('grant','withdraw')", name=op.f('ck_reading_fluency_audio_consents_action')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_reading_fluency_audio_consents_parent_id_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reading_fluency_audio_consents_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reading_fluency_audio_consents'))
    )
    op.create_index(op.f('ix_reading_fluency_audio_consents_organisation_id'), 'reading_fluency_audio_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reading_fluency_audio_consents_pupil_id'), 'reading_fluency_audio_consents', ['pupil_id'], unique=False)
    op.create_table('reading_fluency_windows',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('scope_level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=True),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('supervised', sa.Boolean(), nullable=False),
    sa.Column('locked', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('benchmark_profile', sa.String(length=32), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('(scope_level = 3) = (organisation_id is not null)', name=op.f('ck_reading_fluency_windows_school_window_has_org')),
    sa.CheckConstraint('closes_at > opens_at', name=op.f('ck_reading_fluency_windows_closes_after_open')),
    sa.CheckConstraint('grade between 0 and 3', name=op.f('ck_reading_fluency_windows_grade')),
    sa.CheckConstraint('not locked or scope_level in (1,2)', name=op.f('ck_reading_fluency_windows_only_authority_locks')),
    sa.CheckConstraint('scope_level in (1,2,3)', name=op.f('ck_reading_fluency_windows_scope_level')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_reading_fluency_windows_created_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reading_fluency_windows')),
    sa.UniqueConstraint('scope_id', 'client_key', name=op.f('uq_reading_fluency_windows_scope_id_client_key'))
    )
    op.create_index(op.f('ix_reading_fluency_windows_organisation_id'), 'reading_fluency_windows', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reading_fluency_windows_scope_id'), 'reading_fluency_windows', ['scope_id'], unique=False)
    op.create_table('reading_fluency_readings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=False),
    sa.Column('window_id', sa.Uuid(), nullable=True),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('probe_key', sa.String(length=32), nullable=False),
    sa.Column('probe_set', sa.String(length=32), nullable=False),
    sa.Column('form', sa.String(length=1), nullable=False),
    sa.Column('probe_provenance', sa.String(length=20), nullable=False),
    sa.Column('tier', sa.String(length=16), nullable=False),
    sa.Column('status', sa.String(length=8), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('attempted', sa.SmallInteger(), nullable=True),
    sa.Column('error_positions', postgresql.ARRAY(sa.SmallInteger()), nullable=True),
    sa.Column('questions_asked', sa.SmallInteger(), nullable=True),
    sa.Column('right_positions', postgresql.ARRAY(sa.SmallInteger()), nullable=True),
    sa.Column('correct', sa.SmallInteger(), nullable=True),
    sa.Column('seconds', sa.Float(), nullable=True),
    sa.Column('per_minute', sa.Float(), nullable=True),
    sa.Column('accuracy', sa.Float(), nullable=True),
    sa.Column('discontinued', sa.Boolean(), nullable=True),
    sa.Column('band', sa.String(length=16), nullable=True),
    sa.Column('method_version', sa.String(length=16), nullable=True),
    sa.Column('profile_key', sa.String(length=32), nullable=True),
    sa.Column('reportable', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("band is null or band in ('on_track','developing','needs_support')", name=op.f('ck_reading_fluency_readings_band')),
    sa.CheckConstraint("kind in ('letter_sounds','words','nonwords','passage')", name=op.f('ck_reading_fluency_readings_kind')),
    sa.CheckConstraint("not reportable or tier <> 'practice'", name=op.f('ck_reading_fluency_readings_practice_not_reportable')),
    sa.CheckConstraint("status in ('started','scored','stopped')", name=op.f('ck_reading_fluency_readings_status')),
    sa.CheckConstraint("tier in ('practice','school_check','national_check')", name=op.f('ck_reading_fluency_readings_tier')),
    sa.CheckConstraint('grade between 0 and 3', name=op.f('ck_reading_fluency_readings_grade')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reading_fluency_readings_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['teacher_id'], ['identity_users.id'], name=op.f('fk_reading_fluency_readings_teacher_id_identity_users')),
    sa.ForeignKeyConstraint(['window_id'], ['reading_fluency_windows.id'], name=op.f('fk_reading_fluency_readings_window_id_reading_fluency_windows')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reading_fluency_readings')),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f('uq_reading_fluency_readings_organisation_id_client_key'))
    )
    op.create_index(op.f('ix_reading_fluency_readings_class_id'), 'reading_fluency_readings', ['class_id'], unique=False)
    op.create_index(op.f('ix_reading_fluency_readings_organisation_id'), 'reading_fluency_readings', ['organisation_id'], unique=False)
    op.create_index('ix_reading_fluency_readings_pupil_kind', 'reading_fluency_readings', ['pupil_id', 'kind', 'started_at'], unique=False)
    op.create_table('reading_fluency_recordings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('reading_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('storage_ref', sa.String(length=200), nullable=True),
    sa.Column('delete_after', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_reading_fluency_recordings_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['reading_id'], ['reading_fluency_readings.id'], name=op.f('fk_reading_fluency_recordings_reading_id_reading_fluency_readings'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reading_fluency_recordings')),
    sa.UniqueConstraint('reading_id', name=op.f('uq_reading_fluency_recordings_reading_id'))
    )
    op.create_index(op.f('ix_reading_fluency_recordings_delete_after'), 'reading_fluency_recordings', ['delete_after'], unique=False)
    op.create_index(op.f('ix_reading_fluency_recordings_organisation_id'), 'reading_fluency_recordings', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_reading_fluency_recordings_pupil_id'), 'reading_fluency_recordings', ['pupil_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_reading_fluency_recordings_pupil_id'), table_name='reading_fluency_recordings')
    op.drop_index(op.f('ix_reading_fluency_recordings_organisation_id'), table_name='reading_fluency_recordings')
    op.drop_index(op.f('ix_reading_fluency_recordings_delete_after'), table_name='reading_fluency_recordings')
    op.drop_table('reading_fluency_recordings')
    op.drop_index('ix_reading_fluency_readings_pupil_kind', table_name='reading_fluency_readings')
    op.drop_index(op.f('ix_reading_fluency_readings_organisation_id'), table_name='reading_fluency_readings')
    op.drop_index(op.f('ix_reading_fluency_readings_class_id'), table_name='reading_fluency_readings')
    op.drop_table('reading_fluency_readings')
    op.drop_index(op.f('ix_reading_fluency_windows_scope_id'), table_name='reading_fluency_windows')
    op.drop_index(op.f('ix_reading_fluency_windows_organisation_id'), table_name='reading_fluency_windows')
    op.drop_table('reading_fluency_windows')
    op.drop_index(op.f('ix_reading_fluency_audio_consents_pupil_id'), table_name='reading_fluency_audio_consents')
    op.drop_index(op.f('ix_reading_fluency_audio_consents_organisation_id'), table_name='reading_fluency_audio_consents')
    op.drop_table('reading_fluency_audio_consents')
