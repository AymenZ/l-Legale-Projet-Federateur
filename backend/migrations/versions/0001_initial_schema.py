"""Schéma initial : users, contracts, analyses, clause_analyses, legal_articles, clause_sources

Revision ID: 0001
Revises:
Create Date: 2026-12-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Doit rester identique à EMBEDDING_DIM dans app/models.py au moment de cette migration.
EMBEDDING_DIM = 1024

UUID_PK = dict(server_default=sa.text("gen_random_uuid()"))
NOW = sa.text("now()")
UPDATABLE_TABLES = ("users", "contracts", "analyses", "legal_articles")


def upgrade() -> None:
    # Extensions (déjà activées par database/init.sql en Docker ; idempotent ailleurs).
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    # Trigger commun : met à jour updated_at à chaque UPDATE.
    op.execute(
        """
        CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("is_listed", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint("role IN ('client', 'juriste')", name="ck_users_role"),
        sa.CheckConstraint(
            "role = 'juriste' OR is_listed = FALSE", name="ck_users_listed_only_juriste"
        ),
    )

    op.create_table(
        "contracts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("source_type", sa.String(10), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=True),
        sa.Column("file_path", sa.String(500), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_contracts"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_contracts_user_id_users", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("user_id", "content_hash", name="uq_contracts_user_id_content_hash"),
        sa.CheckConstraint("source_type IN ('pdf', 'docx', 'text')", name="ck_contracts_source_type"),
        sa.CheckConstraint(
            "(source_type = 'text') = (file_path IS NULL)",
            name="ck_contracts_file_path_matches_source",
        ),
    )
    op.create_index("ix_contracts_user_id", "contracts", ["user_id"])

    op.create_table(
        "analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("contract_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="pending"),
        sa.Column("global_risk_level", sa.String(10), nullable=True),
        sa.Column("needs_professional", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")),
        sa.Column("llm_model", sa.String(100), nullable=True),
        sa.Column("embedding_model", sa.String(100), nullable=True),
        sa.Column("prompt_version", sa.String(50), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("raw_output", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_analyses"),
        sa.ForeignKeyConstraint(
            ["contract_id"], ["contracts.id"], name="fk_analyses_contract_id_contracts", ondelete="CASCADE"
        ),
        sa.CheckConstraint("mode IN ('client', 'pro')", name="ck_analyses_mode"),
        sa.CheckConstraint("status IN ('pending', 'success', 'failed')", name="ck_analyses_status"),
        sa.CheckConstraint(
            "global_risk_level IS NULL OR global_risk_level IN ('faible', 'moyen', 'eleve')",
            name="ck_analyses_global_risk_level",
        ),
        sa.CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="ck_analyses_latency_ms"),
    )
    op.create_index("ix_analyses_contract_id", "analyses", ["contract_id"])

    op.create_table(
        "clause_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("clause_text", sa.Text(), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("risk_level", sa.String(10), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("suggested_correction", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.REAL(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_clause_analyses"),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["analyses.id"], name="fk_clause_analyses_analysis_id_analyses", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("analysis_id", "position", name="uq_clause_analyses_analysis_id_position"),
        sa.CheckConstraint(
            "status IN ('conforme', 'non_conforme', 'a_verifier')", name="ck_clause_analyses_status"
        ),
        sa.CheckConstraint(
            "risk_level IN ('faible', 'moyen', 'eleve')", name="ck_clause_analyses_risk_level"
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1",
            name="ck_clause_analyses_confidence_score",
        ),
    )
    op.create_index("ix_clause_analyses_analysis_id", "clause_analyses", ["analysis_id"])

    op.create_table(
        "legal_articles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("article_ref", sa.String(30), nullable=False),
        sa.Column("code_name", sa.String(100), nullable=False, server_default="Code du travail"),
        sa.Column("section_title", sa.String(255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("legal_status", sa.String(15), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("embedding", Vector(EMBEDDING_DIM), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_legal_articles"),
        sa.UniqueConstraint("article_ref", name="uq_legal_articles_article_ref"),
        sa.CheckConstraint(
            "legal_status IN ('en_vigueur', 'abroge')", name="ck_legal_articles_legal_status"
        ),
    )
    op.create_index(
        "ix_legal_articles_embedding_hnsw",
        "legal_articles",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )

    op.create_table(
        "clause_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, **UUID_PK),
        sa.Column("clause_analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("article_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extract", sa.Text(), nullable=False),
        sa.Column("retrieval_score", sa.REAL(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_clause_sources"),
        sa.ForeignKeyConstraint(
            ["clause_analysis_id"],
            ["clause_analyses.id"],
            name="fk_clause_sources_clause_analysis_id_clause_analyses",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["article_id"],
            ["legal_articles.id"],
            name="fk_clause_sources_article_id_legal_articles",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "clause_analysis_id", "article_id", name="uq_clause_sources_clause_analysis_id_article_id"
        ),
    )
    op.create_index("ix_clause_sources_article_id", "clause_sources", ["article_id"])

    for table in UPDATABLE_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_set_updated_at BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )


def downgrade() -> None:
    for table in UPDATABLE_TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_set_updated_at ON {table}")
    op.drop_table("clause_sources")
    op.drop_table("legal_articles")
    op.drop_table("clause_analyses")
    op.drop_table("analyses")
    op.drop_table("contracts")
    op.drop_table("users")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")
    # Les extensions vector et pgcrypto sont volontairement conservées.
