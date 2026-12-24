"""Contrats déposés par les utilisateurs, et leurs fichiers d'origine."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._columns import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from app.models.analysis import Analysis
    from app.models.user import User


class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("source_type IN ('pdf', 'docx', 'text')", name="source_type"),
        CheckConstraint("file_size_bytes IS NULL OR file_size_bytes > 0", name="file_size_bytes"),
        UniqueConstraint("user_id", "content_hash", name="uq_contracts_user_id_content_hash"),
        Index("ix_contracts_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(10), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(255))
    file_size_bytes: Mapped[int | None] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    uploaded_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    user: Mapped["User"] = relationship(back_populates="contracts")
    file: Mapped["ContractFile | None"] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="contract", cascade="all, delete-orphan", passive_deletes=True,
        order_by="Analysis.created_at.desc()",
    )


class ContractFile(Base):
    """Contenu du fichier déposé. Table séparée : il n'est lu qu'au téléchargement, jamais avec les listes."""
    __tablename__ = "contract_files"

    contract_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("contracts.id", ondelete="CASCADE"), primary_key=True)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
