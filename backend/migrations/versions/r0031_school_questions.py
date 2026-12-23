"""question bank: questions schools and authorities write, who they belong to, and which are kept
for checks.

Revision ID: r0031
Revises: r0030
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0031'
down_revision = 'r0030'
branch_labels = None
depends_on = None

T = 'question_bank_questions'
OLD = ("section in ('reading_writing','math','verbal_reasoning',"
       "'quantitative_reasoning','data_insights',"
       "'ETH','QM','ECO','FSA','CF','EQ','FI','DER','AI','PC','AA','PM','DRM',"
       "'PMP','PMK','PWP',"
       "'ar_word_sentence','ar_listening_speaking','ar_reading','ar_writing')")
NEW = OLD[:-1] + ",'school')"


def upgrade() -> None:
    op.add_column(T, sa.Column('scope_level', sa.SmallInteger(), nullable=True))
    op.add_column(T, sa.Column('scope_id', sa.Uuid(), nullable=True))
    op.add_column(T, sa.Column('organisation_id', sa.Uuid(), nullable=True))
    op.add_column(T, sa.Column('use', sa.String(length=8), server_default='practice',
                               nullable=False))
    op.add_column(T, sa.Column('created_by', sa.Uuid(), nullable=True))
    op.create_index(op.f(f'ix_{T}_scope_id'), T, ['scope_id'], unique=False)
    op.create_index(op.f(f'ix_{T}_organisation_id'), T, ['organisation_id'], unique=False)
    op.create_foreign_key(op.f(f'fk_{T}_organisation_id_schools_organisations'), T,
                          'schools_organisations', ['organisation_id'], ['id'])
    op.create_foreign_key(op.f(f'fk_{T}_created_by_identity_users'), T, 'identity_users',
                          ['created_by'], ['id'], ondelete='SET NULL')
    op.drop_constraint(op.f(f'ck_{T}_section'), T, type_='check')
    op.create_check_constraint(op.f(f'ck_{T}_section'), T, NEW)
    op.create_check_constraint(op.f(f'ck_{T}_use'), T, "use in ('practice','check')")
    op.create_check_constraint(op.f(f'ck_{T}_scope_level'), T, "scope_level in (1,2,3)")
    op.create_check_constraint(op.f(f'ck_{T}_scope_pair'), T,
                               "(scope_level is null) = (scope_id is null)")
    op.create_check_constraint(op.f(f'ck_{T}_school_org'), T,
                               "(scope_level = 3) = (organisation_id is not null) or "
                               "(scope_level is null and organisation_id is null)")


def downgrade() -> None:
    # Written questions cannot be kept without their owner; this fails if any was published
    # (invariant 4), which is the safe outcome.
    op.execute(f"delete from question_bank_question_versions where question_id in "  # noqa: S608
               f"(select id from {T} where section = 'school')")
    op.execute(f"delete from {T} where section = 'school'")  # noqa: S608
    for ck in ('school_org', 'scope_pair', 'scope_level', 'use', 'section'):
        op.drop_constraint(op.f(f'ck_{T}_{ck}'), T, type_='check')
    op.create_check_constraint(op.f(f'ck_{T}_section'), T, OLD)
    op.drop_constraint(op.f(f'fk_{T}_created_by_identity_users'), T, type_='foreignkey')
    op.drop_constraint(op.f(f'fk_{T}_organisation_id_schools_organisations'), T,
                       type_='foreignkey')
    op.drop_index(op.f(f'ix_{T}_organisation_id'), table_name=T)
    op.drop_index(op.f(f'ix_{T}_scope_id'), table_name=T)
    for col in ('created_by', 'use', 'organisation_id', 'scope_id', 'scope_level'):
        op.drop_column(T, col)
