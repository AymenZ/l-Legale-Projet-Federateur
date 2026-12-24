"""Configuration du service IA, lue depuis le fichier .env à la racine du dépôt (partagé avec le backend)."""
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    environment: str = "development"
    ai_service_token: str = Field(min_length=16)  # secret partagé avec le backend (en-tête X-Internal-Token)

    # Base PostgreSQL + pgvector (le service IA lit et alimente la table legal_articles)
    postgres_user: str = "postgres"
    postgres_password: str
    postgres_db: str = "federateur_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # LLM local (Ollama)
    llm_model_name: str = "llama3.1:8b"
    ollama_host: str = "http://127.0.0.1:11434"  # pas "localhost" : sous Windows, l'essai IPv6 coûte ~2 s
    llm_timeout_s: float = 60.0  # la précision prime sur la latence (raisonnement détaillé, modèles plus gros)
    llm_num_ctx: int = 8192  # contexte du LLM : clause + articles complets + raisonnement
    llm_parallel: int = 1  # appels simultanés ; à aligner sur OLLAMA_NUM_PARALLEL côté serveur Ollama

    # Embeddings (la dimension doit correspondre à vector(1024) dans la base)
    embedding_model_name: str = "BAAI/bge-m3"

    # Retrieval
    rag_top_k: int = 5  # articles fournis au LLM (7 en mode juriste)
    rag_candidates: int = 10  # candidats par méthode de recherche (vectorielle et mots-clés) avant fusion
    # Poids de la recherche plein texte dans la fusion (0 = désactivée). Mesuré le 18/12/2026 sur les 16 clauses
    # annotées avec un article attendu : vectoriel seul 15/16 ; fusion 1:1 -> 13/16 ; fusion 1:0,5 -> 15/16.
    # Aucun gain mesuré : désactivée par défaut, à réévaluer sur un jeu de test plus grand.
    rag_keyword_weight: float = 0.0
    article_max_chars: int = 2500  # au-delà, on n'envoie que les passages les plus pertinents de l'article
    min_retrieval_score: float = 0.55  # hors sujet ~0.46, clauses pertinentes 0.63-0.80 (calibré sur 6 requêtes)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
