"""B7 oral checks: transcripts the teacher confirms (typed, or a speech-to-text draft from the
server's own engine, edited). No audio is stored. B9 gains the class feature 'oral_transcribe'.

Revision ID: r0030
Revises: r0029
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0030'
down_revision = 'r0029'
branch_labels = None
depends_on = None

OLD_FEATURES = ("feature in ('task_tutor','ask_lesson','handwriting_read',"
                "'ai_subject_genai','study_space')")
NEW_FEATURES = ("feature in ('task_tutor','ask_lesson','handwriting_read',"
                "'ai_subject_genai','study_space','oral_transcribe')")


def upgrade() -> None:
    op.create_table('evidence_oral_transcripts',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('check_id', sa.Uuid(), nullable=False),
    sa.Column('organisation_id', sa.Uuid(), nullable=False),
    sa.Column('pupil_id', sa.Uuid(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('language', sa.String(length=2), nullable=False),
    sa.Column('engine', sa.String(length=64), nullable=False),
    sa.Column('edited', sa.Boolean(), nullable=False),
    sa.Column('method_version', sa.String(length=32), nullable=False),
    sa.Column('confirmed_by', sa.Uuid(), nullable=False),
    sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("language in ('ar','en')", name=op.f('ck_evidence_oral_transcripts_language')),
    sa.CheckConstraint('char_length(text) between 1 and 4000', name=op.f('ck_evidence_oral_transcripts_text_length')),
    sa.ForeignKeyConstraint(['check_id'], ['evidence_checks.id'], name=op.f('fk_evidence_oral_transcripts_check_id_evidence_checks'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['confirmed_by'], ['identity_users.id'], name=op.f('fk_evidence_oral_transcripts_confirmed_by_identity_users')),
    sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'], name=op.f('fk_evidence_oral_transcripts_organisation_id_schools_organisations')),
    sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], name=op.f('fk_evidence_oral_transcripts_pupil_id_schools_pupils'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_evidence_oral_transcripts')),
    sa.UniqueConstraint('check_id', 'pupil_id', name=op.f('uq_evidence_oral_transcripts_check_id_pupil_id')),
    )
    for col in ('check_id', 'organisation_id', 'pupil_id'):
        op.create_index(op.f(f'ix_evidence_oral_transcripts_{col}'), 'evidence_oral_transcripts',
                        [col], unique=False)
    ck = op.f('ck_copilot_class_controls_feature')
    op.drop_constraint(ck, 'copilot_class_controls', type_='check')
    op.create_check_constraint(ck, 'copilot_class_controls', NEW_FEATURES)


def downgrade() -> None:
    op.execute("DELETE FROM copilot_class_controls WHERE feature = 'oral_transcribe'")
    ck = op.f('ck_copilot_class_controls_feature')
    op.drop_constraint(ck, 'copilot_class_controls', type_='check')
    op.create_check_constraint(ck, 'copilot_class_controls', OLD_FEATURES)
    for col in ('check_id', 'organisation_id', 'pupil_id'):
        op.drop_index(op.f(f'ix_evidence_oral_transcripts_{col}'),
                      table_name='evidence_oral_transcripts')
    op.drop_table('evidence_oral_transcripts')
