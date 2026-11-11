"""question_bank: which exam a question belongs to, and the GRE and GMAT sections and answer types

Revision ID: 0016
Revises: 0015
"""
import sqlalchemy as sa
from alembic import op

revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None

Q = 'question_bank_questions'
V = 'question_bank_question_versions'
OLD_SECTION = "section in ('reading_writing','math')"
NEW_SECTION = ("section in ('reading_writing','math','verbal_reasoning',"
               "'quantitative_reasoning','data_insights')")
OLD_TYPE = "answer_type in ('multiple_choice','student_produced_response')"
NEW_TYPE = ("answer_type in ('multiple_choice','student_produced_response','multi_select',"
            "'text_completion','quantitative_comparison','numeric_entry','data_sufficiency',"
            "'table_analysis','two_part_analysis','graphics_interpretation')")


def upgrade() -> None:
    op.add_column(Q, sa.Column('exam_code', sa.String(length=16), server_default='sat',
                               nullable=False))
    op.create_index(op.f('ix_question_bank_questions_exam_code'), Q, ['exam_code'])
    op.alter_column(Q, 'section', type_=sa.String(length=24), existing_nullable=False)
    op.drop_constraint(op.f('ck_question_bank_questions_section'), Q, type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'), Q, NEW_SECTION)
    op.drop_constraint(op.f('ck_question_bank_question_versions_answer_type'), V, type_='check')
    op.create_check_constraint(op.f('ck_question_bank_question_versions_answer_type'), V, NEW_TYPE)


def downgrade() -> None:
    op.execute(f"delete from {V} where question_id in (select id from {Q} where exam_code <> 'sat')")
    op.execute(f"delete from {Q} where exam_code <> 'sat'")
    op.drop_constraint(op.f('ck_question_bank_question_versions_answer_type'), V, type_='check')
    op.create_check_constraint(op.f('ck_question_bank_question_versions_answer_type'), V, OLD_TYPE)
    op.drop_constraint(op.f('ck_question_bank_questions_section'), Q, type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'), Q, OLD_SECTION)
    op.alter_column(Q, 'section', type_=sa.String(length=16), existing_nullable=False)
    op.drop_index(op.f('ix_question_bank_questions_exam_code'), Q)
    op.drop_column(Q, 'exam_code')
