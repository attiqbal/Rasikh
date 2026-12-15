"""continuity and meetings (B8): school closures, remote sessions, reach checks, welfare-flag
pointers, offline lesson packs and pupils' work on them (ink, typing or photos, synced from
offline); meeting-provider connections (with processor terms), teachers' host accounts, live
lessons, join clicks and attendance lines

No column holds a provider secret (connections name a secret-store entry) or special-nature data.
Written with down_revision r0012 (BUILD_2031.md); when merging rasikh-2031, change only this
file's down_revision to the current head.

Revision ID: r0021
Revises: r0012
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0021'
down_revision = 'r0012'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('continuity_closures',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('ends_on', sa.Date(), nullable=False),
    sa.Column('reason', sa.String(length=10), nullable=False),
    sa.Column('class_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=8), server_default='active', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('declared_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ended_by', sa.Uuid(), nullable=True),
    sa.Column('families_notified', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint("reason in ('weather','health','security','building','other')", name=op.f('ck_continuity_closures_reason')),
    sa.CheckConstraint("status in ('active','ended')", name=op.f('ck_continuity_closures_status')),
    sa.CheckConstraint('ends_on >= starts_on', name=op.f('ck_continuity_closures_days')),
    sa.ForeignKeyConstraint(['declared_by'], ['identity_users.id'], name=op.f('fk_continuity_closures_declared_by_identity_users')),
    sa.ForeignKeyConstraint(['ended_by'], ['identity_users.id'], name=op.f('fk_continuity_closures_ended_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_closures_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_closures')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_continuity_closures_key')
    )
    op.create_index(op.f('ix_continuity_closures_organisation_id'), 'continuity_closures', ['organisation_id'], unique=False)
    op.create_table('meetings_connections',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('provider', sa.String(length=12), nullable=False),
    sa.Column('credential_ref', sa.String(length=48), nullable=True),
    sa.Column('processor_terms', sa.String(length=300), nullable=False),
    sa.Column('terms_recorded_by', sa.Uuid(), nullable=False),
    sa.Column('terms_recorded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('data_region', sa.String(length=60), nullable=False),
    sa.Column('status', sa.String(length=8), server_default='active', nullable=False),
    sa.Column('connected_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("provider = 'manual' or credential_ref is not null", name=op.f('ck_meetings_connections_credential')),
    sa.CheckConstraint("provider in ('zoom','teams','meet','manual')", name=op.f('ck_meetings_connections_provider')),
    sa.CheckConstraint("status in ('active','revoked')", name=op.f('ck_meetings_connections_status')),
    sa.ForeignKeyConstraint(['connected_by'], ['identity_users.id'], name=op.f('fk_meetings_connections_connected_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_meetings_connections_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['terms_recorded_by'], ['identity_users.id'], name=op.f('fk_meetings_connections_terms_recorded_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meetings_connections')),
    sa.UniqueConstraint('organisation_id', 'provider', name='uq_meetings_connections_org')
    )
    op.create_index(op.f('ix_meetings_connections_organisation_id'), 'meetings_connections', ['organisation_id'], unique=False)
    op.create_table('meetings_host_accounts',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('person_id', sa.Uuid(), nullable=False),
    sa.Column('provider', sa.String(length=12), nullable=False),
    sa.Column('host_account', sa.String(length=200), nullable=False),
    sa.CheckConstraint("provider in ('zoom','teams','meet','manual')", name=op.f('ck_meetings_host_accounts_provider')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_meetings_host_accounts_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_meetings_host_accounts_person_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meetings_host_accounts')),
    sa.UniqueConstraint('organisation_id', 'person_id', 'provider', name='uq_meetings_host_accounts_person')
    )
    op.create_index(op.f('ix_meetings_host_accounts_organisation_id'), 'meetings_host_accounts', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_meetings_host_accounts_person_id'), 'meetings_host_accounts', ['person_id'], unique=False)
    op.create_table('continuity_lesson_packs',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('closure_id', sa.Uuid(), nullable=True),
    sa.Column('from_day', sa.Date(), nullable=False),
    sa.Column('to_day', sa.Date(), nullable=False),
    sa.Column('language', sa.String(length=4), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('lesson_count', sa.SmallInteger(), nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("language in ('ar','en','both')", name=op.f('ck_continuity_lesson_packs_language')),
    sa.CheckConstraint('to_day >= from_day', name=op.f('ck_continuity_lesson_packs_days')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_continuity_lesson_packs_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['closure_id'], ['continuity_closures.id'], name=op.f('fk_continuity_lesson_packs_closure_id_continuity_closures')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_continuity_lesson_packs_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_lesson_packs_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_lesson_packs')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_continuity_lesson_packs_key')
    )
    op.create_index(op.f('ix_continuity_lesson_packs_class_id'), 'continuity_lesson_packs', ['class_id'], unique=False)
    op.create_index(op.f('ix_continuity_lesson_packs_organisation_id'), 'continuity_lesson_packs', ['organisation_id'], unique=False)
    op.create_table('continuity_reach_checks',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('closure_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('source', sa.String(length=8), nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=False),
    sa.Column('need', sa.String(length=14), nullable=True),
    sa.Column('recorded_by', sa.Uuid(), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("need is null or need in ('device','internet','printed_pack')", name=op.f('ck_continuity_reach_checks_need')),
    sa.CheckConstraint("outcome in ('reached','no_answer')", name=op.f('ck_continuity_reach_checks_outcome')),
    sa.CheckConstraint("source in ('pupil','parent','staff')", name=op.f('ck_continuity_reach_checks_source')),
    sa.ForeignKeyConstraint(['closure_id'], ['continuity_closures.id'], name=op.f('fk_continuity_reach_checks_closure_id_continuity_closures')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_reach_checks_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_continuity_reach_checks_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['recorded_by'], ['identity_users.id'], name=op.f('fk_continuity_reach_checks_recorded_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_reach_checks')),
    sa.UniqueConstraint('closure_id', 'pupil_id', 'day', 'source', name='uq_continuity_reach_checks_day')
    )
    op.create_index(op.f('ix_continuity_reach_checks_closure_id'), 'continuity_reach_checks', ['closure_id'], unique=False)
    op.create_index(op.f('ix_continuity_reach_checks_organisation_id'), 'continuity_reach_checks', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_continuity_reach_checks_pupil_id'), 'continuity_reach_checks', ['pupil_id'], unique=False)
    op.create_table('continuity_welfare_flags',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('closure_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('flag_id', sa.Uuid(), nullable=False),
    sa.Column('unreached_days', sa.SmallInteger(), nullable=False),
    sa.Column('raised_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['closure_id'], ['continuity_closures.id'], name=op.f('fk_continuity_welfare_flags_closure_id_continuity_closures')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_welfare_flags_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_continuity_welfare_flags_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_welfare_flags')),
    sa.UniqueConstraint('closure_id', 'pupil_id', name='uq_continuity_welfare_flags_pupil')
    )
    op.create_index(op.f('ix_continuity_welfare_flags_closure_id'), 'continuity_welfare_flags', ['closure_id'], unique=False)
    op.create_index(op.f('ix_continuity_welfare_flags_organisation_id'), 'continuity_welfare_flags', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_continuity_welfare_flags_pupil_id'), 'continuity_welfare_flags', ['pupil_id'], unique=False)
    op.create_table('meetings_meetings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('provider', sa.String(length=12), nullable=False),
    sa.Column('connection_id', sa.Uuid(), nullable=True),
    sa.Column('external_id', sa.String(length=500), nullable=False),
    sa.Column('join_url', sa.String(length=500), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('record_to_cloud', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='scheduled', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("provider in ('zoom','teams','meet','manual')", name=op.f('ck_meetings_meetings_provider')),
    sa.CheckConstraint("status in ('scheduled','cancelled')", name=op.f('ck_meetings_meetings_status')),
    sa.CheckConstraint('ends_at > starts_at', name=op.f('ck_meetings_meetings_times')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_meetings_meetings_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['connection_id'], ['meetings_connections.id'], name=op.f('fk_meetings_meetings_connection_id_meetings_connections')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_meetings_meetings_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_meetings_meetings_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meetings_meetings')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_meetings_meetings_key')
    )
    op.create_index(op.f('ix_meetings_meetings_class_id'), 'meetings_meetings', ['class_id'], unique=False)
    op.create_index(op.f('ix_meetings_meetings_organisation_id'), 'meetings_meetings', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_meetings_meetings_starts_at'), 'meetings_meetings', ['starts_at'], unique=False)
    op.create_table('continuity_pack_work',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pack_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('item_key', sa.String(length=80), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('work_format', sa.String(length=24), nullable=False),
    sa.Column('client_saved_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('synced_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('version >= 1', name=op.f('ck_continuity_pack_work_version')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_pack_work_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pack_id'], ['continuity_lesson_packs.id'], name=op.f('fk_continuity_pack_work_pack_id_continuity_lesson_packs')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_continuity_pack_work_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_pack_work')),
    sa.UniqueConstraint('pack_id', 'pupil_id', 'item_key', name='uq_continuity_pack_work_item')
    )
    op.create_index(op.f('ix_continuity_pack_work_organisation_id'), 'continuity_pack_work', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_continuity_pack_work_pack_id'), 'continuity_pack_work', ['pack_id'], unique=False)
    op.create_index(op.f('ix_continuity_pack_work_pupil_id'), 'continuity_pack_work', ['pupil_id'], unique=False)
    op.create_table('continuity_remote_sessions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('closure_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('slot_ref', sa.String(length=64), nullable=False),
    sa.Column('subject', sa.String(length=40), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('mode', sa.String(length=10), nullable=False),
    sa.Column('teacher_id', sa.Uuid(), nullable=True),
    sa.Column('meeting_id', sa.Uuid(), nullable=True),
    sa.Column('explanation_url', sa.String(length=500), nullable=True),
    sa.Column('recap', sa.String(length=1500), nullable=True),
    sa.Column('recap_by', sa.Uuid(), nullable=True),
    sa.Column('standard_tags', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='planned', nullable=False),
    sa.CheckConstraint("mode in ('live','self_paced')", name=op.f('ck_continuity_remote_sessions_mode')),
    sa.CheckConstraint("status in ('planned','cancelled')", name=op.f('ck_continuity_remote_sessions_status')),
    sa.CheckConstraint('ends_at > starts_at', name=op.f('ck_continuity_remote_sessions_times')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_continuity_remote_sessions_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['closure_id'], ['continuity_closures.id'], name=op.f('fk_continuity_remote_sessions_closure_id_continuity_closures')),
    sa.ForeignKeyConstraint(['meeting_id'], ['meetings_meetings.id'], name=op.f('fk_continuity_remote_sessions_meeting_id_meetings_meetings')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_continuity_remote_sessions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['recap_by'], ['identity_users.id'], name=op.f('fk_continuity_remote_sessions_recap_by_identity_users')),
    sa.ForeignKeyConstraint(['teacher_id'], ['identity_users.id'], name=op.f('fk_continuity_remote_sessions_teacher_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_continuity_remote_sessions')),
    sa.UniqueConstraint('closure_id', 'class_id', 'slot_ref', name='uq_continuity_remote_sessions_slot')
    )
    op.create_index(op.f('ix_continuity_remote_sessions_class_id'), 'continuity_remote_sessions', ['class_id'], unique=False)
    op.create_index(op.f('ix_continuity_remote_sessions_closure_id'), 'continuity_remote_sessions', ['closure_id'], unique=False)
    op.create_index(op.f('ix_continuity_remote_sessions_day'), 'continuity_remote_sessions', ['day'], unique=False)
    op.create_index(op.f('ix_continuity_remote_sessions_organisation_id'), 'continuity_remote_sessions', ['organisation_id'], unique=False)
    op.create_table('meetings_attendance',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('meeting_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=True),
    sa.Column('unmatched_label', sa.String(length=80), nullable=True),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.Column('sources', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('present', sa.Boolean(), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='proposed', nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("pupil_id is not null or unmatched_label is not null or status = 'confirmed'", name=op.f('ck_meetings_attendance_who')),
    sa.CheckConstraint("status in ('proposed','confirmed')", name=op.f('ck_meetings_attendance_status')),
    sa.CheckConstraint('minutes >= 0', name=op.f('ck_meetings_attendance_minutes')),
    sa.ForeignKeyConstraint(['decided_by'], ['identity_users.id'], name=op.f('fk_meetings_attendance_decided_by_identity_users')),
    sa.ForeignKeyConstraint(['meeting_id'], ['meetings_meetings.id'], name=op.f('fk_meetings_attendance_meeting_id_meetings_meetings')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_meetings_attendance_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_meetings_attendance_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meetings_attendance')),
    sa.UniqueConstraint('meeting_id', 'pupil_id', name='uq_meetings_attendance_pupil')
    )
    op.create_index(op.f('ix_meetings_attendance_meeting_id'), 'meetings_attendance', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_meetings_attendance_organisation_id'), 'meetings_attendance', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_meetings_attendance_pupil_id'), 'meetings_attendance', ['pupil_id'], unique=False)
    op.create_table('meetings_join_clicks',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('meeting_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('first_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('clicks', sa.SmallInteger(), nullable=False),
    sa.ForeignKeyConstraint(['meeting_id'], ['meetings_meetings.id'], name=op.f('fk_meetings_join_clicks_meeting_id_meetings_meetings')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_meetings_join_clicks_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_meetings_join_clicks_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meetings_join_clicks')),
    sa.UniqueConstraint('meeting_id', 'pupil_id', name='uq_meetings_join_clicks_pupil')
    )
    op.create_index(op.f('ix_meetings_join_clicks_meeting_id'), 'meetings_join_clicks', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_meetings_join_clicks_organisation_id'), 'meetings_join_clicks', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_meetings_join_clicks_pupil_id'), 'meetings_join_clicks', ['pupil_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_meetings_join_clicks_pupil_id'), table_name='meetings_join_clicks')
    op.drop_index(op.f('ix_meetings_join_clicks_organisation_id'), table_name='meetings_join_clicks')
    op.drop_index(op.f('ix_meetings_join_clicks_meeting_id'), table_name='meetings_join_clicks')
    op.drop_table('meetings_join_clicks')
    op.drop_index(op.f('ix_meetings_attendance_pupil_id'), table_name='meetings_attendance')
    op.drop_index(op.f('ix_meetings_attendance_organisation_id'), table_name='meetings_attendance')
    op.drop_index(op.f('ix_meetings_attendance_meeting_id'), table_name='meetings_attendance')
    op.drop_table('meetings_attendance')
    op.drop_index(op.f('ix_continuity_remote_sessions_organisation_id'), table_name='continuity_remote_sessions')
    op.drop_index(op.f('ix_continuity_remote_sessions_day'), table_name='continuity_remote_sessions')
    op.drop_index(op.f('ix_continuity_remote_sessions_closure_id'), table_name='continuity_remote_sessions')
    op.drop_index(op.f('ix_continuity_remote_sessions_class_id'), table_name='continuity_remote_sessions')
    op.drop_table('continuity_remote_sessions')
    op.drop_index(op.f('ix_continuity_pack_work_pupil_id'), table_name='continuity_pack_work')
    op.drop_index(op.f('ix_continuity_pack_work_pack_id'), table_name='continuity_pack_work')
    op.drop_index(op.f('ix_continuity_pack_work_organisation_id'), table_name='continuity_pack_work')
    op.drop_table('continuity_pack_work')
    op.drop_index(op.f('ix_meetings_meetings_starts_at'), table_name='meetings_meetings')
    op.drop_index(op.f('ix_meetings_meetings_organisation_id'), table_name='meetings_meetings')
    op.drop_index(op.f('ix_meetings_meetings_class_id'), table_name='meetings_meetings')
    op.drop_table('meetings_meetings')
    op.drop_index(op.f('ix_continuity_welfare_flags_pupil_id'), table_name='continuity_welfare_flags')
    op.drop_index(op.f('ix_continuity_welfare_flags_organisation_id'), table_name='continuity_welfare_flags')
    op.drop_index(op.f('ix_continuity_welfare_flags_closure_id'), table_name='continuity_welfare_flags')
    op.drop_table('continuity_welfare_flags')
    op.drop_index(op.f('ix_continuity_reach_checks_pupil_id'), table_name='continuity_reach_checks')
    op.drop_index(op.f('ix_continuity_reach_checks_organisation_id'), table_name='continuity_reach_checks')
    op.drop_index(op.f('ix_continuity_reach_checks_closure_id'), table_name='continuity_reach_checks')
    op.drop_table('continuity_reach_checks')
    op.drop_index(op.f('ix_continuity_lesson_packs_organisation_id'), table_name='continuity_lesson_packs')
    op.drop_index(op.f('ix_continuity_lesson_packs_class_id'), table_name='continuity_lesson_packs')
    op.drop_table('continuity_lesson_packs')
    op.drop_index(op.f('ix_meetings_host_accounts_person_id'), table_name='meetings_host_accounts')
    op.drop_index(op.f('ix_meetings_host_accounts_organisation_id'), table_name='meetings_host_accounts')
    op.drop_table('meetings_host_accounts')
    op.drop_index(op.f('ix_meetings_connections_organisation_id'), table_name='meetings_connections')
    op.drop_table('meetings_connections')
    op.drop_index(op.f('ix_continuity_closures_organisation_id'), table_name='continuity_closures')
    op.drop_table('continuity_closures')
