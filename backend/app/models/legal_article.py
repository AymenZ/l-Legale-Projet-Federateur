"""Corpus du RAG : articles du Code du travail (alimenté par ai-service/scripts/ingest_corpus.py)."""
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, Date, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models._columns import created_at, updated_at, uuid_pk

EMBEDDING_DIM = 1024  # BAAI/bge-m3


class LegalArticle(Base):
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

    id: Mapped[uuid.UUID] = uuid_pk()
    article_ref: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    code_name: Mapped[str] = mapped_column(String(100), nullable=False, server_default="Code du travail")
    section_title: Mapped[str | None] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    legal_status: Mapped[str] = mapped_column(String(15), nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()
