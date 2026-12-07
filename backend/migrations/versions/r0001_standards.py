"""standards (WS2): frameworks, domains, strands, standards, outcomes, competency tags,
prerequisite links and weights, item-to-standard links, textbook references; wider skill ids
and Arabic sections on questions

Revision ID: r0001
Revises: r0000
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'r0001'
down_revision = 'r0000'
branch_labels = None
depends_on = None

PROV = "('official','placeholder','unofficial_mapping')"
SECTIONS_OLD = ("section in ('reading_writing','math','verbal_reasoning',"
                "'quantitative_reasoning','data_insights',"
                "'ETH','QM','ECO','FSA','CF','EQ','FI','DER','AI','PC','AA','PM','DRM',"
                "'PMP','PMK','PWP')")
# The four domains of the Qatar Arabic standards.
SECTIONS_NEW = SECTIONS_OLD[:-1] + (",'ar_word_sentence','ar_listening_speaking',"
                                    "'ar_reading','ar_writing')")


def _uuid_pk() -> sa.Column:
    return sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'),
                     nullable=False)


def upgrade() -> None:
    op.create_table(
        'standards_frameworks',
        _uuid_pk(),
        sa.Column('code', sa.String(64), nullable=False),
        sa.Column('subject', sa.String(32), nullable=False),
        sa.Column('title_ar', sa.Text(), nullable=False),
        sa.Column('title_en', sa.Text()),
        sa.Column('version', sa.String(16), nullable=False),
        sa.Column('track', sa.String(12)),
        sa.Column('provenance', sa.String(20), nullable=False),
        sa.Column('text_status', sa.String(20), nullable=False),
        sa.Column('source', postgresql.JSONB()),
        sa.Column('domain_weights', postgresql.JSONB()),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.CheckConstraint(f"provenance in {PROV}", name=op.f('ck_standards_frameworks_provenance')),
        sa.CheckConstraint("text_status in ('verified','machine_extracted','placeholder')",
                           name=op.f('ck_standards_frameworks_text_status')),
        sa.CheckConstraint("track is null or track in ('native','additional')",
                           name=op.f('ck_standards_frameworks_track')),
        sa.CheckConstraint("provenance <> 'official' or source is not null",
                           name=op.f('ck_standards_frameworks_official_source')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_frameworks')),
        sa.UniqueConstraint('code', name=op.f('uq_standards_frameworks_code')),
    )
    op.create_index(op.f('ix_standards_frameworks_subject'), 'standards_frameworks', ['subject'])

    op.create_table(
        'standards_domains',
        _uuid_pk(),
        sa.Column('framework_id', sa.Uuid(), nullable=False),
        sa.Column('code', sa.String(32), nullable=False),
        sa.Column('name_ar', sa.Text(), nullable=False),
        sa.Column('name_en', sa.Text()),
        sa.Column('position', sa.SmallInteger(), nullable=False),
        sa.ForeignKeyConstraint(['framework_id'], ['standards_frameworks.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_domains_framework_id_standards_frameworks')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_domains')),
        sa.UniqueConstraint('framework_id', 'code',
                            name=op.f('uq_standards_domains_framework_id_code')),
    )
    op.create_index(op.f('ix_standards_domains_framework_id'), 'standards_domains',
                    ['framework_id'])

    op.create_table(
        'standards_strands',
        _uuid_pk(),
        sa.Column('framework_id', sa.Uuid(), nullable=False),
        sa.Column('domain_id', sa.Uuid(), nullable=False),
        sa.Column('band', sa.String(8), nullable=False),
        sa.Column('number', sa.SmallInteger(), nullable=False),
        sa.Column('name_ar', sa.Text(), nullable=False),
        sa.Column('name_en', sa.Text()),
        sa.ForeignKeyConstraint(['framework_id'], ['standards_frameworks.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_strands_framework_id_standards_frameworks')),
        sa.ForeignKeyConstraint(['domain_id'], ['standards_domains.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_strands_domain_id_standards_domains')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_strands')),
        sa.UniqueConstraint('framework_id', 'band', 'number',
                            name=op.f('uq_standards_strands_framework_id_band_number')),
    )
    op.create_index(op.f('ix_standards_strands_framework_id'), 'standards_strands',
                    ['framework_id'])

    op.create_table(
        'standards_standards',
        _uuid_pk(),
        sa.Column('framework_id', sa.Uuid(), nullable=False),
        sa.Column('strand_id', sa.Uuid(), nullable=False),
        sa.Column('code', sa.String(32), nullable=False),
        sa.Column('grade', sa.SmallInteger(), nullable=False),
        sa.Column('stream', sa.String(12)),
        sa.Column('number', sa.SmallInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('text_ar', sa.Text(), nullable=False),
        sa.Column('text_en', sa.Text()),
        sa.Column('weight', sa.Float()),
        sa.Column('weight_provenance', sa.String(20)),
        sa.Column('source_ref', sa.String(64)),
        sa.CheckConstraint('grade between 0 and 12', name=op.f('ck_standards_standards_grade')),
        sa.CheckConstraint("stream is null or stream in ('literary','scientific')",
                           name=op.f('ck_standards_standards_stream')),
        sa.CheckConstraint('weight is null or (weight >= 0 and weight <= 1)',
                           name=op.f('ck_standards_standards_weight')),
        sa.CheckConstraint(f"weight_provenance is null or weight_provenance in {PROV}",
                           name=op.f('ck_standards_standards_weight_provenance')),
        sa.ForeignKeyConstraint(['framework_id'], ['standards_frameworks.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_standards_framework_id_standards_frameworks')),
        sa.ForeignKeyConstraint(['strand_id'], ['standards_strands.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_standards_strand_id_standards_strands')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_standards')),
        sa.UniqueConstraint('framework_id', 'code',
                            name=op.f('uq_standards_standards_framework_id_code')),
    )
    op.create_index(op.f('ix_standards_standards_framework_id'), 'standards_standards',
                    ['framework_id'])
    op.create_index(op.f('ix_standards_standards_strand_id'), 'standards_standards',
                    ['strand_id'])

    op.create_table(
        'standards_outcomes',
        _uuid_pk(),
        sa.Column('standard_id', sa.Uuid(), nullable=False),
        sa.Column('code', sa.String(40), nullable=False),
        sa.Column('number', sa.SmallInteger(), nullable=False),
        sa.Column('text_ar', sa.Text(), nullable=False),
        sa.Column('text_en', sa.Text()),
        sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_outcomes_standard_id_standards_standards')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_outcomes')),
        sa.UniqueConstraint('standard_id', 'number',
                            name=op.f('uq_standards_outcomes_standard_id_number')),
    )
    op.create_index(op.f('ix_standards_outcomes_standard_id'), 'standards_outcomes',
                    ['standard_id'])
    op.create_index(op.f('ix_standards_outcomes_code'), 'standards_outcomes', ['code'])

    op.create_table(
        'standards_competency_tags',
        _uuid_pk(),
        sa.Column('code', sa.String(32), nullable=False),
        sa.Column('name_ar', sa.Text(), nullable=False),
        sa.Column('name_en', sa.Text()),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_standards_competency_tags')),
        sa.UniqueConstraint('code', name=op.f('uq_standards_competency_tags_code')),
    )

    op.create_table(
        'standards_standard_tags',
        sa.Column('standard_id', sa.Uuid(), nullable=False),
        sa.Column('tag_id', sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_standard_tags_standard_id_standards_standards')),
        sa.ForeignKeyConstraint(['tag_id'], ['standards_competency_tags.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_standard_tags_tag_id_standards_competency_tags')),
        sa.PrimaryKeyConstraint('standard_id', 'tag_id', name=op.f('pk_standards_standard_tags')),
    )

    op.create_table(
        'standards_prerequisites',
        sa.Column('standard_id', sa.Uuid(), nullable=False),
        sa.Column('prerequisite_id', sa.Uuid(), nullable=False),
        sa.Column('provenance', sa.String(20), nullable=False),
        sa.Column('method', sa.String(40), nullable=False),
        sa.CheckConstraint('standard_id <> prerequisite_id',
                           name=op.f('ck_standards_prerequisites_not_self')),
        sa.CheckConstraint(f"provenance in {PROV}",
                           name=op.f('ck_standards_prerequisites_provenance')),
        sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_prerequisites_standard_id_standards_standards')),
        sa.ForeignKeyConstraint(['prerequisite_id'], ['standards_standards.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_prerequisites_prerequisite_id_standards_standards')),
        sa.PrimaryKeyConstraint('standard_id', 'prerequisite_id',
                                name=op.f('pk_standards_prerequisites')),
    )
    op.create_index(op.f('ix_standards_prerequisites_prerequisite_id'),
                    'standards_prerequisites', ['prerequisite_id'])

    op.create_table(
        'standards_item_links',
        sa.Column('question_version_id', sa.Uuid(), nullable=False),
        sa.Column('standard_id', sa.Uuid(), nullable=False),
        sa.Column('outcome_id', sa.Uuid()),
        sa.Column('primary', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('provenance', sa.String(20), server_default='unofficial_mapping',
                  nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.CheckConstraint(f"provenance in {PROV}",
                           name=op.f('ck_standards_item_links_provenance')),
        sa.ForeignKeyConstraint(
            ['question_version_id'], ['question_bank_question_versions.id'], ondelete='CASCADE',
            name=op.f('fk_standards_item_links_question_version_id_question_bank_question_versions')),
        sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'], ondelete='CASCADE',
                                name=op.f('fk_standards_item_links_standard_id_standards_standards')),
        sa.ForeignKeyConstraint(['outcome_id'], ['standards_outcomes.id'], ondelete='SET NULL',
                                name=op.f('fk_standards_item_links_outcome_id_standards_outcomes')),
        sa.PrimaryKeyConstraint('question_version_id', 'standard_id',
                                name=op.f('pk_standards_item_links')),
    )
    op.create_index(op.f('ix_standards_item_links_standard_id'), 'standards_item_links',
                    ['standard_id'])

    op.create_table(
        'standards_textbook_refs',
        sa.Column('question_version_id', sa.Uuid(), nullable=False),
        sa.Column('book', sa.String(200), nullable=False),
        sa.Column('unit', sa.String(100)),
        sa.Column('page', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.CheckConstraint('page is null or page > 0', name=op.f('ck_standards_textbook_refs_page')),
        sa.ForeignKeyConstraint(
            ['question_version_id'], ['question_bank_question_versions.id'], ondelete='CASCADE',
            name=op.f('fk_standards_textbook_refs_question_version_id_question_bank_question_versions')),
        sa.PrimaryKeyConstraint('question_version_id', name=op.f('pk_standards_textbook_refs')),
    )

    # Standards codes are longer than SAT skill ids (AR.G11L.08.03), and Arabic needs sections.
    op.alter_column('question_bank_questions', 'skill_id', type_=sa.String(40),
                    existing_type=sa.String(16), existing_nullable=False)
    op.drop_constraint(op.f('ck_question_bank_questions_section'), 'question_bank_questions',
                       type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'),
                               'question_bank_questions', SECTIONS_NEW)


def downgrade() -> None:
    op.execute("delete from question_bank_questions where section like 'ar\\_%'")
    op.drop_constraint(op.f('ck_question_bank_questions_section'), 'question_bank_questions',
                       type_='check')
    op.create_check_constraint(op.f('ck_question_bank_questions_section'),
                               'question_bank_questions', SECTIONS_OLD)
    op.alter_column('question_bank_questions', 'skill_id', type_=sa.String(16),
                    existing_type=sa.String(40), existing_nullable=False)
    for table in ('standards_textbook_refs', 'standards_item_links', 'standards_prerequisites',
                  'standards_standard_tags', 'standards_competency_tags', 'standards_outcomes',
                  'standards_standards', 'standards_strands', 'standards_domains',
                  'standards_frameworks'):
        op.drop_table(table)
