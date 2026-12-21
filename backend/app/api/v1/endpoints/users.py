"""Compte de l'utilisateur connecté."""
from fastapi import APIRouter, status

from app.api.deps import ClientIP, CurrentUser, DbSession
from app.schemas.auth import AccountDeleteRequest, PasswordChangeRequest
from app.schemas.user import UserOut, UserUpdate
from app.services import auth_service, user_service

router = APIRouter(prefix="/users", tags=["Mon compte"])


@router.get("/me", response_model=UserOut, summary="Mon profil")
def me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserOut, summary="Modifier mon profil")
def update_me(data: UserUpdate, user: CurrentUser, db: DbSession):
    return user_service.update_me(db, user, data)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT, summary="Changer mon mot de passe",
             description="Toutes les sessions ouvertes sont révoquées : il faut se reconnecter.")
def change_password(data: PasswordChangeRequest, user: CurrentUser, db: DbSession, ip: ClientIP):
    auth_service.change_password(db, user, data.current_password, data.new_password, ip)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer mon compte (RGPD)",
               description="Supprime définitivement le compte et toutes ses données (contrats, fichiers, analyses). "
                           "Confirmation par le mot de passe.")
def delete_me(data: AccountDeleteRequest, user: CurrentUser, db: DbSession, ip: ClientIP):
    user_service.delete_account(db, user, data.password, ip)
