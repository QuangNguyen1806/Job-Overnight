import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CheckIn(Base):
    __tablename__ = "check_ins"
    __table_args__ = (CheckConstraint("frequency_in_days > 0", name="frequency_positive"),)

    check_in_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Check-ins are scheduled per user (T-7.1). The application link from the class diagram is optional.
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("job_applications.application_id", ondelete="SET NULL"), index=True
    )
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # A failed email stays on record so an outage doesn't lose the schedule.
    completion_status: Mapped[str] = mapped_column(
        Enum("pending", "sent", "completed", "failed",
             name="completion_status", native_enum=False, create_constraint=True),
        default="pending",
    )
    user_feedback: Mapped[str | None]
    frequency_in_days: Mapped[int] = mapped_column(default=7)
