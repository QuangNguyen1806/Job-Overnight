import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CheckIn(Base):
    __tablename__ = "check_ins"
    __table_args__ = (
        CheckConstraint("frequency_in_days > 0", name="frequency_positive"),
        Index(
            "ix_check_ins_due",
            "due_date",
            postgresql_where=text("completion_status IN ('pending', 'failed')"),
        ),
        # "sent" is left out: a frequency change after a sent check-in schedules a new one.
        Index(
            "uq_check_ins_open_user",
            "user_id",
            unique=True,
            postgresql_where=text("application_id IS NULL AND completion_status IN ('pending', 'failed')"),
        ),
    )

    check_in_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("job_applications.application_id", ondelete="SET NULL"), index=True
    )
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completion_status: Mapped[str] = mapped_column(
        Enum("pending", "sent", "completed", "failed",
             name="completion_status", native_enum=False, create_constraint=True),
        default="pending",
    )
    user_feedback: Mapped[str | None]
    frequency_in_days: Mapped[int] = mapped_column(default=7)
