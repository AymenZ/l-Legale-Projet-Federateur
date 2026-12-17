"""Connexion à PostgreSQL. Le schéma (dont legal_articles) est géré par les migrations Alembic du backend :
le service IA n'a pas de modèles ORM, il utilise des requêtes SQL directes."""
from sqlalchemy import create_engine

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
