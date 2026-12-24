"""Résultats de la brique IA : analyse d'un contrat, verdict par clause, articles cités."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    REAL,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._columns import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from app.models.contract import Contract
    from app.models.legal_article import LegalArticle
    from app.models.sharing import AnalysisShare, Annotation


class Analysis(Base):
    __tablename__ = "analyses"
    __table_args__ = (
        CheckConstraint("mode IN ('client', 'pro')", name="mode"),
        CheckConstraint("status IN ('pending', 'success', 'failed')", name="status"),
        CheckConstraint(
            "global_risk_level IS NULL OR global_risk_level IN ('faible', 'moyen', 'eleve')",
            name="global_risk_level",
        ),
        CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="latency_ms"),
        Index("ix_analyses_contract_id", "contract_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    contract_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="pending")
    global_risk_level: Mapped[str | None] = mapped_column(String(10))
    needs_professional: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    llm_model: Mapped[str | None] = mapped_column(String(100))
    embedding_model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    raw_output: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    contract: Mapped["Contract"] = relationship(back_populates="analyses")
    clauses: Mapped[list["ClauseAnalysis"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True,
        order_by="ClauseAnalysis.position",
    )
    shares: Mapped[list["AnalysisShare"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True
    )
    annotations: Mapped[list["Annotation"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True,
        order_by="Annotation.created_at",
    )


class ClauseAnalysis(Base):
    """Verdict par clause. Trace immuable : pas de updated_at."""

    __tablename__ = "clause_analyses"
    __table_args__ = (
        CheckConstraint("status IN ('conforme', 'non_conforme', 'a_verifier')", name="status"),
        CheckConstraint("risk_level IN ('faible', 'moyen', 'eleve')", name="risk_level"),
        CheckConstraint("confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1", name="confidence_score"),
        CheckConstraint(
            "comparison IS NULL OR comparison IN ('respecte', 'contredit', 'non_precise', 'aucune_regle')",
            name="comparison",
        ),
        UniqueConstraint("analysis_id", "position", name="uq_clause_analyses_analysis_id_position"),
        Index("ix_clause_analyses_analysis_id", "analysis_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str | None] = mapped_column(String(255))
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(15), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_correction: Mapped[str | None] = mapped_column(Text)
    rule_quote: Mapped[str | None] = mapped_column(Text)
    clause_value: Mapped[str | None] = mapped_column(Text)
    comparison: Mapped[str | None] = mapped_column(String(15))
    confidence_score: Mapped[float | None] = mapped_column(REAL)
    created_at: Mapped[datetime] = created_at()

    analysis: Mapped[Analysis] = relationship(back_populates="clauses")
    sources: Mapped[list["ClauseSource"]] = relationship(
        back_populates="clause", cascade="all, delete-orphan", passive_deletes=True
    )


class ClauseSource(Base):
    """Table de jonction clause <-> article cité. Trace immuable : pas de updated_at."""

    __tablename__ = "clause_sources"
    __table_args__ = (
        UniqueConstraint("clause_analysis_id", "article_id", name="uq_clause_sources_clause_analysis_id_article_id"),
        Index("ix_clause_sources_article_id", "article_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    clause_analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clause_analyses.id", ondelete="CASCADE"), nullable=False
    )
    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("legal_articles.id", ondelete="RESTRICT"), nullable=False)
    extract: Mapped[str] = mapped_column(Text, nullable=False)
    retrieval_score: Mapped[float | None] = mapped_column(REAL)
    created_at: Mapped[datetime] = created_at()

    clause: Mapped[ClauseAnalysis] = relationship(back_populates="sources")
    article: Mapped["LegalArticle"] = relationship()
