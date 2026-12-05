import uuid
from datetime import datetime
from sqlalchemy import ForeignKey, LargeBinary, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class ResumeRecord(Base):
    __tablename__ = 'resume_records'
    resume_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.user_id', ondelete='CASCADE'), unique=True)
    filename: Mapped[str]
    pdf: Mapped[bytes] = mapped_column(LargeBinary)
    extracted_data: Mapped[dict] = mapped_column(JSONB)
    profile_data: Mapped[dict] = mapped_column(JSONB)
    analysis: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
