"""question bank and mock forms: CFA topic areas as sections, and linear exam sessions

Revision ID: 0019
Revises: 0018
"""
from alembic import op

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None

OLD = ("section in ('reading_writing','math','verbal_reasoning',"
       "'quantitative_reasoning','data_insights')")
CFA = ("'ETH','QM','ECO','FSA','CF','EQ','FI','DER','AI','PC','AA','PM','DRM','PMP','PMK','PWP'")
NEW_Q = OLD[:-1] + "," + CFA + ")"
NEW_M = OLD[:-1] + ",'session_1','session_2')"


def upgrade() -> None:
    op.drop_constraint(op.f('ck_question_bank_questions_section'), 'question_bank_questions',
                       type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'),
                               'question_bank_questions', NEW_Q)
    op.drop_constraint(op.f('ck_assessment_form_modules_section'), 'assessment_form_modules',
                       type_='check')
    op.create_check_constraint(op.f('ck_assessment_form_modules_section'),
                               'assessment_form_modules', NEW_M)


def downgrade() -> None:
    op.execute("delete from assessment_forms where exam_code like 'cfa-%'")
    op.execute("delete from question_bank_questions where exam_code like 'cfa-%'")
    op.drop_constraint(op.f('ck_assessment_form_modules_section'), 'assessment_form_modules',
                       type_='check')
    op.create_check_constraint(op.f('ck_assessment_form_modules_section'),
                               'assessment_form_modules',
                               "section in ('reading_writing','math','verbal_reasoning',"
                               "'quantitative_reasoning','data_insights')")
    op.drop_constraint(op.f('ck_question_bank_questions_section'), 'question_bank_questions',
                       type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'),
                               'question_bank_questions', OLD)
