import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    __table_args__ = (
        UniqueConstraint("user_id", "listing_id"),
        CheckConstraint("match_score BETWEEN 0 AND 100", name="match_score_range"),
        CheckConstraint("resume_score BETWEEN 0 AND 100", name="resume_score_range"),
        CheckConstraint("company_score BETWEEN 0 AND 100", name="company_score_range"),
        CheckConstraint(
            "auto_apply_eligible IS NOT TRUE OR COALESCE(match_score, 0) >= 50",
            name="eligible_needs_passing_score",
        ),
    )

    result_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_listings.listing_id", ondelete="CASCADE"), index=True)
    match_score: Mapped[int | None]
    resume_score: Mapped[int | None]
    company_score: Mapped[int | None]
    failed_criteria: Mapped[list] = mapped_column(JSONB, default=list)
    unknown_criteria: Mapped[list] = mapped_column(JSONB, default=list)
    explanation: Mapped[str | None]
    auto_apply_eligible: Mapped[bool | None]
    labor: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    company_evaluation: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    inputs_fingerprint: Mapped[str | None] = mapped_column(nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
