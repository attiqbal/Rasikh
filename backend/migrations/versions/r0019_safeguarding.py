"""safeguarding (B6, Rasikh 2031): the welfare concern queue. Concerns and flags, the pupils
they are about (with the name at the time), the case chronology, escalations, need-to-know
access grants, the access log, and individual educational plans with their event history.

The chronology, escalations, access log and plan events are never edited (no_update_guard from
0001); rows are deleted only with their case by the retention purge.

Revision ID: r0019
Revises: r0013
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0019'
down_revision = 'r0013'
branch_labels = None
depends_on = None

NO_UPDATE = ('safeguarding_actions', 'safeguarding_escalations', 'safeguarding_access_log',
             'safeguarding_plan_events')


def upgrade() -> None:
    op.create_table('safeguarding_concerns',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('source', sa.String(length=12), nullable=False),
    sa.Column('category', sa.String(length=24), nullable=False),
    sa.Column('urgency', sa.String(length=10), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='new', nullable=False),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('excerpt_kind', sa.String(length=40), nullable=True),
    sa.Column('excerpt_id', sa.Uuid(), nullable=True),
    sa.Column('raised_by', sa.Uuid(), nullable=True),
    sa.Column('raised_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('triage_due_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('triaged_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('assigned_to', sa.Uuid(), nullable=True),
    sa.Column('outcome', sa.String(length=20), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('retain_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('method_version', sa.String(length=24), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(status = 'closed') = (closed_at is not null)", name=op.f('ck_safeguarding_concerns_closed_has_time')),
    sa.CheckConstraint("(status = 'closed') = (outcome is not null)", name=op.f('ck_safeguarding_concerns_closed_has_outcome')),
    sa.CheckConstraint("category in ('self_harm','abuse','bullying','distress','inappropriate_contact','attendance','other','behaviour')", name=op.f('ck_safeguarding_concerns_category')),
    sa.CheckConstraint("outcome is null or outcome in ('no_further_action','support_in_school','monitoring','referred_external','noted','flag_not_a_concern')", name=op.f('ck_safeguarding_concerns_outcome')),
    sa.CheckConstraint("source <> 'teacher' or raised_by is not null", name=op.f('ck_safeguarding_concerns_teacher_named')),
    sa.CheckConstraint("source in ('teacher','message','ai_tutor','ai_draft','pupil','system')", name=op.f('ck_safeguarding_concerns_source')),
    sa.CheckConstraint("status in ('new','triaged','in_progress','escalated','closed')", name=op.f('ck_safeguarding_concerns_status')),
    sa.CheckConstraint("urgency in ('routine','urgent','immediate')", name=op.f('ck_safeguarding_concerns_urgency')),
    sa.CheckConstraint('(excerpt_kind is null) = (excerpt_id is null)', name=op.f('ck_safeguarding_concerns_excerpt_pair')),
    sa.ForeignKeyConstraint(['assigned_to'], ['identity_users.id'], name=op.f('fk_safeguarding_concerns_assigned_to_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_concerns_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['raised_by'], ['identity_users.id'], name=op.f('fk_safeguarding_concerns_raised_by_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_concerns')),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f('uq_safeguarding_concerns_organisation_id_client_key'))
    )
    op.create_index(op.f('ix_safeguarding_concerns_organisation_id'), 'safeguarding_concerns', ['organisation_id'], unique=False)
    op.create_index('ix_safeguarding_concerns_queue', 'safeguarding_concerns', ['organisation_id', 'status', 'triage_due_at'], unique=False)
    op.create_index('uq_safeguarding_concerns_excerpt', 'safeguarding_concerns', ['organisation_id', 'source', 'excerpt_kind', 'excerpt_id'], unique=True, postgresql_where=sa.text('excerpt_id is not null'))
    op.create_table('safeguarding_access_grants',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('concern_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('person_id', sa.Uuid(), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=False),
    sa.Column('granted_by', sa.Uuid(), nullable=False),
    sa.Column('granted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('expires_at > granted_at', name=op.f('ck_safeguarding_access_grants_expires_after_grant')),
    sa.ForeignKeyConstraint(['concern_id'], ['safeguarding_concerns.id'], name=op.f('fk_safeguarding_access_grants_concern_id_safeguarding_concerns'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['granted_by'], ['identity_users.id'], name=op.f('fk_safeguarding_access_grants_granted_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_access_grants_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_safeguarding_access_grants_person_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_access_grants'))
    )
    op.create_index(op.f('ix_safeguarding_access_grants_concern_id'), 'safeguarding_access_grants', ['concern_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_access_grants_organisation_id'), 'safeguarding_access_grants', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_access_grants_person_id'), 'safeguarding_access_grants', ['person_id'], unique=False)
    op.create_table('safeguarding_access_log',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('concern_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('person_id', sa.Uuid(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('why', sa.String(length=16), nullable=False),
    sa.ForeignKeyConstraint(['concern_id'], ['safeguarding_concerns.id'], name=op.f('fk_safeguarding_access_log_concern_id_safeguarding_concerns'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_access_log_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['person_id'], ['identity_users.id'], name=op.f('fk_safeguarding_access_log_person_id_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_access_log'))
    )
    op.create_index(op.f('ix_safeguarding_access_log_concern_id'), 'safeguarding_access_log', ['concern_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_access_log_organisation_id'), 'safeguarding_access_log', ['organisation_id'], unique=False)
    op.create_table('safeguarding_actions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('concern_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('actor_id', sa.Uuid(), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('raised','triage','assign','note','escalate','access_grant','access_revoke','close','reopen')", name=op.f('ck_safeguarding_actions_kind')),
    sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'], name=op.f('fk_safeguarding_actions_actor_id_identity_users')),
    sa.ForeignKeyConstraint(['concern_id'], ['safeguarding_concerns.id'], name=op.f('fk_safeguarding_actions_concern_id_safeguarding_concerns'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_actions_organisation_id_schools_organisations')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_actions')),
    sa.UniqueConstraint('seq', name=op.f('uq_safeguarding_actions_seq'))
    )
    op.create_index(op.f('ix_safeguarding_actions_concern_id'), 'safeguarding_actions', ['concern_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_actions_organisation_id'), 'safeguarding_actions', ['organisation_id'], unique=False)
    op.create_index('uq_safeguarding_actions_client_key', 'safeguarding_actions', ['concern_id', 'client_key'], unique=True, postgresql_where=sa.text('client_key is not null'))
    op.create_table('safeguarding_escalations',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('concern_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('escalated_to', sa.String(length=16), nullable=False),
    sa.Column('to_person', sa.Uuid(), nullable=True),
    sa.Column('agency', sa.String(length=120), nullable=True),
    sa.Column('reference', sa.String(length=80), nullable=True),
    sa.Column('escalated_by', sa.Uuid(), nullable=False),
    sa.Column('escalated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("escalated_to <> 'external_agency' or agency is not null", name=op.f('ck_safeguarding_escalations_agency_named')),
    sa.CheckConstraint("escalated_to in ('welfare_lead','school_leader','external_agency')", name=op.f('ck_safeguarding_escalations_escalated_to')),
    sa.ForeignKeyConstraint(['concern_id'], ['safeguarding_concerns.id'], name=op.f('fk_safeguarding_escalations_concern_id_safeguarding_concerns'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['escalated_by'], ['identity_users.id'], name=op.f('fk_safeguarding_escalations_escalated_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_escalations_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['to_person'], ['identity_users.id'], name=op.f('fk_safeguarding_escalations_to_person_identity_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_escalations'))
    )
    op.create_index(op.f('ix_safeguarding_escalations_concern_id'), 'safeguarding_escalations', ['concern_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_escalations_organisation_id'), 'safeguarding_escalations', ['organisation_id'], unique=False)
    op.create_table('safeguarding_individual_plans',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=False),
    sa.Column('support_plan_id', sa.Uuid(), nullable=True),
    sa.Column('format_key', sa.String(length=40), nullable=False),
    sa.Column('voucher', sa.Boolean(), nullable=False),
    sa.Column('need_area', sa.String(length=20), nullable=False),
    sa.Column('sections', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='draft', nullable=False),
    sa.Column('version', sa.SmallInteger(), server_default='1', nullable=False),
    sa.Column('review_on', sa.Date(), nullable=True),
    sa.Column('decision_reference', sa.String(length=80), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("need_area in ('learning','communication','sensory','physical','social_emotional','other')", name=op.f('ck_safeguarding_individual_plans_need_area')),
    sa.CheckConstraint("status in ('draft','ready','submitted','approved','returned','ended')", name=op.f('ck_safeguarding_individual_plans_status')),
    sa.CheckConstraint("voucher or status not in ('submitted','returned')", name=op.f('ck_safeguarding_individual_plans_ministry_steps_for_voucher_only')),
    sa.CheckConstraint('version >= 1', name=op.f('ck_safeguarding_individual_plans_version')),
    sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'], name=op.f('fk_safeguarding_individual_plans_created_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_individual_plans_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_safeguarding_individual_plans_pupil_id_schools_pupils')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_individual_plans')),
    sa.UniqueConstraint('organisation_id', 'client_key', name=op.f('uq_safeguarding_individual_plans_organisation_id_client_key'))
    )
    op.create_index(op.f('ix_safeguarding_individual_plans_organisation_id'), 'safeguarding_individual_plans', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_individual_plans_pupil_id'), 'safeguarding_individual_plans', ['pupil_id'], unique=False)
    op.create_table('safeguarding_subjects',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('concern_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=True),
    sa.Column('name_at_raise', sa.String(length=60), nullable=False),
    sa.ForeignKeyConstraint(['concern_id'], ['safeguarding_concerns.id'], name=op.f('fk_safeguarding_subjects_concern_id_safeguarding_concerns'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_subjects_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_safeguarding_subjects_pupil_id_schools_pupils'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_subjects')),
    sa.UniqueConstraint('concern_id', 'pupil_id', name=op.f('uq_safeguarding_subjects_concern_id_pupil_id'))
    )
    op.create_index(op.f('ix_safeguarding_subjects_concern_id'), 'safeguarding_subjects', ['concern_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_subjects_organisation_id'), 'safeguarding_subjects', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_subjects_pupil_id'), 'safeguarding_subjects', ['pupil_id'], unique=False)
    op.create_table('safeguarding_plan_events',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('plan_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('version', sa.SmallInteger(), nullable=False),
    sa.Column('sections', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('actor_id', sa.Uuid(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('client_key', sa.String(length=64), nullable=True),
    sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'], name=op.f('fk_safeguarding_plan_events_actor_id_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_safeguarding_plan_events_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['plan_id'], ['safeguarding_individual_plans.id'], name=op.f('fk_safeguarding_plan_events_plan_id_safeguarding_individual_plans'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_safeguarding_plan_events')),
    sa.UniqueConstraint('seq', name=op.f('uq_safeguarding_plan_events_seq'))
    )
    op.create_index(op.f('ix_safeguarding_plan_events_organisation_id'), 'safeguarding_plan_events', ['organisation_id'], unique=False)
    op.create_index(op.f('ix_safeguarding_plan_events_plan_id'), 'safeguarding_plan_events', ['plan_id'], unique=False)
    op.create_index('uq_safeguarding_plan_events_client_key', 'safeguarding_plan_events', ['plan_id', 'client_key'], unique=True, postgresql_where=sa.text('client_key is not null'))
    for table in NO_UPDATE:
        op.execute(f"CREATE TRIGGER {table}_no_update BEFORE UPDATE "  # noqa: S608
                   f"ON {table} FOR EACH ROW EXECUTE FUNCTION no_update_guard()")


def downgrade() -> None:
    for table in NO_UPDATE:
        op.execute(f"DROP TRIGGER {table}_no_update ON {table}")
    op.drop_index('uq_safeguarding_plan_events_client_key', table_name='safeguarding_plan_events', postgresql_where=sa.text('client_key is not null'))
    op.drop_index(op.f('ix_safeguarding_plan_events_plan_id'), table_name='safeguarding_plan_events')
    op.drop_index(op.f('ix_safeguarding_plan_events_organisation_id'), table_name='safeguarding_plan_events')
    op.drop_table('safeguarding_plan_events')
    op.drop_index(op.f('ix_safeguarding_subjects_pupil_id'), table_name='safeguarding_subjects')
    op.drop_index(op.f('ix_safeguarding_subjects_organisation_id'), table_name='safeguarding_subjects')
    op.drop_index(op.f('ix_safeguarding_subjects_concern_id'), table_name='safeguarding_subjects')
    op.drop_table('safeguarding_subjects')
    op.drop_index(op.f('ix_safeguarding_individual_plans_pupil_id'), table_name='safeguarding_individual_plans')
    op.drop_index(op.f('ix_safeguarding_individual_plans_organisation_id'), table_name='safeguarding_individual_plans')
    op.drop_table('safeguarding_individual_plans')
    op.drop_index(op.f('ix_safeguarding_escalations_organisation_id'), table_name='safeguarding_escalations')
    op.drop_index(op.f('ix_safeguarding_escalations_concern_id'), table_name='safeguarding_escalations')
    op.drop_table('safeguarding_escalations')
    op.drop_index('uq_safeguarding_actions_client_key', table_name='safeguarding_actions', postgresql_where=sa.text('client_key is not null'))
    op.drop_index(op.f('ix_safeguarding_actions_organisation_id'), table_name='safeguarding_actions')
    op.drop_index(op.f('ix_safeguarding_actions_concern_id'), table_name='safeguarding_actions')
    op.drop_table('safeguarding_actions')
    op.drop_index(op.f('ix_safeguarding_access_log_organisation_id'), table_name='safeguarding_access_log')
    op.drop_index(op.f('ix_safeguarding_access_log_concern_id'), table_name='safeguarding_access_log')
    op.drop_table('safeguarding_access_log')
    op.drop_index(op.f('ix_safeguarding_access_grants_person_id'), table_name='safeguarding_access_grants')
    op.drop_index(op.f('ix_safeguarding_access_grants_organisation_id'), table_name='safeguarding_access_grants')
    op.drop_index(op.f('ix_safeguarding_access_grants_concern_id'), table_name='safeguarding_access_grants')
    op.drop_table('safeguarding_access_grants')
    op.drop_index('uq_safeguarding_concerns_excerpt', table_name='safeguarding_concerns', postgresql_where=sa.text('excerpt_id is not null'))
    op.drop_index('ix_safeguarding_concerns_queue', table_name='safeguarding_concerns')
    op.drop_index(op.f('ix_safeguarding_concerns_organisation_id'), table_name='safeguarding_concerns')
    op.drop_table('safeguarding_concerns')
