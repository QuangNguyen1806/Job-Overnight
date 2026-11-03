import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SkillRecommendation(Base):
    __tablename__ = "skill_recommendations"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)

    recommendation_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_listings.listing_id", ondelete="CASCADE"), index=True)
    skill_gap: Mapped[list] = mapped_column(JSONB, default=list)
    suggested_skills: Mapped[list] = mapped_column(JSONB, default=list)
    learning_resources: Mapped[list] = mapped_column(JSONB, default=list)
