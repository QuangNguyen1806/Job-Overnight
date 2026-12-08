from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class LaborLookup(Base):
    """A saved DOL labor lookup for one company name and state, so the rate-limited API
    is asked about each company at most once per cache period."""
    __tablename__ = "labor_lookups"

    lookup_key: Mapped[str] = mapped_column(primary_key=True)
    result: Mapped[dict] = mapped_column(JSONB)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
