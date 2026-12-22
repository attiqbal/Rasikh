"""Lessons ink (B2 follow-up): pupils' handwriting saved on the server for lesson worksheets
and KG-3 letter formation, the teacher's live pen marks on a lesson section while presenting,
and the class plan's live-presenting state.

Revision ID: r0027
Revises: r0026
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0027'
down_revision = 'r0026'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('lessons_class_plans', sa.Column('live_section', sa.String(length=32),
                                                   nullable=True))
    op.add_column('lessons_class_plans', sa.Column('live_seq', sa.Integer(),
                                                   server_default='0', nullable=False))
    op.create_table(
        'lessons_pupil_ink',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('class_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=False),
        sa.Column('kind', sa.String(length=9), nullable=False),
        sa.Column('plan_id', sa.Uuid(), nullable=True),
        sa.Column('ref', sa.String(length=32), nullable=False),
        sa.Column('file_id', sa.Uuid(), nullable=False),
        sa.Column('strokes', sa.Integer(), nullable=False),
        sa.Column('tries', sa.Integer(), server_default='1', nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind in ('worksheet','letter')", name=op.f('ck_lessons_pupil_ink_kind')),
        sa.CheckConstraint("(kind = 'worksheet') = (plan_id is not null)",
                           name=op.f('ck_lessons_pupil_ink_plan')),
        sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'],
                                name=op.f('fk_lessons_pupil_ink_class_id_schools_classes')),
        sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'],
                                name=op.f('fk_lessons_pupil_ink_organisation_id_schools_organisations')),
        sa.ForeignKeyConstraint(['plan_id'], ['lessons_class_plans.id'],
                                name=op.f('fk_lessons_pupil_ink_plan_id_lessons_class_plans')),
        sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'],
                                name=op.f('fk_lessons_pupil_ink_pupil_id_schools_pupils')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons_pupil_ink')),
    )
    for col in ('organisation_id', 'class_id', 'pupil_id', 'plan_id'):
        op.create_index(op.f(f'ix_lessons_pupil_ink_{col}'), 'lessons_pupil_ink', [col])
    op.create_index('uq_lessons_pupil_ink_worksheet', 'lessons_pupil_ink',
                    ['pupil_id', 'plan_id', 'ref'], unique=True,
                    postgresql_where=sa.text("kind = 'worksheet'"))
    op.create_index('uq_lessons_pupil_ink_letter', 'lessons_pupil_ink',
                    ['pupil_id', 'class_id', 'ref'], unique=True,
                    postgresql_where=sa.text("kind = 'letter'"))
    op.create_table(
        'lessons_live_ink',
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('plan_id', sa.Uuid(), nullable=False),
        sa.Column('section_code', sa.String(length=32), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('ink', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('updated_by', sa.Uuid(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'],
                                name=op.f('fk_lessons_live_ink_organisation_id_schools_organisations')),
        sa.ForeignKeyConstraint(['plan_id'], ['lessons_class_plans.id'], ondelete='CASCADE',
                                name=op.f('fk_lessons_live_ink_plan_id_lessons_class_plans')),
        sa.ForeignKeyConstraint(['updated_by'], ['identity_users.id'],
                                name=op.f('fk_lessons_live_ink_updated_by_identity_users')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lessons_live_ink')),
        sa.UniqueConstraint('plan_id', 'section_code', name='uq_lessons_live_ink_section'),
    )
    op.create_index(op.f('ix_lessons_live_ink_organisation_id'), 'lessons_live_ink',
                    ['organisation_id'])


def downgrade() -> None:
    op.drop_table('lessons_live_ink')
    op.drop_table('lessons_pupil_ink')
    op.drop_column('lessons_class_plans', 'live_seq')
    op.drop_column('lessons_class_plans', 'live_section')
