"""add labor_lookups cache table

Revision ID: 0003
Revises: 330326897e30
Create Date: 2026-12-07 22:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '330326897e30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'labor_lookups',
        sa.Column('lookup_key', sa.String(), nullable=False),
        sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('lookup_key', name=op.f('pk_labor_lookups')),
    )


def downgrade() -> None:
    op.drop_table('labor_lookups')
