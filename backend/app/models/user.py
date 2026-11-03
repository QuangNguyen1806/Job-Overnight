import uuid

from sqlalchemy import Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (Index("uq_users_email_lower", text("lower(email)"), unique=True),)

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str]
    email: Mapped[str]
    # bcrypt hash, never the plain password. Null if the Authentication API ends up holding credentials.
    password_hash: Mapped[str | None]

    profile = relationship(
        "UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
    criteria = relationship(
        "MatchCriteria", back_populates="user", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
    applications = relationship(
        "JobApplication", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
