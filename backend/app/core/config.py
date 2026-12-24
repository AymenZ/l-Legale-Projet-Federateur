"""Configuration de l'API, lue depuis le fichier .env à la racine du dépôt (jamais de secret dans le code)."""
from functools import cached_property
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

ROOT_DIR = Path(__file__).resolve().parents[3]  # racine du dépôt
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    # --- Application ---
    environment: str = "development"  # development | test | production
    project_name: str = "I-Légale API"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"  # liste séparée par des virgules

    # --- Base de données ---
    postgres_user: str = "postgres"
    postgres_password: str
    postgres_db: str = "federateur_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # --- Sécurité / authentification ---
    secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    login_max_failures_per_account: int = 5  # sur la fenêtre ci-dessous
    login_max_failures_per_ip: int = 20
    login_window_minutes: int = 15

    # --- Fichiers déposés ---
    upload_dir: Path = BACKEND_DIR / "storage" / "uploads"
    max_upload_mb: int = 10
    max_contract_chars: int = 60_000

    # --- Service IA (ai-service/) ---
    ai_service_url: str = "http://127.0.0.1:8001"
    ai_service_token: str = Field(min_length=16)  # secret partagé backend <-> service IA
    ai_service_timeout_s: float = 600.0  # contrat complet en tâche de fond
    ai_sync_timeout_s: float = 120.0  # analyse synchrone (texte court)
    ai_sync_max_chars: int = 4_000  # au-delà, l'analyse synchrone est refusée (utiliser la tâche de fond)

    @field_validator("secret_key", "ai_service_token")
    @classmethod
    def _no_placeholder_secret(cls, v: str) -> str:
        if v.startswith("change_this"):
            raise ValueError("valeur d'exemple de .env.example : générer un vrai secret (voir .env.example)")
        return v

    @cached_property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def database_url(self) -> URL:
        # URL.create échappe correctement les caractères spéciaux du mot de passe.
        return URL.create(
            "postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
