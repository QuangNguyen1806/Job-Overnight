import uuid

from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ApplicationField(Base):
    __tablename__ = "application_fields"
    __table_args__ = (UniqueConstraint("application_id", "field_name"),)

    field_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_applications.application_id", ondelete="CASCADE"))
    field_name: Mapped[str]
    # Null plus manual_entry_required is how a field gets highlighted for the user (REQ 4.8).
    value: Mapped[str | None]
    required_field: Mapped[bool] = mapped_column(default=False)
    validation_status: Mapped[str] = mapped_column(
        Enum("pending", "valid", "invalid", "manual_entry_required",
             name="validation_status", native_enum=False, create_constraint=True),
        default="pending",
    )

    application = relationship("JobApplication", back_populates="fields")
