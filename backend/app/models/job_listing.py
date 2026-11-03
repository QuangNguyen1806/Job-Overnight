import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobListing(Base):
    __tablename__ = "job_listings"

    listing_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Null when a posting has no identifiable company, so it can still be stored and flagged.
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("companies.company_id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str]
    description: Mapped[str | None]
    required_skills: Mapped[list] = mapped_column(JSONB, default=list)
    salary: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    company = relationship("Company", back_populates="listings")
