import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobListing(Base):
    __tablename__ = "job_listings"
    __table_args__ = (UniqueConstraint("source", "source_board_token", "external_job_id"),)

    listing_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("companies.company_id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str]
    description: Mapped[str | None]
    required_skills: Mapped[list] = mapped_column(JSONB, default=list)
    salary: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    application_url: Mapped[str | None]
    source: Mapped[str | None]
    source_board_token: Mapped[str | None]
    external_job_id: Mapped[str | None]
    location: Mapped[str | None]
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    company = relationship("Company", back_populates="listings")
