import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EvaluationResult(Base):
    """One row per user and posting. Rescoring overwrites it (REQ 1.7)."""

    __tablename__ = "evaluation_results"
    __table_args__ = (
        UniqueConstraint("user_id", "listing_id"),
        CheckConstraint("match_score BETWEEN 0 AND 100", name="match_score_range"),
        CheckConstraint("resume_score BETWEEN 0 AND 100", name="resume_score_range"),
        CheckConstraint("company_score BETWEEN 0 AND 100", name="company_score_range"),
        # REQ 5.6: COALESCE because a null score would otherwise pass this check.
        CheckConstraint(
            "auto_apply_eligible IS NOT TRUE OR COALESCE(match_score, 0) >= 75",
            name="eligible_needs_passing_score",
        ),
    )

    result_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_listings.listing_id", ondelete="CASCADE"), index=True)
    match_score: Mapped[int | None]
    resume_score: Mapped[int | None]
    # Null means "Insufficient Data" (REQ 2.8).
    company_score: Mapped[int | None]
    failed_criteria: Mapped[list] = mapped_column(JSONB, default=list)
    explanation: Mapped[str | None]
    # Null means the job needs review because a requirement could not be verified.
    auto_apply_eligible: Mapped[bool | None]
    # Drives the 7 day evaluation cache (NF REQ 2.5).
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
