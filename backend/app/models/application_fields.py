import uuid

from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ApplicationField(Base):
    __tablename__ = "application_fields"
    __table_args__ = (UniqueConstraint("application_id", "external_field_key"),)

    field_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_applications.application_id", ondelete="CASCADE"))
    external_field_key: Mapped[str]
    field_name: Mapped[str]
    field_type: Mapped[str | None]
    field_label: Mapped[str | None]
    options: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    value: Mapped[str | None]
    value_json: Mapped[list | dict | bool | None] = mapped_column(JSONB(none_as_null=True))
    required_field: Mapped[bool] = mapped_column(default=False)
    validation_status: Mapped[str] = mapped_column(
        Enum("pending", "valid", "invalid", "manual_entry_required",
             name="validation_status", native_enum=False, create_constraint=True),
        default="pending",
    )
    manual_reason: Mapped[str | None]

    application = relationship("JobApplication", back_populates="fields")
