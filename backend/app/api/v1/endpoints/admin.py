"""Administration (rôle admin) : comptes, validation des juristes, statistiques, journal d'audit."""
import uuid
from typing import Literal

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, ClientIP, DbSession, PageParams
from app.schemas.admin import AdminUserUpdate, AuditLogOut, LawyerReview, StatsOut
from app.schemas.common import ErrorResponse, Page
from app.schemas.user import UserOut
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/users", response_model=Page[UserOut], summary="Lister les utilisateurs")
def list_users(admin: AdminUser, db: DbSession, p: PageParams,
               role: Literal["client", "juriste", "admin"] | None = None, is_active: bool | None = None,
               lawyer_status: Literal["pending", "approved", "rejected", "suspended"] | None = None,
               search: str | None = Query(None, max_length=100, description="Recherche sur l'e-mail ou le nom")):
    items, total = admin_service.list_users(db, role=role, is_active=is_active, lawyer_status=lawyer_status,
                                            search=search, page=p.page, size=p.size)
    return Page(items=items, total=total, page=p.page, size=p.size)


@router.get("/users/{user_id}", response_model=UserOut, summary="Détail d'un utilisateur",
            responses={404: {"model": ErrorResponse}})
def get_user(user_id: uuid.UUID, admin: AdminUser, db: DbSession):
    return admin_service.get_user(db, user_id)


@router.patch("/users/{user_id}", response_model=UserOut, summary="Activer / désactiver un compte, changer son rôle",
              description="Désactiver un compte ou changer son rôle révoque ses sessions. Un admin ne peut pas se "
                          "désactiver lui-même, et le dernier admin actif ne peut pas être retiré.")
def update_user(user_id: uuid.UUID, data: AdminUserUpdate, admin: AdminUser, db: DbSession, ip: ClientIP):
    return admin_service.update_user(db, admin, user_id, data, ip)


@router.post("/lawyers/{user_id}/review", response_model=UserOut, summary="Valider, refuser ou suspendre un juriste")
def review_lawyer(user_id: uuid.UUID, data: LawyerReview, admin: AdminUser, db: DbSession, ip: ClientIP):
    return admin_service.review_lawyer(db, admin, user_id, data, ip)


@router.get("/stats", response_model=StatsOut, summary="Statistiques d'utilisation")
def stats(admin: AdminUser, db: DbSession):
    return admin_service.stats(db)


@router.get("/audit-logs", response_model=Page[AuditLogOut], summary="Journal d'audit")
def audit_logs(admin: AdminUser, db: DbSession, p: PageParams,
               action: str | None = Query(None, max_length=60, description="Préfixe, ex. « auth. »"),
               actor_id: uuid.UUID | None = None):
    items, total = admin_service.audit_logs(db, action=action, actor_id=actor_id, page=p.page, size=p.size)
    return Page(items=items, total=total, page=p.page, size=p.size)
