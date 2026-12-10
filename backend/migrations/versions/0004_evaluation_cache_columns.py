"""evaluation cache columns

Revision ID: 0004
Revises: 1f0b254c424c
Create Date: 2026-12-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "1f0b254c424c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "evaluation_results",
        sa.Column(
            "unknown_criteria",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
    )
    op.add_column(
        "evaluation_results",
        sa.Column(
            "labor",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "evaluation_results",
        sa.Column(
            "company_evaluation",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "evaluation_results",
        sa.Column("inputs_fingerprint", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("evaluation_results", "inputs_fingerprint")
    op.drop_column("evaluation_results", "company_evaluation")
    op.drop_column("evaluation_results", "labor")
    op.drop_column("evaluation_results", "unknown_criteria")