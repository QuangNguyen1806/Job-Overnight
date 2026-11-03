import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    company_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(unique=True)
    industry: Mapped[str | None]
    description: Mapped[str | None]
    # REQ 5.4 scores against the labor guidelines of the state the company is based in.
    state: Mapped[str | None] = mapped_column(String(2))
    employee_reviews: Mapped[list] = mapped_column(JSONB, default=list)

    listings = relationship("JobListing", back_populates="company")
