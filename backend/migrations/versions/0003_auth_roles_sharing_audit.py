"""Authentification, rôle admin, profils de juristes, partage d'analyses, annotations, audit

- users : rôle « admin », is_active, last_login_at ; is_listed déplacé dans lawyer_profiles
- lawyer_profiles : validation des juristes par un admin, annuaire (US-08)
- refresh_tokens, login_attempts : sessions et limitation de la force brute
- analysis_shares, annotations : collaboration client <-> juriste
- audit_logs : journal des actions sensibles
- contracts.file_size_bytes ; clause_analyses : titre et raisonnement du LLM (prompt v3)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UUID_PK = dict(server_default=sa.text("gen_random_uuid()"))
NOW = sa.text("now()")
UUID = postgresql.UUID(as_uuid=True)
TABLES_0001 = ("users", "contracts", "analyses", "clause_analyses", "legal_articles")


def _rename_check_constraints(to_clean: bool) -> None:
    """Les migrations 0001-0002 ont créé des contraintes CHECK au nom doublé par la convention de
    nommage (« ck_users_ck_users_role »). On les renomme en « ck_users_role » (et inversement au retour)."""
    conn = op.get_bind()
    rows = conn.execute(sa.text(
        "SELECT conrelid::regclass::text AS tbl, conname FROM pg_constraint WHERE contype = 'c'"
    )).all()
    for tbl, name in rows:
        if tbl not in TABLES_0001:
            continue
        doubled = name.startswith(f"ck_{tbl}_ck_{tbl}_")
        if to_clean and doubled:
            new = name[len(f"ck_{tbl}_"):]
        elif not to_clean and not doubled and name.startswith(f"ck_{tbl}_"):
            new = f"ck_{tbl}_{name}"
        else:
            continue
        op.execute(f'ALTER TABLE {tbl} RENAME CONSTRAINT "{name}" TO "{new}"')


def upgrade() -> None:
    _rename_check_constraints(to_clean=True)
    # Les noms sont désormais définitifs : op.f() empêche la convention de les préfixer à nouveau.

    # ---------------------------------------------------------------- users
    op.drop_constraint(op.f("ck_users_role"), "users", type_="check")
    op.create_check_constraint(op.f("ck_users_role"), "users", "role IN ('client', 'juriste', 'admin')")
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("TRUE")))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))

    # ---------------------------------------------------------------- lawyer_profiles
    op.create_table(
        "lawyer_profiles",
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("status", sa.String(15), nullable=False, server_default="pending"),
        sa.Column("specialty", sa.String(150), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("is_listed", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")),
        sa.Column("reviewed_by_id", UUID, nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("user_id", name="pk_lawyer_profiles"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_lawyer_profiles_user_id_users", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["reviewed_by_id"], ["users.id"], name="fk_lawyer_profiles_reviewed_by_id_users", ondelete="SET NULL"
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'suspended')", name=op.f("ck_lawyer_profiles_status")
        ),
        sa.CheckConstraint(
            "is_listed = FALSE OR status = 'approved'", name=op.f("ck_lawyer_profiles_listed_only_if_approved")
        ),
    )
    # Reprise des données : les juristes existants sont considérés comme validés.
    op.execute(
        "INSERT INTO lawyer_profiles (user_id, status, is_listed) "
        "SELECT id, 'approved', is_listed FROM users WHERE role = 'juriste'"
    )
    op.drop_constraint(op.f("ck_users_listed_only_juriste"), "users", type_="check")
    op.drop_column("users", "is_listed")

    # ---------------------------------------------------------------- refresh_tokens / login_attempts
    op.create_table(
        "refresh_tokens",
        sa.Column("id", UUID, nullable=False, **UUID_PK),
        sa.Column("user_id", UUID, nullable=False),
        sa.Column("family_id", UUID, nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_refresh_tokens"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_refresh_tokens_user_id_users", ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_token_hash"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "login_attempts",
        sa.Column("id", UUID, nullable=False, **UUID_PK),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_login_attempts"),
    )
    op.create_index("ix_login_attempts_email_created_at", "login_attempts", ["email", "created_at"])
    op.create_index("ix_login_attempts_ip_created_at", "login_attempts", ["ip", "created_at"])

    # ---------------------------------------------------------------- contracts / clause_analyses
    op.add_column("contracts", sa.Column("file_size_bytes", sa.Integer(), nullable=True))
    op.create_check_constraint(op.f("ck_contracts_file_size_bytes"), "contracts", "file_size_bytes IS NULL OR file_size_bytes > 0"
    )
    op.add_column("clause_analyses", sa.Column("title", sa.String(255), nullable=True))
    op.add_column("clause_analyses", sa.Column("rule_quote", sa.Text(), nullable=True))
    op.add_column("clause_analyses", sa.Column("clause_value", sa.Text(), nullable=True))
    op.add_column("clause_analyses", sa.Column("comparison", sa.String(15), nullable=True))
    op.create_check_constraint(op.f("ck_clause_analyses_comparison"), "clause_analyses",
        "comparison IS NULL OR comparison IN ('respecte', 'contredit', 'non_precise', 'aucune_regle')",
    )

    # ---------------------------------------------------------------- analysis_shares / annotations
    op.create_table(
        "analysis_shares",
        sa.Column("id", UUID, nullable=False, **UUID_PK),
        sa.Column("analysis_id", UUID, nullable=False),
        sa.Column("lawyer_id", UUID, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_shares"),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["analyses.id"], name="fk_analysis_shares_analysis_id_analyses", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["lawyer_id"], ["users.id"], name="fk_analysis_shares_lawyer_id_users", ondelete="CASCADE"),
        sa.UniqueConstraint("analysis_id", "lawyer_id", name="uq_analysis_shares_analysis_id_lawyer_id"),
    )
    op.create_index("ix_analysis_shares_lawyer_id", "analysis_shares", ["lawyer_id"])

    op.create_table(
        "annotations",
        sa.Column("id", UUID, nullable=False, **UUID_PK),
        sa.Column("analysis_id", UUID, nullable=False),
        sa.Column("clause_analysis_id", UUID, nullable=True),
        sa.Column("author_id", UUID, nullable=False),
        sa.Column("decision", sa.String(15), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_annotations"),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["analyses.id"], name="fk_annotations_analysis_id_analyses", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["clause_analysis_id"], ["clause_analyses.id"],
            name="fk_annotations_clause_analysis_id_clause_analyses", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], name="fk_annotations_author_id_users", ondelete="CASCADE"),
        sa.CheckConstraint("decision IS NULL OR decision IN ('valide', 'conteste')", name=op.f("ck_annotations_decision")),
    )
    op.create_index("ix_annotations_analysis_id", "annotations", ["analysis_id"])

    # ---------------------------------------------------------------- audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", UUID, nullable=False, **UUID_PK),
        sa.Column("actor_id", UUID, nullable=True),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("target_type", sa.String(40), nullable=True),
        sa.Column("target_id", UUID, nullable=True),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.PrimaryKeyConstraint("id", name="pk_audit_logs"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_audit_logs_actor_id_users", ondelete="SET NULL"),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])

    # updated_at automatique sur les nouvelles tables modifiables (fonction créée en 0001)
    for table in ("lawyer_profiles", "annotations"):
        op.execute(
            f"CREATE TRIGGER trg_{table}_set_updated_at BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )


def downgrade() -> None:
    for table in ("lawyer_profiles", "annotations"):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_set_updated_at ON {table}")
    op.drop_table("audit_logs")
    op.drop_table("annotations")
    op.drop_table("analysis_shares")
    op.drop_constraint(op.f("ck_clause_analyses_comparison"), "clause_analyses", type_="check")
    for col in ("comparison", "clause_value", "rule_quote", "title"):
        op.drop_column("clause_analyses", col)
    op.drop_constraint(op.f("ck_contracts_file_size_bytes"), "contracts", type_="check")
    op.drop_column("contracts", "file_size_bytes")
    op.drop_table("login_attempts")
    op.drop_table("refresh_tokens")

    op.add_column("users", sa.Column("is_listed", sa.Boolean(), nullable=False, server_default=sa.text("FALSE")))
    op.execute(
        "UPDATE users u SET is_listed = lp.is_listed FROM lawyer_profiles lp WHERE lp.user_id = u.id"
    )
    op.drop_table("lawyer_profiles")
    op.execute("DELETE FROM users WHERE role = 'admin'")
    op.drop_constraint(op.f("ck_users_role"), "users", type_="check")
    op.create_check_constraint(op.f("ck_users_role"), "users", "role IN ('client', 'juriste')")
    op.create_check_constraint(op.f("ck_users_listed_only_juriste"), "users", "role = 'juriste' OR is_listed = FALSE")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "is_active")
    _rename_check_constraints(to_clean=False)
