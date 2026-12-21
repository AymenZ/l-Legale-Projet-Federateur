"""Collaboration client <-> juriste : partage d'une analyse et annotations du juriste."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._columns import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from app.models.analysis import Analysis
    from app.models.user import User


class AnalysisShare(Base):
    """Un client donne à UN juriste l'accès en lecture (et en annotation) à une de ses analyses."""

    __tablename__ = "analysis_shares"
    __table_args__ = (
        UniqueConstraint("analysis_id", "lawyer_id", name="uq_analysis_shares_analysis_id_lawyer_id"),
        Index("ix_analysis_shares_lawyer_id", "lawyer_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    lawyer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = created_at()

    analysis: Mapped["Analysis"] = relationship(back_populates="shares")
    lawyer: Mapped["User"] = relationship()


class Annotation(Base):
    """Avis d'un juriste sur une analyse, ou sur une clause précise de cette analyse."""

    __tablename__ = "annotations"
    __table_args__ = (
        CheckConstraint("decision IS NULL OR decision IN ('valide', 'conteste')", name="decision"),
        Index("ix_annotations_analysis_id", "analysis_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    clause_analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("clause_analyses.id", ondelete="CASCADE")
    )
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    decision: Mapped[str | None] = mapped_column(String(15))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    analysis: Mapped["Analysis"] = relationship(back_populates="annotations")
    author: Mapped["User"] = relationship()
