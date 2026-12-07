"""more subjects (Phase 3): standards in English as well as Arabic, a source language per
framework, the technical stream; the learning loop keeps assignments, sittings and focus per
subject, and so do the learner profile's (WS9) mastery snapshots, focus draws and suggestions:
one focus draw per pupil, subject and week

Existing rows are all Arabic (the only subject before this revision), so the new subject
columns are filled with 'arabic' and then have no default: new rows must name their subject.

Revision ID: r0008
Revises: r0007
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0008'
down_revision = 'r0007'
branch_labels = None
depends_on = None

STREAMS_OLD = "stream is null or stream in ('literary','scientific')"
STREAMS_NEW = "stream is null or stream in ('literary','scientific','technical')"
NAMED = "name_ar is not null or name_en is not null"
WORDED = "text_ar is not null or text_en is not null"
LOOP_TABLES = ('learning_loop_assignments', 'learning_loop_sittings', 'learning_loop_focus',
               'learner_intelligence_mastery', 'learner_intelligence_focus_draws',
               'learner_intelligence_suggestions')
DRAW_UQ = 'uq_learner_intelligence_focus_draws_pupil_week'
DRAWS = 'learner_intelligence_focus_draws'



def upgrade() -> None:
    op.add_column('standards_frameworks', sa.Column('language', sa.String(length=2),
                                                    server_default='ar', nullable=False))
    op.create_check_constraint(op.f('ck_standards_frameworks_language'), 'standards_frameworks',
                               "language in ('ar','en')")
    for table in ('standards_domains', 'standards_strands'):
        op.alter_column(table, 'name_ar', existing_type=sa.Text(), nullable=True)
        op.create_check_constraint(op.f(f'ck_{table}_named'), table, NAMED)
    for table in ('standards_standards', 'standards_outcomes'):
        op.alter_column(table, 'text_ar', existing_type=sa.Text(), nullable=True)
        op.create_check_constraint(op.f(f'ck_{table}_worded'), table, WORDED)
    op.drop_constraint(op.f('ck_standards_standards_stream'), 'standards_standards',
                       type_='check')
    op.create_check_constraint(op.f('ck_standards_standards_stream'), 'standards_standards',
                               STREAMS_NEW)
    for table in LOOP_TABLES:
        op.add_column(table, sa.Column('subject', sa.String(length=24), server_default='arabic',
                                       nullable=False))
        op.alter_column(table, 'subject', server_default=None)
    op.drop_constraint(DRAW_UQ, DRAWS, type_='unique')
    op.create_unique_constraint(DRAW_UQ, DRAWS, ['pupil_id', 'class_id', 'subject', 'week_start',
                                                 'method_version'])


def downgrade() -> None:
    op.drop_constraint(DRAW_UQ, DRAWS, type_='unique')
    op.create_unique_constraint(DRAW_UQ, DRAWS, ['pupil_id', 'class_id', 'week_start',
                                                 'method_version'])
    for table in LOOP_TABLES:
        op.drop_column(table, 'subject')
    op.drop_constraint(op.f('ck_standards_standards_stream'), 'standards_standards',
                       type_='check')
    op.create_check_constraint(op.f('ck_standards_standards_stream'), 'standards_standards',
                               STREAMS_OLD)
    for table in ('standards_standards', 'standards_outcomes'):
        op.drop_constraint(op.f(f'ck_{table}_worded'), table, type_='check')
        op.alter_column(table, 'text_ar', existing_type=sa.Text(), nullable=False)
    for table in ('standards_domains', 'standards_strands'):
        op.drop_constraint(op.f(f'ck_{table}_named'), table, type_='check')
        op.alter_column(table, 'name_ar', existing_type=sa.Text(), nullable=False)
    op.drop_constraint(op.f('ck_standards_frameworks_language'), 'standards_frameworks',
                       type_='check')
    op.drop_column('standards_frameworks', 'language')
