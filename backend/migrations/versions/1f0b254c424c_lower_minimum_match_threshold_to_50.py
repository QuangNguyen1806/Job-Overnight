
"""lower minimum match threshold to 50

Revision ID: 1f0b254c424c
Revises: 0003
Create Date: 2026-12-08 02:38:31.535835

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = '1f0b254c424c'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Lower minimum match threshold to 50."""

    op.drop_constraint(
        op.f("ck_match_criteria_minimum_match_score_range"),
        "match_criteria",
        type_="check"
    )

    op.create_check_constraint(
        op.f("ck_match_criteria_minimum_match_score_range"),
        "match_criteria",
        "minimum_match_score BETWEEN 50 AND 100"
    )

    op.drop_constraint(
        op.f("ck_evaluation_results_eligible_needs_passing_score"),
        "evaluation_results",
        type_="check"
    )

    op.create_check_constraint(
        op.f("ck_evaluation_results_eligible_needs_passing_score"),
        "evaluation_results",
        "auto_apply_eligible IS NOT TRUE OR "
        "COALESCE(match_score, 0) >= 50"
    )


def downgrade() -> None:
    """Restore minimum match threshold to 75."""

    op.execute(
        """
        UPDATE match_criteria
        SET minimum_match_score = 75
        WHERE minimum_match_score < 75
        """
    )

    op.execute(
        """
        UPDATE evaluation_results
        SET auto_apply_eligible = FALSE
        WHERE auto_apply_eligible IS TRUE
        AND COALESCE(match_score, 0) < 75
        """
    )

    op.drop_constraint(
        op.f("ck_match_criteria_minimum_match_score_range"),
        "match_criteria",
        type_="check"
    )

    op.create_check_constraint(
        op.f("ck_match_criteria_minimum_match_score_range"),
        "match_criteria",
        "minimum_match_score BETWEEN 75 AND 100"
    )

    op.drop_constraint(
        op.f("ck_evaluation_results_eligible_needs_passing_score"),
        "evaluation_results",
        type_="check"
    )

    op.create_check_constraint(
        op.f("ck_evaluation_results_eligible_needs_passing_score"),
        "evaluation_results",
        "auto_apply_eligible IS NOT TRUE OR "
        "COALESCE(match_score, 0) >= 75"
    )
