"""Modèles SQLAlchemy : voir docs/architecture.md pour l'ERD et le dictionnaire des données."""
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    REAL,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

EMBEDDING_DIM = 1024  # BAAI/bge-m3 (à confirmer par le benchmark de S3)


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


def _updated_at() -> Mapped[datetime]:
    # Mis à jour par le trigger PostgreSQL set_updated_at() (voir la migration 0001).
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('client', 'juriste')", name="role"),
        CheckConstraint("role = 'juriste' OR is_listed = FALSE", name="listed_only_juriste"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_listed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = _updated_at()

    contracts: Mapped[list["Contract"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("source_type IN ('pdf', 'docx', 'text')", name="source_type"),
        CheckConstraint("(source_type = 'text') = (file_path IS NULL)", name="file_path_matches_source"),
        UniqueConstraint("user_id", "content_hash", name="uq_contracts_user_id_content_hash"),
        Index("ix_contracts_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(10), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(255))
    file_path: Mapped[str | None] = mapped_column(String(500))
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    uploaded_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = _updated_at()

    user: Mapped[User] = relationship(back_populates="contracts")
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="contract", cascade="all, delete-orphan", passive_deletes=True
    )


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

    id: Mapped[uuid.UUID] = _uuid_pk()
    contract_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False
    )
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="pending")
    global_risk_level: Mapped[str | None] = mapped_column(String(10))
    needs_professional: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    llm_model: Mapped[str | None] = mapped_column(String(100))
    embedding_model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    raw_output: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = _updated_at()

    contract: Mapped[Contract] = relationship(back_populates="analyses")
    clauses: Mapped[list["ClauseAnalysis"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ClauseAnalysis.position",
    )


class ClauseAnalysis(Base):
    """Verdict par clause. Trace immuable : pas de updated_at."""

    __tablename__ = "clause_analyses"
    __table_args__ = (
        CheckConstraint("status IN ('conforme', 'non_conforme', 'a_verifier')", name="status"),
        CheckConstraint("risk_level IN ('faible', 'moyen', 'eleve')", name="risk_level"),
        CheckConstraint(
            "confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1", name="confidence_score"
        ),
        UniqueConstraint("analysis_id", "position", name="uq_clause_analyses_analysis_id_position"),
        Index("ix_clause_analyses_analysis_id", "analysis_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(15), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_correction: Mapped[str | None] = mapped_column(Text)
    confidence_score: Mapped[float | None] = mapped_column(REAL)
    created_at: Mapped[datetime] = _created_at()

    analysis: Mapped[Analysis] = relationship(back_populates="clauses")
    sources: Mapped[list["ClauseSource"]] = relationship(
        back_populates="clause", cascade="all, delete-orphan", passive_deletes=True
    )


class LegalArticle(Base):
    """Corpus du RAG : articles du Code du travail."""

    __tablename__ = "legal_articles"
    __table_args__ = (
        CheckConstraint("legal_status IN ('en_vigueur', 'abroge')", name="legal_status"),
        Index(
            "ix_legal_articles_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Recherche plein texte en français (migration 0002)
        Index("ix_legal_articles_content_fts", text("to_tsvector('french', content)"), postgresql_using="gin"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    article_ref: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    code_name: Mapped[str] = mapped_column(
        String(100), nullable=False, server_default="Code du travail"
    )
    section_title: Mapped[str | None] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    legal_status: Mapped[str] = mapped_column(String(15), nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = _updated_at()


class ClauseSource(Base):
    """Table de jonction clause <-> article cité. Trace immuable : pas de updated_at."""

    __tablename__ = "clause_sources"
    __table_args__ = (
        UniqueConstraint(
            "clause_analysis_id", "article_id", name="uq_clause_sources_clause_analysis_id_article_id"
        ),
        Index("ix_clause_sources_article_id", "article_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    clause_analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clause_analyses.id", ondelete="CASCADE"), nullable=False
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("legal_articles.id", ondelete="RESTRICT"), nullable=False
    )
    extract: Mapped[str] = mapped_column(Text, nullable=False)
    retrieval_score: Mapped[float | None] = mapped_column(REAL)
    created_at: Mapped[datetime] = _created_at()

    clause: Mapped[ClauseAnalysis] = relationship(back_populates="sources")
    article: Mapped[LegalArticle] = relationship()
