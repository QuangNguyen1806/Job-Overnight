"""resume data, job source, application tracking and check-in indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UNIQUE_FIELD = 'uq_application_fields_application_id'


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('user_profiles', sa.Column('extracted_data', postgresql.JSONB(), nullable=True))

    for name in ('application_url', 'source', 'source_board_token', 'external_job_id', 'location'):
        op.add_column('job_listings', sa.Column(name, sa.String(), nullable=True))
    op.add_column('job_listings', sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True))
    op.create_unique_constraint(op.f('uq_job_listings_source'), 'job_listings', ['source', 'source_board_token', 'external_job_id'])

    for name in ('created_at', 'updated_at'):
        op.add_column('job_applications', sa.Column(name, sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.add_column('job_applications', sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_applications', sa.Column('last_error', sa.String(), nullable=True))

    for name in ('external_field_key', 'field_type', 'field_label', 'manual_reason'):
        op.add_column('application_fields', sa.Column(name, sa.String(), nullable=True))
    for name in ('options', 'value_json'):
        op.add_column('application_fields', sa.Column(name, postgresql.JSONB(), nullable=True))
    # field_name was unique per application, so it is a safe key for existing rows.
    op.execute('UPDATE application_fields SET external_field_key = field_name')
    op.alter_column('application_fields', 'external_field_key', nullable=False)
    op.drop_constraint(op.f(UNIQUE_FIELD), 'application_fields', type_='unique')
    op.create_unique_constraint(op.f(UNIQUE_FIELD), 'application_fields', ['application_id', 'external_field_key'])

    op.create_index('ix_check_ins_due', 'check_ins', ['due_date'], postgresql_where=sa.text("completion_status IN ('pending', 'failed')"))
    # Fails if a user already has two open check-ins, so none are deleted without someone looking.
    op.create_index('uq_check_ins_open_user', 'check_ins', ['user_id'], unique=True, postgresql_where=sa.text("application_id IS NULL AND completion_status IN ('pending', 'failed')"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_check_ins_open_user', table_name='check_ins')
    op.drop_index('ix_check_ins_due', table_name='check_ins')
    op.drop_constraint(op.f(UNIQUE_FIELD), 'application_fields', type_='unique')
    # Fails if an application has repeated field names, which 0001 does not allow.
    op.create_unique_constraint(op.f(UNIQUE_FIELD), 'application_fields', ['application_id', 'field_name'])
    for name in ('value_json', 'options', 'manual_reason', 'field_label', 'field_type', 'external_field_key'):
        op.drop_column('application_fields', name)
    for name in ('last_error', 'submitted_at', 'updated_at', 'created_at'):
        op.drop_column('job_applications', name)
    op.drop_constraint(op.f('uq_job_listings_source'), 'job_listings', type_='unique')
    for name in ('fetched_at', 'location', 'external_job_id', 'source_board_token', 'source', 'application_url'):
        op.drop_column('job_listings', name)
    op.drop_column('user_profiles', 'extracted_data')
