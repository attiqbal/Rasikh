"""B2 lessons and library (Rasikh 2031): lessons (Rosenshine or free template, versions,
publish state, attached resources pinned at publish, cross-cutting tags), class plans, the
resource library (folders, resources with search-v1 vectors, immutable versions with B0 file
ids), and pupils' compulsory-subject exemptions (no reason stored).

Standard tags live in B0's shared tag table (r0013), so this migration has no tag tables.
When merging rasikh-2031, change only `down_revision` to the current head.

Revision ID: r0015
Revises: r0013
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0015'
down_revision = 'r0013'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('lessons_lessons',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('owner_id', sa.Uuid(), nullable=True),
    sa.Column('copied_from_version_id', sa.Uuid(), nullable=True),
    sa.Column('latest_version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('published_version', sa.Integer(), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("subject ~ '^[a-z_]{2,24}$'", name=op.f('ck_lessons_lessons_subject')),
    sa.CheckConstraint('grade between 0 and 12', name=op.f('ck_lessons_lessons_grade')),
    sa.CheckConstraint('published_version is null or published_version <= latest_version', name=op.f('ck_lessons_lessons_published')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_lessons_lessons_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['owner_id'], ['identity_users.id'], name=op.f('fk_lessons_lessons_owner_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons_lessons')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_lessons_lessons_key')
    )
    op.create_index(op.f('ix_lessons_lessons_organisation_id'), 'lessons_lessons', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_lessons_lessons_owner_id'), 'lessons_lessons', ['owner_id'], unique=False)
    op.create_table('exemptions_subject_exemptions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('ministry_reference', sa.String(length=64), nullable=True),
    sa.Column('decided_on', sa.Date(), nullable=True),
    sa.Column('document_file_id', sa.Uuid(), nullable=True),
    sa.Column('status', sa.String(length=9), server_default='granted', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('recorded_by', sa.Uuid(), nullable=True),
    sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('withdrawn_by', sa.Uuid(), nullable=True),
    sa.Column('withdrawn_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("(status = 'withdrawn') = (withdrawn_at is not null)", name=op.f('ck_exemptions_subject_exemptions_withdrawn')),
    sa.CheckConstraint("academic_year ~ '^[0-9]{4}-[0-9]{4}$'", name=op.f('ck_exemptions_subject_exemptions_academic_year')),
    sa.CheckConstraint("status in ('granted','withdrawn')", name=op.f('ck_exemptions_subject_exemptions_status')),
    sa.CheckConstraint("subject in ('arabic', 'islamic', 'qatar_history')", name=op.f('ck_exemptions_subject_exemptions_subject')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_exemptions_subject_exemptions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_exemptions_subject_exemptions_pupil_id_schools_pupils')),
    sa.ForeignKeyConstraint(['recorded_by'], ['identity_users.id'], name=op.f('fk_exemptions_subject_exemptions_recorded_by_identity_users')),
    sa.ForeignKeyConstraint(['withdrawn_by'], ['identity_users.id'], name=op.f('fk_exemptions_subject_exemptions_withdrawn_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_exemptions_subject_exemptions')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_exemptions_key')
    )
    op.create_index(op.f('ix_exemptions_subject_exemptions_organisation_id'), 'exemptions_subject_exemptions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_exemptions_subject_exemptions_pupil_id'), 'exemptions_subject_exemptions', ['pupil_id'], unique=False)
    op.create_index('uq_exemptions_active', 'exemptions_subject_exemptions', ['pupil_id', 'subject', 'academic_year'], unique=True, postgresql_where=sa.text("status = 'granted'"))
    op.create_table('lessons_versions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('lesson_id', sa.Uuid(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=9), server_default='draft', nullable=False),
    sa.Column('template', sa.String(length=16), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('language', sa.String(length=4), nullable=False),
    sa.Column('duration_minutes', sa.SmallInteger(), nullable=True),
    sa.Column('sections', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('cross_tags', postgresql.ARRAY(sa.String(length=32)), server_default='{}', nullable=False),
    sa.Column('drafted_by', sa.String(length=8), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('published_by', sa.Uuid(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("(status = 'published') = (published_at is not null)", name=op.f('ck_lessons_versions_published')),
    sa.CheckConstraint("drafted_by is null or drafted_by in ('starter','ai','copy')", name=op.f('ck_lessons_versions_drafted_by')),
    sa.CheckConstraint("language in ('ar','en','both')", name=op.f('ck_lessons_versions_language')),
    sa.CheckConstraint("status in ('draft','published')", name=op.f('ck_lessons_versions_status')),
    sa.CheckConstraint("template in ('rosenshine-v1', 'free-v1')", name=op.f('ck_lessons_versions_template')),
    sa.CheckConstraint('char_length(title) between 1 and 200', name=op.f('ck_lessons_versions_title_length')),
    sa.CheckConstraint('duration_minutes is null or duration_minutes between 5 and 240', name=op.f('ck_lessons_versions_duration')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_lessons_versions_created_by_identity_users')),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons_lessons.id'], name=op.f('fk_lessons_versions_lesson_id_lessons_lessons')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_lessons_versions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['published_by'], ['identity_users.id'], name=op.f('fk_lessons_versions_published_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons_versions')),
    sa.UniqueConstraint('lesson_id', 'number', name='uq_lessons_versions_number')
    )
    op.create_index(op.f('ix_lessons_versions_lesson_id'), 'lessons_versions', ['lesson_id'], unique=False)
    op.create_index(op.f('ix_lessons_versions_organisation_id'), 'lessons_versions', ['organisation_id'], unique=False)
    op.create_index('uq_lessons_versions_one_draft', 'lessons_versions', ['lesson_id'], unique=True, postgresql_where=sa.text("status = 'draft'"))
    op.create_table('library_folders',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('scope', sa.String(length=8), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=True),
    sa.Column('owner_id', sa.Uuid(), nullable=True),
    sa.Column('parent_id', sa.Uuid(), nullable=True),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("(scope = 'school' and class_id is null and owner_id is null) or (scope = 'class' and class_id is not null and owner_id is null) or (scope = 'personal' and class_id is null)", name=op.f('ck_library_folders_shape')),
    sa.CheckConstraint("scope in ('school', 'class', 'personal')", name=op.f('ck_library_folders_scope')),
    sa.CheckConstraint('char_length(name) between 1 and 120', name=op.f('ck_library_folders_name_length')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_library_folders_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_library_folders_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_library_folders_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['owner_id'], ['identity_users.id'], name=op.f('fk_library_folders_owner_id_identity_users')),
    sa.ForeignKeyConstraint(['parent_id'], ['library_folders.id'], name=op.f('fk_library_folders_parent_id_library_folders')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_library_folders')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_library_folders_key')
    )
    op.create_index(op.f('ix_library_folders_class_id'), 'library_folders', ['class_id'], unique=False)
    op.create_index(op.f('ix_library_folders_organisation_id'), 'library_folders', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_library_folders_owner_id'), 'library_folders', ['owner_id'], unique=False)
    op.create_table('lessons_class_plans',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('lesson_id', sa.Uuid(), nullable=False),
    sa.Column('version_id', sa.Uuid(), nullable=False),
    sa.Column('planned_for', sa.Date(), nullable=False),
    sa.Column('slot_ref', sa.Uuid(), nullable=True),
    sa.Column('status', sa.String(length=8), server_default='planned', nullable=False),
    sa.Column('released_to_pupils', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('taught_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("(status = 'taught') = (taught_at is not null)", name=op.f('ck_lessons_class_plans_taught')),
    sa.CheckConstraint("status in ('planned','taught','skipped')", name=op.f('ck_lessons_class_plans_status')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_lessons_class_plans_class_id_schools_classes')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_lessons_class_plans_created_by_identity_users')),
    sa.ForeignKeyConstraint(['lesson_id'], ['lessons_lessons.id'], name=op.f('fk_lessons_class_plans_lesson_id_lessons_lessons')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_lessons_class_plans_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['version_id'], ['lessons_versions.id'], name=op.f('fk_lessons_class_plans_version_id_lessons_versions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons_class_plans')),
    sa.UniqueConstraint('class_id', 'client_key', name='uq_lessons_class_plans_key')
    )
    op.create_index(op.f('ix_lessons_class_plans_class_id'), 'lessons_class_plans', ['class_id'], unique=False)
    op.create_index(op.f('ix_lessons_class_plans_lesson_id'), 'lessons_class_plans', ['lesson_id'], unique=False)
    op.create_index(op.f('ix_lessons_class_plans_organisation_id'), 'lessons_class_plans', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_lessons_class_plans_planned_for'), 'lessons_class_plans', ['planned_for'], unique=False)
    op.create_table('library_resources',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('folder_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.String(length=8), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.String(length=2000), nullable=True),
    sa.Column('language', sa.String(length=4), nullable=False),
    sa.Column('subject', sa.String(length=24), nullable=True),
    sa.Column('grade_min', sa.SmallInteger(), nullable=True),
    sa.Column('grade_max', sa.SmallInteger(), nullable=True),
    sa.Column('cross_tags', postgresql.ARRAY(sa.String(length=32)), server_default='{}', nullable=False),
    sa.Column('pupil_visible', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('latest_version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('search_document', postgresql.TSVECTOR(), nullable=False),
    sa.Column('search_method', sa.String(length=16), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("kind in ('file', 'link', 'text')", name=op.f('ck_library_resources_kind')),
    sa.CheckConstraint("language in ('ar', 'en', 'both')", name=op.f('ck_library_resources_language')),
    sa.CheckConstraint('char_length(title) between 1 and 200', name=op.f('ck_library_resources_title_length')),
    sa.CheckConstraint('grade_max is null or grade_max between 0 and 12', name=op.f('ck_library_resources_grade_max')),
    sa.CheckConstraint('grade_min is null or grade_max is null or grade_min <= grade_max', name=op.f('ck_library_resources_grade_range')),
    sa.CheckConstraint('grade_min is null or grade_min between 0 and 12', name=op.f('ck_library_resources_grade_min')),
    sa.CheckConstraint('latest_version >= 1', name=op.f('ck_library_resources_latest_version')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_library_resources_created_by_identity_users')),
    sa.ForeignKeyConstraint(['folder_id'], ['library_folders.id'], name=op.f('fk_library_resources_folder_id_library_folders')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_library_resources_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_library_resources')),
    sa.UniqueConstraint('organisation_id', 'client_key', name='uq_library_resources_key')
    )
    op.create_index(op.f('ix_library_resources_folder_id'), 'library_resources', ['folder_id'], unique=False)
    op.create_index(op.f('ix_library_resources_organisation_id'), 'library_resources', ['organisation_id'], unique=False)
    op.create_index('ix_library_resources_search', 'library_resources', ['search_document'], unique=False, postgresql_using='gin')
    op.create_index('ix_library_resources_cross_tags', 'library_resources', ['cross_tags'], unique=False, postgresql_using='gin')
    op.create_table('lessons_version_resources',
    sa.Column('version_id', sa.Uuid(), nullable=False),
    sa.Column('resource_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('section_code', sa.String(length=32), nullable=False),
    sa.Column('position', sa.SmallInteger(), nullable=False),
    sa.Column('pinned_version', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_lessons_version_resources_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['resource_id'], ['library_resources.id'], name=op.f('fk_lessons_version_resources_resource_id_library_resources')),
    sa.ForeignKeyConstraint(['version_id'], ['lessons_versions.id'], name=op.f('fk_lessons_version_resources_version_id_lessons_versions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('version_id', 'resource_id', name=op.f('pk_lessons_version_resources'))
    )
    op.create_index(op.f('ix_lessons_version_resources_organisation_id'), 'lessons_version_resources', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_lessons_version_resources_resource_id'), 'lessons_version_resources', ['resource_id'], unique=False)
    op.create_table('library_resource_versions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('resource_id', sa.Uuid(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=True),
    sa.Column('file_name', sa.String(length=255), nullable=True),
    sa.Column('content_type', sa.String(length=127), nullable=True),
    sa.Column('size_bytes', sa.Integer(), nullable=True),
    sa.Column('sha256', sa.String(length=64), nullable=True),
    sa.Column('url', sa.String(length=2000), nullable=True),
    sa.Column('body', sa.Text(), nullable=True),
    sa.Column('note', sa.String(length=300), nullable=True),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("url is null or url ~ '^https://'", name=op.f('ck_library_resource_versions_https_url')),
    sa.CheckConstraint('(file_id is not null)::int + (url is not null)::int + (body is not null)::int = 1', name=op.f('ck_library_resource_versions_one_content')),
    sa.CheckConstraint('size_bytes is null or size_bytes >= 0', name=op.f('ck_library_resource_versions_size')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_library_resource_versions_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_library_resource_versions_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['resource_id'], ['library_resources.id'], name=op.f('fk_library_resource_versions_resource_id_library_resources')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_library_resource_versions')),
    sa.UniqueConstraint('resource_id', 'client_key', name='uq_library_resource_versions_key'),
    sa.UniqueConstraint('resource_id', 'number', name='uq_library_resource_versions_number')
    )
    op.create_index(op.f('ix_library_resource_versions_file_id'), 'library_resource_versions', ['file_id'], unique=False)
    op.create_index(op.f('ix_library_resource_versions_organisation_id'), 'library_resource_versions', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_library_resource_versions_resource_id'), 'library_resource_versions', ['resource_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_library_resource_versions_resource_id'), table_name='library_resource_versions')
    op.drop_index(op.f('ix_library_resource_versions_organisation_id'), table_name='library_resource_versions')
    op.drop_index(op.f('ix_library_resource_versions_file_id'), table_name='library_resource_versions')
    op.drop_table('library_resource_versions')
    op.drop_index(op.f('ix_lessons_version_resources_resource_id'), table_name='lessons_version_resources')
    op.drop_index(op.f('ix_lessons_version_resources_organisation_id'), table_name='lessons_version_resources')
    op.drop_table('lessons_version_resources')
    op.drop_index('ix_library_resources_cross_tags', table_name='library_resources')
    op.drop_index('ix_library_resources_search', table_name='library_resources')
    op.drop_index(op.f('ix_library_resources_organisation_id'), table_name='library_resources')
    op.drop_index(op.f('ix_library_resources_folder_id'), table_name='library_resources')
    op.drop_table('library_resources')
    op.drop_index(op.f('ix_lessons_class_plans_planned_for'), table_name='lessons_class_plans')
    op.drop_index(op.f('ix_lessons_class_plans_organisation_id'), table_name='lessons_class_plans')
    op.drop_index(op.f('ix_lessons_class_plans_lesson_id'), table_name='lessons_class_plans')
    op.drop_index(op.f('ix_lessons_class_plans_class_id'), table_name='lessons_class_plans')
    op.drop_table('lessons_class_plans')
    op.drop_index(op.f('ix_library_folders_owner_id'), table_name='library_folders')
    op.drop_index(op.f('ix_library_folders_organisation_id'), table_name='library_folders')
    op.drop_index(op.f('ix_library_folders_class_id'), table_name='library_folders')
    op.drop_table('library_folders')
    op.drop_index('uq_lessons_versions_one_draft', table_name='lessons_versions', postgresql_where=sa.text("status = 'draft'"))
    op.drop_index(op.f('ix_lessons_versions_organisation_id'), table_name='lessons_versions')
    op.drop_index(op.f('ix_lessons_versions_lesson_id'), table_name='lessons_versions')
    op.drop_table('lessons_versions')
    op.drop_index('uq_exemptions_active', table_name='exemptions_subject_exemptions', postgresql_where=sa.text("status = 'granted'"))
    op.drop_index(op.f('ix_exemptions_subject_exemptions_pupil_id'), table_name='exemptions_subject_exemptions')
    op.drop_index(op.f('ix_exemptions_subject_exemptions_organisation_id'), table_name='exemptions_subject_exemptions')
    op.drop_table('exemptions_subject_exemptions')
    op.drop_index(op.f('ix_lessons_lessons_owner_id'), table_name='lessons_lessons')
    op.drop_index(op.f('ix_lessons_lessons_organisation_id'), table_name='lessons_lessons')
    op.drop_table('lessons_lessons')
