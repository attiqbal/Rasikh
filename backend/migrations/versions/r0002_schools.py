"""rasikh WS3: schools, classes, pupils, memberships, calendars and policy setting storage

Authorities (nation, region or group), private schools with region, curriculum type, school type
and voucher status; memberships with scope; classes, rosters, expected names, join codes and join
requests; pupils (display name and grade only, signing in with a school-issued username) and an
append-only record of parental consent for real pupils; parent links; semester or term calendars at nation, region or school level; policy setting values,
locks and ranges, and an append-only audit of every change.

Revision ID: r0002
Revises: r0005 (WS1's account language). If r0005 is not on main when this lands, chain on the
latest Rasikh revision instead: fix only this line (docs/architecture/RASIKH_MIGRATIONS.md).
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0002'
down_revision = 'r0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('schools_authorities',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=False),
    sa.Column('kind', sa.String(length=8), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('name_ar', sa.String(length=120), nullable=True),
    sa.Column('parent_id', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('nation','region','group')", name=op.f('ck_schools_authorities_kind')),
    sa.CheckConstraint('(level = 1) = (parent_id is null)', name=op.f('ck_schools_authorities_parent')),
    sa.CheckConstraint('level in (1, 2)', name=op.f('ck_schools_authorities_level')),
    sa.ForeignKeyConstraint(['parent_id'], ['schools_authorities.id'], name=op.f('fk_schools_authorities_parent_id_schools_authorities')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_authorities'))
    )
    op.create_index(op.f('ix_schools_authorities_parent_id'), 'schools_authorities', ['parent_id'], unique=False)
    op.create_table('schools_calendars',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('scope_level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('structure', sa.String(length=16), nullable=False),
    sa.Column('locked', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("structure in ('two_semesters','three_terms','custom')", name=op.f('ck_schools_calendars_structure')),
    sa.CheckConstraint('scope_level between 1 and 3', name=op.f('ck_schools_calendars_scope_level')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_calendars')),
    sa.UniqueConstraint('scope_level', 'scope_id', 'academic_year', name=op.f('uq_schools_calendars_scope_level_scope_id_academic_year'))
    )
    op.create_table('schools_setting_audit',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('key', sa.String(length=80), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('old', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('new', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_setting_audit'))
    )
    op.create_index('ix_schools_setting_audit_scope', 'schools_setting_audit', ['key', 'level', 'scope_id', 'at'], unique=False)
    op.create_table('schools_setting_values',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('key', sa.String(length=80), nullable=False),
    sa.Column('level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('locked', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('minimum', sa.Integer(), nullable=True),
    sa.Column('maximum', sa.Integer(), nullable=True),
    sa.Column('choices', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('updated_by', sa.Uuid(), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('level between 1 and 4', name=op.f('ck_schools_setting_values_level')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_setting_values')),
    sa.UniqueConstraint('key', 'level', 'scope_id', name=op.f('uq_schools_setting_values_key_level_scope_id'))
    )
    op.create_index(op.f('ix_schools_setting_values_key'), 'schools_setting_values', ['key'], unique=False)
    op.create_table('schools_memberships',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('person_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('role', sa.String(length=16), nullable=False),
    sa.Column('scope_level', sa.SmallInteger(), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=False),
    sa.Column('granted_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("role in ('authority_admin','school_admin','school_leader','teacher','welfare_team','parent','pupil')", name=op.f('ck_schools_memberships_role')),
    sa.CheckConstraint('scope_level between 1 and 4', name=op.f('ck_schools_memberships_scope_level')),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_schools_memberships_person_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_memberships'))
    )
    op.create_index(op.f('ix_schools_memberships_organisation_id'), 'schools_memberships', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_schools_memberships_person_id'), 'schools_memberships', ['person_id'], unique=False)
    op.create_index(op.f('ix_schools_memberships_scope_id'), 'schools_memberships', ['scope_id'], unique=False)
    op.create_index('uq_schools_memberships_active', 'schools_memberships', ['person_id', 'role', 'scope_id'], unique=True, postgresql_where=sa.text('revoked_at is null'))
    op.create_table('schools_organisations',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=160), nullable=False),
    sa.Column('name_ar', sa.String(length=160), nullable=True),
    sa.Column('nation_id', sa.Uuid(), nullable=False),
    sa.Column('region_id', sa.Uuid(), nullable=True),
    sa.Column('curriculum_type', sa.String(length=16), nullable=False),
    sa.Column('school_type', sa.String(length=16), server_default='private', nullable=False),
    sa.Column('voucher', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('controller_name', sa.String(length=200), nullable=False),
    sa.Column('timezone', sa.String(length=40), server_default='Asia/Qatar', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("school_type in ('private')", name=op.f('ck_schools_organisations_school_type')),
    sa.ForeignKeyConstraint(['nation_id'], ['schools_authorities.id'], name=op.f('fk_schools_organisations_nation_id_schools_authorities')),
    sa.ForeignKeyConstraint(['region_id'], ['schools_authorities.id'], name=op.f('fk_schools_organisations_region_id_schools_authorities')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_organisations'))
    )
    op.create_index(op.f('ix_schools_organisations_nation_id'), 'schools_organisations', ['nation_id'], unique=False)
    op.create_index(op.f('ix_schools_organisations_region_id'), 'schools_organisations', ['region_id'], unique=False)
    op.create_table('schools_terms',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('calendar_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.SmallInteger(), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('name_ar', sa.String(length=60), nullable=True),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('ends_on', sa.Date(), nullable=False),
    sa.CheckConstraint('starts_on <= ends_on', name=op.f('ck_schools_terms_dates')),
    sa.ForeignKeyConstraint(['calendar_id'], ['schools_calendars.id'], name=op.f('fk_schools_terms_calendar_id_schools_calendars'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_terms')),
    sa.UniqueConstraint('calendar_id', 'seq', name=op.f('uq_schools_terms_calendar_id_seq'))
    )
    op.create_index(op.f('ix_schools_terms_calendar_id'), 'schools_terms', ['calendar_id'], unique=False)
    op.create_table('schools_classes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('grade between 0 and 12', name=op.f('ck_schools_classes_grade')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_schools_classes_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_classes'))
    )
    op.create_index(op.f('ix_schools_classes_organisation_id'), 'schools_classes', ['organisation_id'], unique=False)
    op.create_table('schools_pupils',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('username', sa.String(length=24), nullable=False),
    sa.Column('display_name', sa.String(length=60), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('generated', sa.Boolean(), nullable=False),
    sa.Column('consent_status', sa.String(length=10), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('left_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("consent_status in ('not_needed','pending','given','withdrawn')", name=op.f('ck_schools_pupils_consent_status')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_schools_pupils_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['user_id'], ['identity_users.id'], name=op.f('fk_schools_pupils_user_id_identity_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_pupils')),
    sa.UniqueConstraint('user_id', name=op.f('uq_schools_pupils_user_id')),
    sa.UniqueConstraint('username', name=op.f('uq_schools_pupils_username'))
    )
    op.create_index(op.f('ix_schools_pupils_organisation_id'), 'schools_pupils', ['organisation_id'], unique=False)
    op.create_table('schools_expected_pupils',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('match_name', sa.String(length=60), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('claimed_by', sa.Uuid(), nullable=True),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_schools_expected_pupils_class_id_schools_classes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_expected_pupils'))
    )
    op.create_index(op.f('ix_schools_expected_pupils_class_id'), 'schools_expected_pupils', ['class_id'], unique=False)
    op.create_index(op.f('ix_schools_expected_pupils_organisation_id'), 'schools_expected_pupils', ['organisation_id'], unique=False)
    op.create_table('schools_join_codes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('code_hash', sa.String(length=64), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_schools_join_codes_class_id_schools_classes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_join_codes')),
    sa.UniqueConstraint('code_hash', name=op.f('uq_schools_join_codes_code_hash'))
    )
    op.create_index(op.f('ix_schools_join_codes_class_id'), 'schools_join_codes', ['class_id'], unique=False)
    op.create_index(op.f('ix_schools_join_codes_organisation_id'), 'schools_join_codes', ['organisation_id'], unique=False)
    op.create_table('schools_parent_links',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('parent_user_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['parent_user_id'], ['identity_users.id'], name=op.f('fk_schools_parent_links_parent_user_id_identity_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_schools_parent_links_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_parent_links'))
    )
    op.create_index(op.f('ix_schools_parent_links_organisation_id'), 'schools_parent_links', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_schools_parent_links_parent_user_id'), 'schools_parent_links', ['parent_user_id'], unique=False)
    op.create_index(op.f('ix_schools_parent_links_pupil_id'), 'schools_parent_links', ['pupil_id'], unique=False)
    op.create_index('uq_schools_parent_links_active', 'schools_parent_links', ['parent_user_id', 'pupil_id'], unique=True, postgresql_where=sa.text('revoked_at is null'))
    op.create_table('schools_roster',
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('added_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_schools_roster_class_id_schools_classes'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_schools_roster_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('class_id', 'pupil_id', name=op.f('pk_schools_roster'))
    )
    op.create_index(op.f('ix_schools_roster_organisation_id'), 'schools_roster', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_schools_roster_pupil_id'), 'schools_roster', ['pupil_id'], unique=False)
    op.create_table('schools_join_requests',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('class_id', sa.Uuid(), nullable=False),
    sa.Column('code_id', sa.Uuid(), nullable=False),
    sa.Column('display_name', sa.String(length=60), nullable=False),
    sa.Column('ticket_hash', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=True),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("status in ('pending','approved','refused','collected')", name=op.f('ck_schools_join_requests_status')),
    sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'], name=op.f('fk_schools_join_requests_class_id_schools_classes'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['code_id'], ['schools_join_codes.id'], name=op.f('fk_schools_join_requests_code_id_schools_join_codes')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_schools_join_requests_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_join_requests')),
    sa.UniqueConstraint('ticket_hash', name=op.f('uq_schools_join_requests_ticket_hash'))
    )
    op.create_index(op.f('ix_schools_join_requests_class_id'), 'schools_join_requests', ['class_id'], unique=False)
    op.create_index(op.f('ix_schools_join_requests_organisation_id'), 'schools_join_requests', ['organisation_id'], unique=False)
    op.create_table('schools_pupil_consents',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('action', sa.String(length=10), nullable=False),
    sa.Column('method', sa.String(length=14), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('reference', sa.String(length=80), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("action in ('given','withdrawn')", name=op.f('ck_schools_pupil_consents_action')),
    sa.CheckConstraint("method in ('parent_in_app','school_form')", name=op.f('ck_schools_pupil_consents_method')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schools_pupil_consents'))
    )
    op.create_index(op.f('ix_schools_pupil_consents_organisation_id'), 'schools_pupil_consents', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_schools_pupil_consents_pupil_id'), 'schools_pupil_consents', ['pupil_id'], unique=False)
    # Who changed which setting, and consent given or withdrawn, are never rewritten
    # (append_only_guard comes from 0001).
    for table in ('schools_setting_audit', 'schools_pupil_consents'):
        op.execute(f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE "  # noqa: S608
                   f"ON {table} FOR EACH ROW EXECUTE FUNCTION append_only_guard()")


def downgrade() -> None:
    for table in ('schools_setting_audit', 'schools_pupil_consents'):
        op.execute(f"DROP TRIGGER {table}_append_only ON {table}")
    op.drop_table('schools_pupil_consents')
    op.drop_index(op.f('ix_schools_join_requests_organisation_id'), table_name='schools_join_requests')
    op.drop_index(op.f('ix_schools_join_requests_class_id'), table_name='schools_join_requests')
    op.drop_table('schools_join_requests')
    op.drop_index(op.f('ix_schools_roster_pupil_id'), table_name='schools_roster')
    op.drop_index(op.f('ix_schools_roster_organisation_id'), table_name='schools_roster')
    op.drop_table('schools_roster')
    op.drop_index('uq_schools_parent_links_active', table_name='schools_parent_links', postgresql_where=sa.text('revoked_at is null'))
    op.drop_index(op.f('ix_schools_parent_links_pupil_id'), table_name='schools_parent_links')
    op.drop_index(op.f('ix_schools_parent_links_parent_user_id'), table_name='schools_parent_links')
    op.drop_index(op.f('ix_schools_parent_links_organisation_id'), table_name='schools_parent_links')
    op.drop_table('schools_parent_links')
    op.drop_index(op.f('ix_schools_join_codes_organisation_id'), table_name='schools_join_codes')
    op.drop_index(op.f('ix_schools_join_codes_class_id'), table_name='schools_join_codes')
    op.drop_table('schools_join_codes')
    op.drop_index(op.f('ix_schools_expected_pupils_organisation_id'), table_name='schools_expected_pupils')
    op.drop_index(op.f('ix_schools_expected_pupils_class_id'), table_name='schools_expected_pupils')
    op.drop_table('schools_expected_pupils')
    op.drop_index(op.f('ix_schools_pupils_organisation_id'), table_name='schools_pupils')
    op.drop_table('schools_pupils')
    op.drop_index(op.f('ix_schools_classes_organisation_id'), table_name='schools_classes')
    op.drop_table('schools_classes')
    op.drop_index(op.f('ix_schools_terms_calendar_id'), table_name='schools_terms')
    op.drop_table('schools_terms')
    op.drop_index(op.f('ix_schools_organisations_region_id'), table_name='schools_organisations')
    op.drop_index(op.f('ix_schools_organisations_nation_id'), table_name='schools_organisations')
    op.drop_table('schools_organisations')
    op.drop_index('uq_schools_memberships_active', table_name='schools_memberships', postgresql_where=sa.text('revoked_at is null'))
    op.drop_index(op.f('ix_schools_memberships_scope_id'), table_name='schools_memberships')
    op.drop_index(op.f('ix_schools_memberships_person_id'), table_name='schools_memberships')
    op.drop_index(op.f('ix_schools_memberships_organisation_id'), table_name='schools_memberships')
    op.drop_table('schools_memberships')
    op.drop_index(op.f('ix_schools_setting_values_key'), table_name='schools_setting_values')
    op.drop_table('schools_setting_values')
    op.drop_index('ix_schools_setting_audit_scope', table_name='schools_setting_audit')
    op.drop_table('schools_setting_audit')
    op.drop_table('schools_calendars')
    op.drop_index(op.f('ix_schools_authorities_parent_id'), table_name='schools_authorities')
    op.drop_table('schools_authorities')
