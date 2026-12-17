"""Learner pathways: teachers' changes to one pupil's route (pin, skip, confirm secure, clear),
append-only with who, when and why. The pathway itself is worked out live from the evidence
record and never stored.

Revision ID: r0025
Revises: r0024
"""
import sqlalchemy as sa
from alembic import op

revision = 'r0025'
down_revision = 'r0024'
branch_labels = None
depends_on = None


def upgrade() -> None:
    t = 'pathways_adjustments'
    op.create_table(
        t,
        sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('organisation_id', sa.Uuid(), nullable=False),
        sa.Column('class_id', sa.Uuid(), nullable=False),
        sa.Column('pupil_id', sa.Uuid(), nullable=False),
        sa.Column('standard_id', sa.Uuid(), nullable=False),
        sa.Column('action', sa.String(length=8), nullable=False),
        sa.Column('reason', sa.String(length=300), nullable=True),
        sa.Column('actor_id', sa.Uuid(), nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('seq', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.CheckConstraint("action in ('pin','skip','confirm','clear')",
                           name=op.f(f'ck_{t}_action')),
        sa.ForeignKeyConstraint(['organisation_id'], ['schools_organisations.id'],
                                name=op.f(f'fk_{t}_organisation_id_schools_organisations')),
        sa.ForeignKeyConstraint(['class_id'], ['schools_classes.id'],
                                name=op.f(f'fk_{t}_class_id_schools_classes')),
        sa.ForeignKeyConstraint(['pupil_id'], ['schools_pupils.id'], ondelete='CASCADE',
                                name=op.f(f'fk_{t}_pupil_id_schools_pupils')),
        sa.ForeignKeyConstraint(['standard_id'], ['standards_standards.id'],
                                name=op.f(f'fk_{t}_standard_id_standards_standards')),
        sa.ForeignKeyConstraint(['actor_id'], ['identity_users.id'],
                                name=op.f(f'fk_{t}_actor_id_identity_users')),
        sa.PrimaryKeyConstraint('id', name=op.f(f'pk_{t}')),
        sa.UniqueConstraint('class_id', 'client_key', name='uq_pathways_adjustments_class_key'),
        sa.UniqueConstraint('seq', name=op.f(f'uq_{t}_seq')))
    op.create_index(op.f(f'ix_{t}_organisation_id'), t, ['organisation_id'], unique=False)
    op.create_index('ix_pathways_adjustments_pupil', t,
                    ['class_id', 'pupil_id', 'standard_id', 'at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_pathways_adjustments_pupil', table_name='pathways_adjustments')
    op.drop_index(op.f('ix_pathways_adjustments_organisation_id'),
                  table_name='pathways_adjustments')
    op.drop_table('pathways_adjustments')
