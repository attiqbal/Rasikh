"""Study space (Rasikh's notebook): notebooks, their sources (snapshots split into passages),
chat turns with checked citations, study tools (drafts the teacher shares) and pupils' flashcard
review state. Also lets teachers allow or restrict the new pupil AI feature `study_space`.

Revision ID: r0024
Revises: r0023
"""
from typing import Any

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0024'
down_revision = 'r0023'
branch_labels = None
depends_on = None

OLD_FEATURES = "feature in ('task_tutor','ask_lesson','handwriting_read','ai_subject_genai')"
NEW_FEATURES = ("feature in ('task_tutor','ask_lesson','handwriting_read','ai_subject_genai',"
                "'study_space')")


def _pk(table: str) -> sa.PrimaryKeyConstraint:
    return sa.PrimaryKeyConstraint('id', name=f'pk_{table}')


def _id() -> sa.Column:
    return sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'),
                     nullable=False)


def _org(table: str) -> list[Any]:
    return [sa.Column('organisation_id', sa.Uuid(), nullable=False),
            sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'],
                                    name=f'fk_{table}_organisation_id_schools_organisations')]


def upgrade() -> None:
    t = 'study_notebooks'
    op.create_table(
        t, _id(), *_org(t),
        sa.Column('class_id', sa.Uuid(), nullable=False),
        sa.Column('owner_id', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('language', sa.String(length=2), nullable=False),
        sa.Column('pupil_mode', sa.String(length=8), server_default='guide', nullable=False),
        sa.Column('shared', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('shared_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("pupil_mode in ('guide','explain')", name=op.f(f'ck_{t}_pupil_mode')),
        sa.CheckConstraint("language in ('ar','en')", name=op.f(f'ck_{t}_language')),
        sa.CheckConstraint("char_length(title) between 1 and 200",
                           name=op.f(f'ck_{t}_title_length')),
        sa.ForeignKeyConstraint(['owner_id'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_owner_id_identity_users')),
        _pk(t),
        sa.UniqueConstraint('owner_id', 'client_key', name='uq_study_notebooks_client_key'))
    for col in ('organisation_id', 'class_id', 'owner_id'):
        op.create_index(op.f(f'ix_{t}_{col}'), t, [col], unique=False)

    t = 'study_sources'
    op.create_table(
        t, _id(), *_org(t),
        sa.Column('notebook_id', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('ref_id', sa.Uuid(), nullable=True),
        sa.Column('ref_version', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('language', sa.String(length=4), nullable=False),
        sa.Column('passages', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('standard_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('chars', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('added_by', sa.Uuid(), nullable=False),
        sa.Column('added_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind in ('lesson','resource','standard','note')",
                           name=op.f(f'ck_{t}_kind')),
        sa.ForeignKeyConstraint(['notebook_id'], ['study_notebooks.id'],
                                name=op.f(f'fk_{t}_notebook_id_study_notebooks')),
        sa.ForeignKeyConstraint(['added_by'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_added_by_identity_users')),
        _pk(t),
        sa.UniqueConstraint('notebook_id', 'client_key', name='uq_study_sources_client_key'))
    for col in ('organisation_id', 'notebook_id'):
        op.create_index(op.f(f'ix_{t}_{col}'), t, [col], unique=False)

    t = 'study_turns'
    op.create_table(
        t, _id(), *_org(t),
        sa.Column('notebook_id', sa.Uuid(), nullable=False),
        sa.Column('class_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=True),
        sa.Column('asked_by', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('language', sa.String(length=2), nullable=False),
        sa.Column('mode', sa.String(length=8), nullable=False),
        sa.Column('question', sa.Text(), nullable=True),
        sa.Column('outcome', sa.String(length=12), nullable=False),
        sa.Column('reason', sa.String(length=48), nullable=True),
        sa.Column('points', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('follow_up', sa.Text(), nullable=True),
        sa.Column('closest', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('prompt_version', sa.String(length=24), nullable=False),
        sa.Column('screen_version', sa.String(length=16), nullable=True),
        sa.Column('model', sa.String(length=48), nullable=False),
        sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
        sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("outcome in ('served','not_covered','fell_back','refused','capped',"
                           "'safety','rejected')", name=op.f(f'ck_{t}_outcome')),
        sa.CheckConstraint("mode in ('guide','explain')", name=op.f(f'ck_{t}_mode')),
        sa.ForeignKeyConstraint(['notebook_id'], ['study_notebooks.id'],
                                name=op.f(f'fk_{t}_notebook_id_study_notebooks')),
        sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'],
                                name=op.f(f'fk_{t}_pupil_id_schools_pupils')),
        sa.ForeignKeyConstraint(['asked_by'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_asked_by_identity_users')),
        _pk(t),
        sa.UniqueConstraint('asked_by', 'client_key', name='uq_study_turns_client_key'))
    for col in ('organisation_id', 'notebook_id', 'class_id', 'pupil_id', 'asked_by',
                'created_at', 'expires_at'):
        op.create_index(op.f(f'ix_{t}_{col}'), t, [col], unique=False)

    t = 'study_outputs'
    op.create_table(
        t, _id(), *_org(t),
        sa.Column('notebook_id', sa.Uuid(), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('language', sa.String(length=2), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('reason', sa.String(length=48), nullable=True),
        sa.Column('focus', sa.Text(), nullable=True),
        sa.Column('content', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('ai_content', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('source_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('dropped', sa.Integer(), server_default='0', nullable=False),
        sa.Column('edit_share', sa.Float(), nullable=True),
        sa.Column('prompt_version', sa.String(length=24), nullable=False),
        sa.Column('model', sa.String(length=48), nullable=False),
        sa.Column('tokens_in', sa.Integer(), server_default='0', nullable=False),
        sa.Column('tokens_out', sa.Integer(), server_default='0', nullable=False),
        sa.Column('requested_by', sa.Uuid(), nullable=False),
        sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('shared_by', sa.Uuid(), nullable=True),
        sa.Column('shared_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('withdrawn_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind in ('study_guide','flashcards','practice_questions','mind_map',"
                           "'listen')", name=op.f(f'ck_{t}_kind')),
        sa.CheckConstraint("status in ('draft','shared','withdrawn','failed')",
                           name=op.f(f'ck_{t}_status')),
        sa.ForeignKeyConstraint(['notebook_id'], ['study_notebooks.id'],
                                name=op.f(f'fk_{t}_notebook_id_study_notebooks')),
        sa.ForeignKeyConstraint(['requested_by'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_requested_by_identity_users')),
        sa.ForeignKeyConstraint(['shared_by'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_shared_by_identity_users')),
        _pk(t),
        sa.UniqueConstraint('requested_by', 'client_key', name='uq_study_outputs_client_key'))
    for col in ('organisation_id', 'notebook_id', 'requested_by'):
        op.create_index(op.f(f'ix_{t}_{col}'), t, [col], unique=False)

    t = 'study_card_reviews'
    op.create_table(
        t, _id(), *_org(t),
        sa.Column('output_id', sa.Uuid(), nullable=False),
        sa.Column('card_id', sa.String(length=8), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=False),
        sa.Column('box', sa.SmallInteger(), nullable=False),
        sa.Column('due_on', sa.Date(), nullable=False),
        sa.Column('reviews', sa.Integer(), nullable=False),
        sa.Column('lapses', sa.Integer(), nullable=False),
        sa.Column('last_result', sa.String(length=5), nullable=False),
        sa.Column('last_key', sa.String(length=64), nullable=False),
        sa.Column('last_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("box between 1 and 5", name=op.f(f'ck_{t}_box')),
        sa.CheckConstraint("last_result in ('knew','again')", name=op.f(f'ck_{t}_last_result')),
        sa.ForeignKeyConstraint(['output_id'], ['study_outputs.id'],
                                name=op.f(f'fk_{t}_output_id_study_outputs')),
        sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'],
                                name=op.f(f'fk_{t}_pupil_id_schools_pupils')),
        _pk(t),
        sa.UniqueConstraint('output_id', 'card_id', 'pupil_id',
                            name='uq_study_card_reviews_card'))
    for col in ('organisation_id', 'output_id', 'pupil_id'):
        op.create_index(op.f(f'ix_{t}_{col}'), t, [col], unique=False)

    ck = op.f('ck_copilot_class_controls_feature')
    op.drop_constraint(ck, 'copilot_class_controls', type_='check')
    op.create_check_constraint(ck, 'copilot_class_controls', NEW_FEATURES)


def downgrade() -> None:
    op.execute("DELETE FROM copilot_class_controls WHERE feature = 'study_space'")
    ck = op.f('ck_copilot_class_controls_feature')
    op.drop_constraint(ck, 'copilot_class_controls', type_='check')
    op.create_check_constraint(ck, 'copilot_class_controls', OLD_FEATURES)
    for t in ('study_card_reviews', 'study_outputs', 'study_turns', 'study_sources',
              'study_notebooks'):
        op.drop_table(t)
