"""Dépendances injectées dans les routes : session BDD, utilisateur authentifié, contrôle des rôles."""
import ipaddress
import uuid
from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends, Query, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import LawyerProfile, User

# tokenUrl : la route de connexion OAuth2 (bouton « Authorize » de Swagger)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/token", auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def client_ip(request: Request) -> str | None:
    """Adresse du visiteur. Derrière un proxy, uvicorn la lit dans X-Forwarded-For (FORWARDED_ALLOW_IPS) :
    cet en-tête peut être falsifié, on n'accepte donc qu'une vraie adresse IP."""
    try:
        return str(ipaddress.ip_address(request.client.host)) if request.client else None
    except ValueError:
        return None


ClientIP = Annotated[str | None, Depends(client_ip)]


def get_current_user(db: DbSession, token: Annotated[str | None, Depends(oauth2_scheme)]) -> User:
    if not token:
        raise AuthenticationError()
    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise AuthenticationError("Token invalide ou expiré.") from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Compte introuvable ou désactivé.")
    # Le rôle vient de la base, pas du token : un changement de rôle s'applique immédiatement.
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[[User], User]:
    def checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise PermissionDeniedError("Accès réservé : " + ", ".join(roles) + ".")
        return user
    return checker


def require_approved_lawyer(user: CurrentUser, db: DbSession) -> User:
    if user.role != "juriste":
        raise PermissionDeniedError("Accès réservé aux juristes.")
    profile = db.get(LawyerProfile, user.id)
    if profile is None or profile.status != "approved":
        raise PermissionDeniedError("Votre compte juriste n'a pas encore été validé par un administrateur.")
    return user


AdminUser = Annotated[User, Depends(require_roles("admin"))]
ClientUser = Annotated[User, Depends(require_roles("client"))]
JuristeUser = Annotated[User, Depends(require_roles("juriste"))]
ApprovedLawyer = Annotated[User, Depends(require_approved_lawyer)]


class Pagination:
    def __init__(self, page: Annotated[int, Query(ge=1, description="Numéro de page")] = 1,
                 size: Annotated[int, Query(ge=1, le=100, description="Éléments par page")] = 20):
        self.page, self.size = page, size


PageParams = Annotated[Pagination, Depends()]
