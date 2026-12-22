"""AI lab prompt studio (B11): the log of prompt runs by pupils (Grade 8 and up, with B9's
permission) and class staff, with the prompt and checklist versions, kept for the AI log period.

Revision ID: r0029
Revises: r0028
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0029'
down_revision = 'r0028'
branch_labels = None
depends_on = None

OUTCOMES = ("served", "refused_by_model", "rejected", "failed", "refused", "capped",
            "safety", "fell_back")


def upgrade() -> None:
    op.create_table(
        'ai_lab_prompt_runs',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('class_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=True),
        sa.Column('asked_by', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('challenge', sa.String(length=24), nullable=False),
        sa.Column('language', sa.String(length=2), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=True),
        sa.Column('checks', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('reply', sa.Text(), nullable=True),
        sa.Column('outcome', sa.String(length=16), nullable=False),
        sa.Column('reason', sa.String(length=48), nullable=True),
        sa.Column('prompt_version', sa.String(length=24), nullable=False),
        sa.Column('checks_version', sa.String(length=24), nullable=False),
        sa.Column('screen_version', sa.String(length=16), nullable=True),
        sa.Column('model', sa.String(length=48), nullable=False),
        sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
        sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("outcome in (" + ",".join(f"'{o}'" for o in OUTCOMES) + ")",
                           name=op.f('ck_ai_lab_prompt_runs_outcome')),
        sa.ForeignKeyConstraint(['asked_by'], ['identity_users.id'],
                                name=op.f('fk_ai_lab_prompt_runs_asked_by_identity_users')),
        sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'],
                                name=op.f('fk_ai_lab_prompt_runs_organisation_id_schools_organisations')),
        sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'],
                                name=op.f('fk_ai_lab_prompt_runs_pupil_id_schools_pupils')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_ai_lab_prompt_runs')),
        sa.UniqueConstraint('asked_by', 'client_key', name='uq_ai_lab_prompt_runs_client_key'),
    )
    for col in ('organisation_id', 'class_id', 'pupil_id', 'asked_by', 'created_at',
                'expires_at'):
        op.create_index(op.f(f'ix_ai_lab_prompt_runs_{col}'), 'ai_lab_prompt_runs', [col])


def downgrade() -> None:
    op.drop_table('ai_lab_prompt_runs')
