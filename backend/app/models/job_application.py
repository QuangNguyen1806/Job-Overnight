import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        UniqueConstraint("user_id", "listing_id"),
        CheckConstraint(
            "submission_status = 'not_submitted' OR status = 'approved'",
            name="submit_requires_approval",
        ),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_listings.listing_id"), index=True)
    status: Mapped[str] = mapped_column(
        Enum("draft", "pending_review", "approved", "discarded",
             name="status", native_enum=False, create_constraint=True),
        default="draft",
    )
    autofill_status: Mapped[str] = mapped_column(
        Enum("not_started", "form_detected", "data_retrieved", "mapping_fields", "populating_form",
             "review_required", "ready_for_review", "completed", "error",
             name="autofill_status", native_enum=False, create_constraint=True),
        default="not_started",
    )
    submission_status: Mapped[str] = mapped_column(
        Enum("not_submitted", "submitted", "failed",
             name="submission_status", native_enum=False, create_constraint=True),
        default="not_submitted",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None]

    manual_autofill_approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    manual_autofill_review_hash: Mapped[str | None] = mapped_column(
        nullable=True
    )

    user = relationship("User", back_populates="applications")
    listing = relationship("JobListing")
    fields = relationship("ApplicationField", back_populates="application", cascade="all, delete-orphan", passive_deletes=True)
