"""assessment: mock forms belong to an exam, and their sections may be GRE or GMAT sections

Revision ID: 0017
Revises: 0016
"""
import sqlalchemy as sa
from alembic import op

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None

OLD = "section in ('reading_writing','math')"
NEW = ("section in ('reading_writing','math','verbal_reasoning',"
       "'quantitative_reasoning','data_insights')")
WIDE = ['assessment_form_modules', 'assessment_form_routing', 'assessment_module_attempts']


def upgrade() -> None:
    op.add_column('assessment_forms', sa.Column('exam_code', sa.String(length=16),
                                                server_default='sat', nullable=False))
    op.add_column('assessment_exam_attempts', sa.Column(
        'exam_code', sa.String(length=16), server_default='sat', nullable=False))
    op.create_index(op.f('ix_assessment_forms_exam_code'), 'assessment_forms', ['exam_code'])
    for table in WIDE:
        op.alter_column(table, 'section', type_=sa.String(length=24), existing_nullable=False)
    op.alter_column('assessment_exam_help_requests', 'section', type_=sa.String(length=24),
                    existing_nullable=True)
    op.drop_constraint(op.f('ck_assessment_form_modules_section'), 'assessment_form_modules',
                       type_='check')
    op.create_check_constraint(op.f('ck_assessment_form_modules_section'),
                               'assessment_form_modules', NEW)


def downgrade() -> None:
    op.execute("delete from assessment_exam_attempts where exam_code <> 'sat'")
    op.execute("delete from assessment_forms where exam_code <> 'sat'")
    op.drop_constraint(op.f('ck_assessment_form_modules_section'), 'assessment_form_modules',
                       type_='check')
    op.create_check_constraint(op.f('ck_assessment_form_modules_section'),
                               'assessment_form_modules', OLD)
    op.alter_column('assessment_exam_help_requests', 'section', type_=sa.String(length=16),
                    existing_nullable=True)
    for table in WIDE:
        op.alter_column(table, 'section', type_=sa.String(length=16), existing_nullable=False)
    op.drop_column('assessment_exam_attempts', 'exam_code')
    op.drop_index(op.f('ix_assessment_forms_exam_code'), 'assessment_forms')
    op.drop_column('assessment_forms', 'exam_code')
