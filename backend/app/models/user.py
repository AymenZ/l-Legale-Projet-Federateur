"""Utilisateurs (client, juriste, admin) et profil professionnel des juristes."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._columns import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from app.models.contract import Contract

ROLES = ("client", "juriste", "admin")
LAWYER_STATUSES = ("pending", "approved", "rejected", "suspended")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('client', 'juriste', 'admin')", name="role"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    contracts: Mapped[list["Contract"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    lawyer_profile: Mapped["LawyerProfile | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True, uselist=False,
        foreign_keys="LawyerProfile.user_id",
    )


class LawyerProfile(Base):
    """Profil d'un juriste : validation par un admin et présence dans l'annuaire (US-08)."""

    __tablename__ = "lawyer_profiles"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'approved', 'rejected', 'suspended')", name="status"),
        CheckConstraint("is_listed = FALSE OR status = 'approved'", name="listed_only_if_approved"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    status: Mapped[str] = mapped_column(String(15), nullable=False, server_default="pending")
    specialty: Mapped[str | None] = mapped_column(String(150))
    city: Mapped[str | None] = mapped_column(String(100))
    is_listed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    user: Mapped[User] = relationship(back_populates="lawyer_profile", foreign_keys=[user_id])
