"""Santé du service (sans authentification ; ne révèle aucune donnée)."""
from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import DbSession
from app.services import ai_client

router = APIRouter(tags=["Système"])


@router.get("/health", summary="État de l'API, de la base et du service IA")
def health(db: DbSession):
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "indisponible"
    return {"status": "ok" if database == "ok" else "degraded", "database": database,
            "ai_service": "ok" if ai_client.health() else "indisponible"}
