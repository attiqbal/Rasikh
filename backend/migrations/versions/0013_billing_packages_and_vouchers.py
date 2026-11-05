"""billing: packages, voucher codes, codes used and grants

Seeds the packages from docs/product/PRICING.md (approved by Atif 2026-11-05, without the founding
offer). The owner edits them in Admin afterwards.

Revision ID: 0013
Revises: 0012
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None

JSON = postgresql.JSONB(astext_type=sa.Text())


def _now() -> sa.TextClause:
    return sa.text('now()')


PACKAGES = [
    # id, kind, name, label, summary, price_cents, access_days, features, bullets, highlight,
    # active, sort
    ('free', 'free', 'Free starter', 'Try it', 'No card needed', 0, None, [],
     ['Every practice question, with explanations', 'All lessons and videos',
      'Skill map, flashcards and the trap guide', 'Starting check and full mock exams',
      'Built-in tutor'], False, True, 0),
    ('sprint', 'plan', 'Sprint', '30-day crash course', 'For a test about a month away', 3900, 45,
     ['study_plan:sprint'],
     ['A day-by-day plan to your test date', '4 full mocks at the right moments',
      'Catch-up list when you miss a day', '45 days of access'], False, True, 1),
    ('prep', 'plan', 'Prep', 'Most popular', 'The 3-month course', 9900, 120,
     ['study_plan:prep'],
     ['A day-by-day plan to your test date', '5 full mocks at the right moments',
      'Every skill taught, practised and re-tested', 'Catch-up list when you miss a day',
      '4 months of access'], True, True, 2),
    ('mastery', 'plan', 'Mastery', 'Best value', 'The 6-month course', 15900, 240,
     ['study_plan:mastery'],
     ['A day-by-day plan to your test date', '7 full mocks at the right moments',
      'Every skill built from the ground up', 'Catch-up list when you miss a day',
      '8 months of access'], False, True, 3),
    ('ai_month', 'addon', 'AI tutor, 1 month', '', 'Up to 300 AI replies a month', 900, 30,
     ['ai_tutor'], ['Never renews by itself'], False, True, 10),
    ('ai_sprint', 'addon', 'AI tutor with Sprint', '', 'For the whole Sprint plan', 1200, 45,
     ['ai_tutor'], ['Up to 300 AI replies a month'], False, True, 11),
    ('ai_prep', 'addon', 'AI tutor with Prep', '', 'For the whole Prep plan', 2900, 120,
     ['ai_tutor'], ['Up to 300 AI replies a month'], False, True, 12),
    ('ai_mastery', 'addon', 'AI tutor with Mastery', '', 'For the whole Mastery plan', 4900, 240,
     ['ai_tutor'], ['Up to 300 AI replies a month'], False, True, 13),
    ('mock_pack', 'addon', 'Extra mock pack', '', '3 more full mocks with guided reviews', 1200,
     180, ['extra_mocks'], ['6 months to use them'], False, False, 14),
    ('calc_month', 'addon', 'Graphing calculator, 1 month', '', 'Desmos in Math modules', 300, 30,
     ['graphing_calculator'], ['The built-in calculator stays free'], False, False, 15),
]


def upgrade() -> None:
    packages = op.create_table(
        'billing_packages',
        sa.Column('id', sa.String(length=40), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('name', sa.String(length=60), nullable=False),
        sa.Column('label', sa.String(length=40), server_default='', nullable=False),
        sa.Column('summary', sa.String(length=200), server_default='', nullable=False),
        sa.Column('price_cents', sa.Integer(), server_default='0', nullable=False),
        sa.Column('access_days', sa.Integer(), nullable=True),
        sa.Column('features', JSON, server_default='[]', nullable=False),
        sa.Column('bullets', JSON, server_default='[]', nullable=False),
        sa.Column('highlight', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('sort', sa.Integer(), server_default='0', nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=_now(),
                  nullable=False),
        sa.CheckConstraint("kind in ('free','plan','addon')", name=op.f('ck_billing_packages_kind')),
        sa.CheckConstraint('price_cents >= 0', name=op.f('ck_billing_packages_price')),
        sa.CheckConstraint('access_days is null or access_days > 0',
                           name=op.f('ck_billing_packages_access_days')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_packages')),
    )
    op.create_table(
        'billing_vouchers',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('code', sa.String(length=32), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('value', sa.Integer(), nullable=False),
        sa.Column('package_ids', JSON, server_default='[]', nullable=False),
        sa.Column('starts_on', sa.Date(), nullable=False),
        sa.Column('ends_on', sa.Date(), nullable=True),
        sa.Column('max_uses', sa.Integer(), server_default='0', nullable=False),
        sa.Column('uses', sa.Integer(), server_default='0', nullable=False),
        sa.Column('note', sa.String(length=120), server_default='', nullable=False),
        sa.Column('active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_by', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=_now(),
                  nullable=False),
        sa.CheckConstraint("kind in ('percent','amount')", name=op.f('ck_billing_vouchers_kind')),
        sa.CheckConstraint("value > 0 and (kind <> 'percent' or value <= 100)",
                           name=op.f('ck_billing_vouchers_value')),
        sa.CheckConstraint('max_uses >= 0 and uses >= 0', name=op.f('ck_billing_vouchers_uses')),
        sa.ForeignKeyConstraint(['created_by'], ['identity_users.id'],
                                name=op.f('fk_billing_vouchers_created_by_identity_users')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_vouchers')),
        sa.UniqueConstraint('code', name=op.f('uq_billing_vouchers_code')),
    )
    op.create_table(
        'billing_redemptions',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('voucher_id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('student_profile_id', sa.Uuid(), nullable=False),
        sa.Column('package_id', sa.String(length=40), nullable=False),
        sa.Column('price_cents', sa.Integer(), nullable=False),
        sa.Column('discount_cents', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=_now(),
                  nullable=False),
        sa.ForeignKeyConstraint(['voucher_id'], ['billing_vouchers.id'],
                                name=op.f('fk_billing_redemptions_voucher_id_billing_vouchers')),
        sa.ForeignKeyConstraint(['user_id'], ['identity_users.id'],
                                name=op.f('fk_billing_redemptions_user_id_identity_users')),
        sa.ForeignKeyConstraint(
            ['student_profile_id'], ['identity_student_profiles.id'],
            name=op.f('fk_billing_redemptions_student_profile_id_identity_student_profiles'),
            ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['package_id'], ['billing_packages.id'],
                                name=op.f('fk_billing_redemptions_package_id_billing_packages')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_redemptions')),
        sa.UniqueConstraint('voucher_id', 'student_profile_id',
                            name=op.f('uq_billing_redemptions_voucher_id_student_profile_id')),
    )
    op.create_index(op.f('ix_billing_redemptions_voucher_id'), 'billing_redemptions',
                    ['voucher_id'])
    op.create_index(op.f('ix_billing_redemptions_student_profile_id'), 'billing_redemptions',
                    ['student_profile_id'])
    op.create_table(
        'billing_grants',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('student_profile_id', sa.Uuid(), nullable=False),
        sa.Column('package_id', sa.String(length=40), nullable=False),
        sa.Column('package_name', sa.String(length=60), nullable=False),
        sa.Column('features', JSON, nullable=False),
        sa.Column('source', sa.String(length=8), nullable=False),
        sa.Column('redemption_id', sa.Uuid(), nullable=True),
        sa.Column('granted_by', sa.Uuid(), nullable=True),
        sa.Column('paid_cents', sa.Integer(), server_default='0', nullable=False),
        sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=_now(),
                  nullable=False),
        sa.CheckConstraint("source in ('voucher','admin','payment')",
                           name=op.f('ck_billing_grants_source')),
        sa.ForeignKeyConstraint(
            ['student_profile_id'], ['identity_student_profiles.id'],
            name=op.f('fk_billing_grants_student_profile_id_identity_student_profiles'),
            ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['package_id'], ['billing_packages.id'],
                                name=op.f('fk_billing_grants_package_id_billing_packages')),
        sa.ForeignKeyConstraint(['redemption_id'], ['billing_redemptions.id'],
                                name=op.f('fk_billing_grants_redemption_id_billing_redemptions')),
        sa.ForeignKeyConstraint(['granted_by'], ['identity_users.id'],
                                name=op.f('fk_billing_grants_granted_by_identity_users')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_billing_grants')),
    )
    op.create_index(op.f('ix_billing_grants_student_profile_id'), 'billing_grants',
                    ['student_profile_id'])
    op.bulk_insert(packages, [
        {'id': p[0], 'kind': p[1], 'name': p[2], 'label': p[3], 'summary': p[4],
         'price_cents': p[5], 'access_days': p[6], 'features': p[7], 'bullets': p[8],
         'highlight': p[9], 'active': p[10], 'sort': p[11]} for p in PACKAGES
    ])


def downgrade() -> None:
    op.drop_table('billing_grants')
    op.drop_table('billing_redemptions')
    op.drop_table('billing_vouchers')
    op.drop_table('billing_packages')
