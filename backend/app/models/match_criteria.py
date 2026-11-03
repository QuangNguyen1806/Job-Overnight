import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MatchCriteria(Base):
    __tablename__ = "match_criteria"
    # REQ 5.6: anything below 75 fails the MMT, so a user can only raise the bar.
    __table_args__ = (CheckConstraint("minimum_match_score BETWEEN 75 AND 100", name="minimum_match_score_range"),)

    criteria_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    minimum_salary: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    minimum_match_score: Mapped[int] = mapped_column(default=75)
    work_preference: Mapped[dict] = mapped_column(JSONB, default=dict)
    mandatory_requirements: Mapped[list] = mapped_column(JSONB, default=list)

    user = relationship("User", back_populates="criteria")
