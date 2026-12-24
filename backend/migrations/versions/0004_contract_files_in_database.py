"""Fichiers déposés stockés en base (contract_files) au lieu du disque du serveur

Un hébergeur cloud efface le disque à chaque redémarrage : tout l'état doit être dans PostgreSQL.
Les fichiers présents dans backend/storage/uploads sont copiés en base ; les originaux ne sont pas supprimés.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-24
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.core.config import BACKEND_DIR

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPLOADS = BACKEND_DIR / "storage" / "uploads"
PATH_CHECK = "ck_contracts_file_path_matches_source"


def upgrade() -> None:
    files = op.create_table(
        "contract_files",
        sa.Column("contract_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.PrimaryKeyConstraint("contract_id", name="pk_contract_files"),
        sa.ForeignKeyConstraint(["contract_id"], ["contracts.id"], name="fk_contract_files_contract_id_contracts",
                                ondelete="CASCADE"),
    )
    conn = op.get_bind()
    for contract_id, path in conn.execute(sa.text("SELECT id, file_path FROM contracts WHERE file_path IS NOT NULL")).all():
        source = UPLOADS / path
        if source.is_file():
            conn.execute(files.insert().values(contract_id=contract_id, content=source.read_bytes()))
    op.drop_constraint(op.f(PATH_CHECK), "contracts", type_="check")
    op.drop_column("contracts", "file_path")


def downgrade() -> None:
    # Les fichiers déposés depuis cette migration sont perdus ; le texte extrait des contrats est conservé.
    op.add_column("contracts", sa.Column("file_path", sa.String(500), nullable=True))
    op.execute("UPDATE contracts SET file_path = 'perdu/' || id WHERE source_type <> 'text'")
    op.create_check_constraint(op.f(PATH_CHECK), "contracts", "(source_type = 'text') = (file_path IS NULL)")
    op.drop_table("contract_files")
