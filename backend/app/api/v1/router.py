"""Assemble toutes les routes de l'API v1 (préfixe /api/v1)."""
from fastapi import APIRouter

from app.api.v1.endpoints import admin, analyses, auth, contracts, health, lawyers, users

api_router = APIRouter()
for module in (health, auth, users, contracts, analyses, lawyers, admin):
    api_router.include_router(module.router)
