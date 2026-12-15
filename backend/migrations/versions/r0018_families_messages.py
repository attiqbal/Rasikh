"""families and messages (B5, Rasikh 2031): notifications with quiet hours and digests,
notices and receipts, logged parent-teacher threads and messages (append-only), leaders'
recorded thread views, weekly teacher-approved family messages and their reads, and the KG-6
portfolio (items tagged to standards, family notes, parents' media consents)

No marks or scores. Written against r0012 per BUILD_2031.md; only this file's down_revision
changes when rasikh-2031 moves on.

Revision ID: r0018
Revises: r0012
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0018'
down_revision = 'r0012'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('comms_digests',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('recipient_id', sa.Uuid(), nullable=False),
    sa.Column('period', sa.String(length=8), nullable=False),
    sa.Column('slot_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('item_count', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("period in ('daily','weekly')", name=op.f('ck_comms_digests_period')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_digests_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['recipient_id'], ['identity_users.id'], name=op.f('fk_comms_digests_recipient_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_digests'))
    )
    op.create_index(op.f('ix_comms_digests_organisation_id'), 'comms_digests', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_digests_recipient_id'), 'comms_digests', ['recipient_id'], unique=False)
    op.create_table('comms_notices',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=True),
    sa.Column('audience', sa.String(length=8), nullable=False),
    sa.Column('title_ar', sa.String(length=120), nullable=True),
    sa.Column('body_ar', sa.Text(), nullable=True),
    sa.Column('title_en', sa.String(length=120), nullable=True),
    sa.Column('body_en', sa.Text(), nullable=True),
    sa.Column('needs_ack', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('urgent', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('author_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('withdrawn_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("audience in ('families','parents','pupils','staff')", name=op.f('ck_comms_notices_audience')),
    sa.CheckConstraint('(title_ar is not null and body_ar is not null) or (title_en is not null and body_en is not null)', name=op.f('ck_comms_notices_language')),
    sa.ForeignKeyConstraint(['author_id'], ['identity_users.id'], name=op.f('fk_comms_notices_author_id_identity_users')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_comms_notices_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_notices_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_notices')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_comms_notices_key')
    )
    op.create_index(op.f('ix_comms_notices_class_id'), 'comms_notices', ['class_id'], unique=False)
    op.create_index(op.f('ix_comms_notices_organisation_id'), 'comms_notices', ['organisation_id'], unique=False)
    op.create_table('comms_notifications',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('recipient_id', sa.Uuid(), nullable=False),
    sa.Column('audience', sa.String(length=8), nullable=False),
    sa.Column('template_key', sa.String(length=64), nullable=False),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('urgency', sa.String(length=8), nullable=False),
    sa.Column('dedupe_key', sa.String(length=128), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('deliver_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('digest_period', sa.String(length=8), nullable=True),
    sa.Column('digest_id', sa.Uuid(), nullable=True),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("audience in ('parent','staff','pupil')", name=op.f('ck_comms_notifications_audience')),
    sa.CheckConstraint("status in ('pending','delivered','cancelled')", name=op.f('ck_comms_notifications_status')),
    sa.CheckConstraint("urgency in ('routine','timely','urgent')", name=op.f('ck_comms_notifications_urgency')),
    sa.ForeignKeyConstraint(['digest_id'], ['comms_digests.id'], name=op.f('fk_comms_notifications_digest_id_comms_digests')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_notifications_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['recipient_id'], ['identity_users.id'], name=op.f('fk_comms_notifications_recipient_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_notifications')),
    sa.UniqueConstraint('recipient_id', 'dedupe_key', name='uq_comms_notifications_dedupe')
    )
    op.create_index('ix_comms_notifications_due', 'comms_notifications', ['status', 'deliver_at'], unique=False)
    op.create_index(op.f('ix_comms_notifications_organisation_id'), 'comms_notifications', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_notifications_recipient_id'), 'comms_notifications', ['recipient_id'], unique=False)
    op.create_table('comms_threads',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('staff_id', sa.Uuid(), nullable=False),
    sa.Column('topic', sa.String(length=120), nullable=False),
    sa.Column('status', sa.String(length=6), server_default='open', nullable=False),
    sa.Column('started_by', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status in ('open','closed')", name=op.f('ck_comms_threads_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_threads_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_comms_threads_parent_id_identity_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_comms_threads_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['staff_id'], ['identity_users.id'], name=op.f('fk_comms_threads_staff_id_identity_users')),
    sa.ForeignKeyConstraint(['started_by'], ['identity_users.id'], name=op.f('fk_comms_threads_started_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_threads')),
    sa.UniqueConstraint('started_by', 'client_key', name='uq_comms_threads_key')
    )
    op.create_index(op.f('ix_comms_threads_organisation_id'), 'comms_threads', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_threads_parent_id'), 'comms_threads', ['parent_id'], unique=False)
    op.create_index(op.f('ix_comms_threads_pupil_id'), 'comms_threads', ['pupil_id'], unique=False)
    op.create_index(op.f('ix_comms_threads_staff_id'), 'comms_threads', ['staff_id'], unique=False)
    op.create_table('comms_weekly_messages',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=16), nullable=False),
    sa.Column('week_start', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=8), server_default='draft', nullable=False),
    sa.Column('method_version', sa.String(length=16), nullable=False),
    sa.Column('worked_on', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('next_steps', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('home_tip_key', sa.String(length=48), nullable=True),
    sa.Column('note_ar', sa.String(length=300), nullable=True),
    sa.Column('note_en', sa.String(length=300), nullable=True),
    sa.Column('note_source', sa.String(length=2), nullable=True),
    sa.Column('note_ai_drafted', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('edited', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('approved_by', sa.Uuid(), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('skipped_reason', sa.String(length=24), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("note_source is null or note_source in ('ar','en')", name=op.f('ck_comms_weekly_messages_note_source')),
    sa.CheckConstraint("status in ('draft','approved','sent','skipped')", name=op.f('ck_comms_weekly_messages_status')),
    sa.ForeignKeyConstraint(['approved_by'], ['identity_users.id'], name=op.f('fk_comms_weekly_messages_approved_by_identity_users')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_comms_weekly_messages_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_weekly_messages_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_comms_weekly_messages_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_weekly_messages')),
    sa.UniqueConstraint('class_id', 'pupil_id', 'subject', 'week_start', name='uq_comms_weekly_messages_week')
    )
    op.create_index(op.f('ix_comms_weekly_messages_class_id'), 'comms_weekly_messages', ['class_id'], unique=False)
    op.create_index(op.f('ix_comms_weekly_messages_organisation_id'), 'comms_weekly_messages', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_weekly_messages_pupil_id'), 'comms_weekly_messages', ['pupil_id'], unique=False)
    op.create_table('portfolio_items',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.String(length=8), nullable=False),
    sa.Column('area', sa.String(length=20), server_default='learning', nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=True),
    sa.Column('caption', sa.String(length=500), nullable=True),
    sa.Column('caption_language', sa.String(length=2), nullable=True),
    sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('added_by', sa.Uuid(), nullable=False),
    sa.Column('added_by_role', sa.String(length=8), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('teacher_comment', sa.String(length=500), nullable=True),
    sa.Column('share_with_family', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('hidden_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("added_by_role in ('teacher','pupil')", name=op.f('ck_portfolio_items_added_by_role')),
    sa.CheckConstraint("caption_language is null or caption_language in ('ar','en')", name=op.f('ck_portfolio_items_caption_language')),
    sa.CheckConstraint("kind = 'note' or file_id is not null or status = 'hidden'", name=op.f('ck_portfolio_items_file')),
    sa.CheckConstraint("kind in ('photo','audio','video','document','note')", name=op.f('ck_portfolio_items_kind')),
    sa.CheckConstraint("area in ('learning','activity','sport','community_service','arts')", name=op.f('ck_portfolio_items_area')),
    sa.CheckConstraint("status in ('pending','published','hidden')", name=op.f('ck_portfolio_items_status')),
    sa.ForeignKeyConstraint(['added_by'], ['identity_users.id'], name=op.f('fk_portfolio_items_added_by_identity_users')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_portfolio_items_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_portfolio_items_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_portfolio_items_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portfolio_items')),
    sa.UniqueConstraint('pupil_id', 'client_key', name='uq_portfolio_items_key')
    )
    op.create_index(op.f('ix_portfolio_items_class_id'), 'portfolio_items', ['class_id'], unique=False)
    op.create_index(op.f('ix_portfolio_items_organisation_id'), 'portfolio_items', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_portfolio_items_pupil_id'), 'portfolio_items', ['pupil_id'], unique=False)
    op.create_table('portfolio_media_consents',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=8), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("action in ('give','withdraw')", name=op.f('ck_portfolio_media_consents_action')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_portfolio_media_consents_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_portfolio_media_consents_parent_id_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_portfolio_media_consents_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portfolio_media_consents'))
    )
    op.create_index(op.f('ix_portfolio_media_consents_organisation_id'), 'portfolio_media_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_portfolio_media_consents_pupil_id'), 'portfolio_media_consents', ['pupil_id'], unique=False)
    op.create_table('comms_messages',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('thread_id', sa.Uuid(), nullable=False),
    sa.Column('sender_id', sa.Uuid(), nullable=False),
    sa.Column('sender_role', sa.String(length=6), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('voice_file_id', sa.Uuid(), nullable=True),
    sa.Column('translation', sa.Text(), nullable=True),
    sa.Column('translation_language', sa.String(length=2), nullable=True),
    sa.Column('translation_kind', sa.String(length=18), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('sent_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('deliver_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('concern_flag', sa.String(length=24), nullable=True),
    sa.Column('screen_version', sa.String(length=24), nullable=False),
    sa.CheckConstraint("sender_role in ('parent','staff')", name=op.f('ck_comms_messages_sender_role')),
    sa.CheckConstraint("translation_kind is null or translation_kind in ('sender_reviewed','reader_requested')", name=op.f('ck_comms_messages_translation_kind')),
    sa.CheckConstraint('char_length(body) <= 2000', name=op.f('ck_comms_messages_body_length')),
    sa.CheckConstraint('char_length(body) > 0 or voice_file_id is not null', name=op.f('ck_comms_messages_content')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_messages_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['sender_id'], ['identity_users.id'], name=op.f('fk_comms_messages_sender_id_identity_users')),
    sa.ForeignKeyConstraint(['thread_id'], ['comms_threads.id'], name=op.f('fk_comms_messages_thread_id_comms_threads'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_messages')),
    sa.UniqueConstraint('thread_id', 'sender_id', 'client_key', name='uq_comms_messages_key')
    )
    op.create_index(op.f('ix_comms_messages_organisation_id'), 'comms_messages', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_messages_thread_id'), 'comms_messages', ['thread_id'], unique=False)
    op.create_table('comms_notice_receipts',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('notice_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['notice_id'], ['comms_notices.id'], name=op.f('fk_comms_notice_receipts_notice_id_comms_notices'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_notice_receipts_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['user_id'], ['identity_users.id'], name=op.f('fk_comms_notice_receipts_user_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_notice_receipts')),
    sa.UniqueConstraint('notice_id', 'user_id', name='uq_comms_notice_receipts')
    )
    op.create_index(op.f('ix_comms_notice_receipts_notice_id'), 'comms_notice_receipts', ['notice_id'], unique=False)
    op.create_index(op.f('ix_comms_notice_receipts_organisation_id'), 'comms_notice_receipts', ['organisation_id'], unique=False)
    op.create_table('comms_thread_views',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('thread_id', sa.Uuid(), nullable=False),
    sa.Column('viewer_id', sa.Uuid(), nullable=False),
    sa.Column('viewed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_thread_views_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['thread_id'], ['comms_threads.id'], name=op.f('fk_comms_thread_views_thread_id_comms_threads'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['viewer_id'], ['identity_users.id'], name=op.f('fk_comms_thread_views_viewer_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_thread_views'))
    )
    op.create_index(op.f('ix_comms_thread_views_organisation_id'), 'comms_thread_views', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_thread_views_thread_id'), 'comms_thread_views', ['thread_id'], unique=False)
    op.create_table('comms_weekly_reads',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('message_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['message_id'], ['comms_weekly_messages.id'], name=op.f('fk_comms_weekly_reads_message_id_comms_weekly_messages'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_weekly_reads_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_comms_weekly_reads_parent_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_weekly_reads')),
    sa.UniqueConstraint('message_id', 'parent_id', name='uq_comms_weekly_reads')
    )
    op.create_index(op.f('ix_comms_weekly_reads_message_id'), 'comms_weekly_reads', ['message_id'], unique=False)
    op.create_index(op.f('ix_comms_weekly_reads_organisation_id'), 'comms_weekly_reads', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_weekly_reads_parent_id'), 'comms_weekly_reads', ['parent_id'], unique=False)
    op.create_table('portfolio_family_notes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('item_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('body', sa.String(length=300), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['item_id'], ['portfolio_items.id'], name=op.f('fk_portfolio_family_notes_item_id_portfolio_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_portfolio_family_notes_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_portfolio_family_notes_parent_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portfolio_family_notes')),
    sa.UniqueConstraint('parent_id', 'client_key', name='uq_portfolio_family_notes_key')
    )
    op.create_index(op.f('ix_portfolio_family_notes_item_id'), 'portfolio_family_notes', ['item_id'], unique=False)
    op.create_index(op.f('ix_portfolio_family_notes_organisation_id'), 'portfolio_family_notes', ['organisation_id'], unique=False)
    # anonymous surveys (rating criteria 4.2 and 4.4)
    op.create_table('comms_surveys',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('audience', sa.String(length=8), nullable=False),
    sa.Column('criterion', sa.String(length=8), nullable=False),
    sa.Column('item_set', sa.String(length=32), nullable=False),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("audience in ('pupils','parents')", name=op.f('ck_comms_surveys_audience')),
    sa.CheckConstraint('closes_at > opens_at', name=op.f('ck_comms_surveys_window')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_comms_surveys_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_surveys_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_surveys')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_comms_surveys_key')
    )
    op.create_index(op.f('ix_comms_surveys_organisation_id'), 'comms_surveys', ['organisation_id'], unique=False)
    op.create_table('comms_survey_completions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('survey_id', sa.Uuid(), nullable=False),
    sa.Column('respondent_id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['respondent_id'], ['identity_users.id'], name=op.f('fk_comms_survey_completions_respondent_id_identity_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['survey_id'], ['comms_surveys.id'], name=op.f('fk_comms_survey_completions_survey_id_comms_surveys'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_survey_completions')),
    sa.UniqueConstraint('survey_id', 'respondent_id', name='uq_comms_survey_completions')
    )
    op.create_index(op.f('ix_comms_survey_completions_respondent_id'), 'comms_survey_completions', ['respondent_id'], unique=False)
    op.create_index(op.f('ix_comms_survey_completions_survey_id'), 'comms_survey_completions', ['survey_id'], unique=False)
    op.create_table('comms_survey_consents',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('parent_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=8), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("action in ('give','withdraw')", name=op.f('ck_comms_survey_consents_action')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_comms_survey_consents_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['parent_id'], ['identity_users.id'], name=op.f('fk_comms_survey_consents_parent_id_identity_users')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_comms_survey_consents_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_survey_consents'))
    )
    op.create_index(op.f('ix_comms_survey_consents_organisation_id'), 'comms_survey_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_comms_survey_consents_pupil_id'), 'comms_survey_consents', ['pupil_id'], unique=False)
    op.create_table('comms_survey_tallies',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('survey_id', sa.Uuid(), nullable=False),
    sa.Column('item', sa.String(length=16), nullable=False),
    sa.Column('value', sa.SmallInteger(), nullable=False),
    sa.Column('count', sa.Integer(), nullable=False),
    sa.CheckConstraint('count >= 0', name=op.f('ck_comms_survey_tallies_count')),
    sa.CheckConstraint('value between 1 and 4', name=op.f('ck_comms_survey_tallies_value')),
    sa.ForeignKeyConstraint(['survey_id'], ['comms_surveys.id'], name=op.f('fk_comms_survey_tallies_survey_id_comms_surveys'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comms_survey_tallies')),
    sa.UniqueConstraint('survey_id', 'item', 'value', name='uq_comms_survey_tallies')
    )
    op.create_index(op.f('ix_comms_survey_tallies_survey_id'), 'comms_survey_tallies', ['survey_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_comms_survey_tallies_survey_id'), table_name='comms_survey_tallies')
    op.drop_table('comms_survey_tallies')
    op.drop_index(op.f('ix_comms_survey_consents_pupil_id'), table_name='comms_survey_consents')
    op.drop_index(op.f('ix_comms_survey_consents_organisation_id'), table_name='comms_survey_consents')
    op.drop_table('comms_survey_consents')
    op.drop_index(op.f('ix_comms_survey_completions_survey_id'), table_name='comms_survey_completions')
    op.drop_index(op.f('ix_comms_survey_completions_respondent_id'), table_name='comms_survey_completions')
    op.drop_table('comms_survey_completions')
    op.drop_index(op.f('ix_comms_surveys_organisation_id'), table_name='comms_surveys')
    op.drop_table('comms_surveys')
    op.drop_index(op.f('ix_portfolio_family_notes_organisation_id'), table_name='portfolio_family_notes')
    op.drop_index(op.f('ix_portfolio_family_notes_item_id'), table_name='portfolio_family_notes')
    op.drop_table('portfolio_family_notes')
    op.drop_index(op.f('ix_comms_weekly_reads_parent_id'), table_name='comms_weekly_reads')
    op.drop_index(op.f('ix_comms_weekly_reads_organisation_id'), table_name='comms_weekly_reads')
    op.drop_index(op.f('ix_comms_weekly_reads_message_id'), table_name='comms_weekly_reads')
    op.drop_table('comms_weekly_reads')
    op.drop_index(op.f('ix_comms_thread_views_thread_id'), table_name='comms_thread_views')
    op.drop_index(op.f('ix_comms_thread_views_organisation_id'), table_name='comms_thread_views')
    op.drop_table('comms_thread_views')
    op.drop_index(op.f('ix_comms_notice_receipts_organisation_id'), table_name='comms_notice_receipts')
    op.drop_index(op.f('ix_comms_notice_receipts_notice_id'), table_name='comms_notice_receipts')
    op.drop_table('comms_notice_receipts')
    op.drop_index(op.f('ix_comms_messages_thread_id'), table_name='comms_messages')
    op.drop_index(op.f('ix_comms_messages_organisation_id'), table_name='comms_messages')
    op.drop_table('comms_messages')
    op.drop_index(op.f('ix_portfolio_media_consents_pupil_id'), table_name='portfolio_media_consents')
    op.drop_index(op.f('ix_portfolio_media_consents_organisation_id'), table_name='portfolio_media_consents')
    op.drop_table('portfolio_media_consents')
    op.drop_index(op.f('ix_portfolio_items_pupil_id'), table_name='portfolio_items')
    op.drop_index(op.f('ix_portfolio_items_organisation_id'), table_name='portfolio_items')
    op.drop_index(op.f('ix_portfolio_items_class_id'), table_name='portfolio_items')
    op.drop_table('portfolio_items')
    op.drop_index(op.f('ix_comms_weekly_messages_pupil_id'), table_name='comms_weekly_messages')
    op.drop_index(op.f('ix_comms_weekly_messages_organisation_id'), table_name='comms_weekly_messages')
    op.drop_index(op.f('ix_comms_weekly_messages_class_id'), table_name='comms_weekly_messages')
    op.drop_table('comms_weekly_messages')
    op.drop_index(op.f('ix_comms_threads_staff_id'), table_name='comms_threads')
    op.drop_index(op.f('ix_comms_threads_pupil_id'), table_name='comms_threads')
    op.drop_index(op.f('ix_comms_threads_parent_id'), table_name='comms_threads')
    op.drop_index(op.f('ix_comms_threads_organisation_id'), table_name='comms_threads')
    op.drop_table('comms_threads')
    op.drop_index(op.f('ix_comms_notifications_recipient_id'), table_name='comms_notifications')
    op.drop_index(op.f('ix_comms_notifications_organisation_id'), table_name='comms_notifications')
    op.drop_index('ix_comms_notifications_due', table_name='comms_notifications')
    op.drop_table('comms_notifications')
    op.drop_index(op.f('ix_comms_notices_organisation_id'), table_name='comms_notices')
    op.drop_index(op.f('ix_comms_notices_class_id'), table_name='comms_notices')
    op.drop_table('comms_notices')
    op.drop_index(op.f('ix_comms_digests_recipient_id'), table_name='comms_digests')
    op.drop_index(op.f('ix_comms_digests_organisation_id'), table_name='comms_digests')
    op.drop_table('comms_digests')
