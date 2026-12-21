"""Authentification : inscription, connexion OAuth2 (mot de passe), rafraîchissement, déconnexion."""
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import ClientIP, CurrentUser, DbSession
from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.schemas.auth import RefreshRequest, RegisterRequest, TokenResponse
from app.schemas.common import ErrorResponse
from app.schemas.user import UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post(
    "/register", response_model=UserOut, status_code=status.HTTP_201_CREATED,
    summary="Créer un compte (client ou juriste)",
    description="Un juriste est créé « en attente » : un administrateur doit le valider. "
                "Mot de passe : au moins 10 caractères, une lettre et un chiffre.",
    responses={409: {"model": ErrorResponse, "description": "E-mail déjà utilisé"}},
)
def register(data: RegisterRequest, db: DbSession, ip: ClientIP):
    return auth_service.register(db, data, ip)


REFRESH_COOKIE = "ilegale_refresh"
COOKIE_PATH = f"{settings.api_v1_prefix}/auth"  # le cookie n'est envoyé qu'aux routes d'authentification


def _set_refresh_cookie(response: Response, token: str) -> None:
    """Refresh token en cookie httpOnly : illisible par le JavaScript de la page (protection contre le vol
    par XSS). SameSite=Strict : jamais envoyé depuis un autre site. Secure (HTTPS) en production."""
    response.set_cookie(
        REFRESH_COOKIE, token, max_age=settings.refresh_token_expire_days * 86400, path=COOKIE_PATH,
        httponly=True, secure=settings.is_production, samesite="strict",
    )


def _refresh_token_from(data: RefreshRequest | None, request: Request) -> str:
    token = (data.refresh_token if data else None) or request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise AuthenticationError("Refresh token manquant.")
    return token


@router.post(
    "/token", response_model=TokenResponse, summary="Se connecter (OAuth2, flux mot de passe)",
    description="Formulaire OAuth2 : `username` = e-mail, `password`. Renvoie un token d'accès JWT (15 min) "
                "et un refresh token (7 jours), aussi déposé dans un cookie httpOnly pour le frontend. "
                "Après 5 échecs en 15 min, le compte est bloqué temporairement (429).",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request, response: Response,
          db: DbSession, ip: ClientIP):
    tokens = auth_service.login(db, form.username, form.password, ip, request.headers.get("user-agent"))
    _set_refresh_cookie(response, tokens.refresh_token)
    return tokens


@router.post(
    "/refresh", response_model=TokenResponse, summary="Renouveler les tokens",
    description="Échange un refresh token (corps JSON, ou cookie httpOnly pour le frontend) contre une nouvelle "
                "paire. L'ancien est révoqué (rotation) ; réutiliser un refresh token déjà échangé révoque toute la "
                "session.",
    responses={401: {"model": ErrorResponse}},
)
def refresh(request: Request, response: Response, db: DbSession, ip: ClientIP,
            data: Annotated[RefreshRequest | None, Body()] = None):
    tokens = auth_service.refresh(db, _refresh_token_from(data, request), ip, request.headers.get("user-agent"))
    _set_refresh_cookie(response, tokens.refresh_token)
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Se déconnecter",
             description="Révoque la session liée au refresh token (corps JSON ou cookie) et efface le cookie.")
def logout(request: Request, response: Response, user: CurrentUser, db: DbSession, ip: ClientIP,
           data: Annotated[RefreshRequest | None, Body()] = None):
    token = (data.refresh_token if data else None) or request.cookies.get(REFRESH_COOKIE)
    if token:
        auth_service.logout(db, token, user, ip)
    response.delete_cookie(REFRESH_COOKIE, path=COOKIE_PATH)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT, summary="Se déconnecter de tous les appareils")
def logout_all(response: Response, user: CurrentUser, db: DbSession):
    auth_service.revoke_all_sessions(db, user.id)
    db.commit()
    response.delete_cookie(REFRESH_COOKIE, path=COOKIE_PATH)
