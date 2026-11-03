import uuid

from sqlalchemy import CheckConstraint, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        # Retries reuse the row, so a posting can't be submitted twice by the same user.
        UniqueConstraint("user_id", "listing_id"),
        # NF REQ 4.9: nothing goes out until the user has approved it.
        CheckConstraint(
            "submission_status = 'not_submitted' OR status = 'approved'",
            name="submit_requires_approval",
        ),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    # No cascade here, a listing with applications keeps the user's application history.
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_listings.listing_id"), index=True)
    status: Mapped[str] = mapped_column(
        Enum("draft", "pending_review", "approved", "discarded",
             name="status", native_enum=False, create_constraint=True),
        default="draft",
    )
    # Values follow the REQ 4 state diagram in SSDS 9.2.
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

    user = relationship("User", back_populates="applications")
    listing = relationship("JobListing")
    fields = relationship("ApplicationField", back_populates="application", cascade="all, delete-orphan", passive_deletes=True)
