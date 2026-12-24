"""Index plein texte (français) sur legal_articles.content, pour la recherche hybride du service IA

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Index GIN sur l'expression utilisée par les requêtes plein texte : sans lui, PostgreSQL
    # recalcule to_tsvector de chaque article à chaque recherche (~2,5 s par clause).
    op.execute(
        "CREATE INDEX ix_legal_articles_content_fts ON legal_articles "
        "USING gin (to_tsvector('french', content))"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_legal_articles_content_fts")
