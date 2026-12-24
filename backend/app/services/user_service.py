"""Compte de l'utilisateur connecté : profil, suppression (droit à l'effacement)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import security
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.models import Contract, User
from app.schemas.user import UserUpdate
from app.services import audit_service, file_storage


def update_me(db: Session, user: User, data: UserUpdate) -> User:
    if data.full_name is not None:
        user.full_name = " ".join(data.full_name.split())
    db.commit()
    db.refresh(user)
    return user


def delete_account(db: Session, user: User, password: str, ip: str | None) -> None:
    """Supprime le compte et TOUTES ses données (contrats, fichiers, analyses, partages, sessions).
    Le journal d'audit garde la trace de la suppression, sans données personnelles."""
    valid, _ = security.verify_password(password, user.hashed_password)
    if not valid:
        raise AuthenticationError("Mot de passe incorrect.")
    if user.role == "admin":
        remaining = db.scalar(select(User.id).where(User.role == "admin", User.is_active.is_(True), User.id != user.id).limit(1))
        if remaining is None:
            raise PermissionDeniedError("Impossible de supprimer le dernier administrateur actif.")
    paths = list(db.scalars(select(Contract.file_path).where(Contract.user_id == user.id, Contract.file_path.is_not(None))))
    user_id, role = user.id, user.role
    db.delete(user)
    audit_service.record(db, "user.delete_account", target_type="user", target_id=user_id, ip=ip, details={"role": role})
    db.commit()
    for path in paths:
        file_storage.delete(path)
