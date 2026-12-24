"""Fixtures de test : base PostgreSQL dédiée (federateur_test), migrée par Alembic, vidée entre chaque
test ; service IA simulé (aucun GPU nécessaire) ; dossier de fichiers temporaire.

Prérequis : `docker compose up -d` (le conteneur PostgreSQL doit tourner)."""
import os
import secrets

# AVANT tout import de l'application. TEST_POSTGRES_DB permet de lancer plusieurs suites en parallèle.
TEST_DB = os.environ.get("TEST_POSTGRES_DB", "federateur_test")
if not TEST_DB.isidentifier() or "test" not in TEST_DB:
    raise RuntimeError("TEST_POSTGRES_DB doit désigner une base de test : ses tables sont vidées à chaque test.")
os.environ["POSTGRES_DB"] = TEST_DB
os.environ["ENVIRONMENT"] = "test"
# Secrets jetables, tirés au hasard à chaque exécution : aucun secret dans le dépôt ni dans la CI.
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["AI_SERVICE_TOKEN"] = secrets.token_urlsafe(32)

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.core.config import BACKEND_DIR, settings  # noqa: E402

TABLES = ["audit_logs", "annotations", "analysis_shares", "clause_sources", "clause_analyses", "analyses",
          "contracts", "refresh_tokens", "login_attempts", "lawyer_profiles", "users"]
PASSWORD = "MotDePasse2026"


@pytest.fixture(scope="session", autouse=True)
def test_database():
    admin_url = settings.database_url.set(database="postgres")
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB}):
            conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    engine.dispose()
    with create_engine(settings.database_url).begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    with create_engine(settings.database_url).begin() as conn:  # quelques articles pour les citations
        conn.execute(text(
            "INSERT INTO legal_articles (article_ref, content, legal_status) VALUES "
            "('L1221-19', 'Le contrat de travail à durée indéterminée peut comporter une période d''essai dont la "
            "durée maximale est : 1° Pour les ouvriers et les employés, de deux mois.', 'en_vigueur'), "
            "('L3121-27', 'La durée légale de travail effectif des salariés à temps complet est fixée à trente-cinq "
            "heures par semaine.', 'en_vigueur') ON CONFLICT (article_ref) DO NOTHING"))
    yield


@pytest.fixture(autouse=True)
def clean_tables(tmp_path: Path, monkeypatch):
    from app.db.session import engine
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY CASCADE"))
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    yield


FAKE_RESULT = {
    "mode": "client", "global_risk_level": "eleve", "needs_professional": True, "latency_ms": 1234,
    "llm_model": "fake-llm", "embedding_model": "fake-embeddings", "prompt_version": "v3",
    "clauses": [
        {"clause_id": "c1", "title": "Article 1 : Période d'essai", "text_extract": "La période d'essai est de huit mois.",
         "category": "periode_essai", "status": "non_conforme", "risk_level": "eleve",
         "explanation": "Huit mois dépassent le maximum de deux mois pour un employé.",
         "suggested_correction": "Ramener la période d'essai à deux mois.",
         "rule_quote": "1° Pour les ouvriers et les employés, de deux mois", "clause_value": "huit mois",
         "comparison": "contredit",
         "sources": [{"article_ref": "L1221-19", "extract": "Pour les ouvriers et les employés, de deux mois",
                      "retrieval_score": 0.81},
                     {"article_ref": "L9999-99", "extract": "article absent du corpus : ignoré", "retrieval_score": 0.5}]},
        {"clause_id": "c2", "title": "Article 2 : Durée du travail", "text_extract": "35 heures par semaine.",
         "category": "duree_travail", "status": "conforme", "risk_level": "faible",
         "explanation": "Conforme à la durée légale.", "rule_quote": "fixée à trente-cinq heures par semaine",
         "clause_value": "35 heures", "comparison": "respecte",
         "sources": [{"article_ref": "L3121-27", "extract": "trente-cinq heures", "retrieval_score": 0.9}]},
    ],
}

CONTRACT_TEXT = ("Article 1 : Période d'essai\nLa période d'essai est fixée à huit mois pour cette employée.\n"
                 "Article 2 : Durée du travail\nLa durée du travail est de 35 heures par semaine.")


@pytest.fixture(autouse=True)
def fake_ai(monkeypatch):
    """Remplace l'appel HTTP au service IA. `fake_ai.error` permet de simuler une panne."""
    from app.services import ai_client

    class Fake:
        error: Exception | None = None
        calls: list = []

        def __call__(self, text_, mode, timeout_s):
            self.calls.append((text_, mode))
            if self.error:
                raise self.error
            raw = {**FAKE_RESULT, "mode": mode}
            return ai_client.AIResult.model_validate(raw), raw

    fake = Fake()
    fake.calls = []
    monkeypatch.setattr(ai_client, "analyze", fake)
    monkeypatch.setattr(ai_client, "health", lambda: True)
    return fake


@pytest.fixture
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


# --------------------------------------------------------------------------- aides
def register(client, email, role="client", password=PASSWORD, **extra):
    return client.post("/api/v1/auth/register", json={"email": email, "password": password,
                                                       "full_name": "Test " + email.split("@")[0], "role": role, **extra})


def login(client, email, password=PASSWORD):
    return client.post("/api/v1/auth/token", data={"username": email, "password": password})


def auth_headers(client, email, role="client", **extra) -> dict:
    assert register(client, email, role, **extra).status_code == 201
    r = login(client, email)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_admin(email="admin@test.fr") -> None:
    from sqlalchemy import update

    from app.db.session import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        db.execute(update(User).where(User.email == email).values(role="admin"))
        db.commit()


def approve_lawyer(email: str, listed: bool = True) -> None:
    from sqlalchemy import select

    from app.db.session import SessionLocal
    from app.models import LawyerProfile, User
    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.email == email))
        profile = db.get(LawyerProfile, uid)
        profile.status, profile.is_listed = "approved", listed
        db.commit()
