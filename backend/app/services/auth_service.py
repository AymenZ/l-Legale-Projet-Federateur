"""Inscription, connexion (OAuth2 mot de passe), rotation des refresh tokens, déconnexion."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError, PermissionDeniedError, TooManyRequestsError
from app.models import LawyerProfile, LoginAttempt, RefreshToken, User
from app.schemas.auth import RegisterRequest, TokenResponse
from app.services import audit_service

INVALID_CREDENTIALS = "E-mail ou mot de passe incorrect."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_email(email: str) -> str:
    return email.strip().lower()


# --------------------------------------------------------------------------- inscription
def register(db: Session, data: RegisterRequest, ip: str | None) -> User:
    email = normalize_email(data.email)
    if db.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("Un compte existe déjà avec cette adresse e-mail.")
    user = User(email=email, hashed_password=security.hash_password(data.password),
                full_name=data.full_name, role=data.role)
    db.add(user)
    db.flush()
    if data.role == "juriste":
        db.add(LawyerProfile(user_id=user.id, status="pending", specialty=data.specialty, city=data.city))
    audit_service.record(db, "user.register", actor_id=user.id, target_type="user", target_id=user.id,
                         ip=ip, details={"role": data.role})
    db.commit()
    db.refresh(user)
    return user


# --------------------------------------------------------------------------- limitation de la force brute
def _check_rate_limit(db: Session, email: str, ip: str | None) -> None:
    since = _now() - timedelta(minutes=settings.login_window_minutes)
    by_account = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.email == email, LoginAttempt.success.is_(False), LoginAttempt.created_at >= since))
    by_ip = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.ip == ip, LoginAttempt.success.is_(False), LoginAttempt.created_at >= since)) if ip else 0
    if by_account >= settings.login_max_failures_per_account or by_ip >= settings.login_max_failures_per_ip:
        raise TooManyRequestsError(
            f"Trop de tentatives de connexion. Réessayez dans {settings.login_window_minutes} minutes.",
            retry_after_s=settings.login_window_minutes * 60,
        )


# --------------------------------------------------------------------------- tokens
def _issue_tokens(db: Session, user: User, *, family_id: uuid.UUID | None, ip: str | None,
                  user_agent: str | None) -> TokenResponse:
    access, expires_in = security.create_access_token(user.id, user.role)
    refresh = security.new_refresh_token()
    db.add(RefreshToken(
        user_id=user.id, family_id=family_id or uuid.uuid4(), token_hash=security.hash_token(refresh),
        expires_at=_now() + timedelta(days=settings.refresh_token_expire_days),
        ip=ip, user_agent=(user_agent or "")[:255] or None,
    ))
    return TokenResponse(access_token=access, refresh_token=refresh, expires_in=expires_in)


def login(db: Session, email: str, password: str, ip: str | None, user_agent: str | None) -> TokenResponse:
    email = normalize_email(email)
    _check_rate_limit(db, email, ip)
    user = db.scalar(select(User).where(User.email == email))
    valid, new_hash = security.verify_password(password, user.hashed_password if user else None)
    db.add(LoginAttempt(email=email, ip=ip, success=valid))
    if not valid or user is None:
        audit_service.record(db, "auth.login_failed", target_type="user",
                             target_id=user.id if user else None, ip=ip)
        db.commit()
        raise AuthenticationError(INVALID_CREDENTIALS)
    if not user.is_active:
        db.commit()
        raise PermissionDeniedError("Ce compte est désactivé.")
    if new_hash:  # ancien algorithme (bcrypt) : converti en Argon2
        user.hashed_password = new_hash
    user.last_login_at = _now()
    tokens = _issue_tokens(db, user, family_id=None, ip=ip, user_agent=user_agent)
    audit_service.record(db, "auth.login", actor_id=user.id, target_type="user", target_id=user.id, ip=ip)
    db.commit()
    return tokens


def refresh(db: Session, refresh_token: str, ip: str | None, user_agent: str | None) -> TokenResponse:
    """Rotation : l'ancien refresh token est révoqué et remplacé. Si un token déjà révoqué est
    présenté, il a pu être volé : toute la famille (la session) est révoquée."""
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == security.hash_token(refresh_token)))
    if stored is None:
        raise AuthenticationError("Refresh token invalide.")
    if stored.revoked_at is not None:
        db.execute(update(RefreshToken).where(RefreshToken.family_id == stored.family_id,
                                              RefreshToken.revoked_at.is_(None)).values(revoked_at=_now()))
        audit_service.record(db, "auth.refresh_reuse_detected", actor_id=stored.user_id, target_type="user",
                             target_id=stored.user_id, ip=ip)
        db.commit()
        raise AuthenticationError("Session expirée ou révoquée : reconnectez-vous.")
    if stored.expires_at <= _now():
        raise AuthenticationError("Session expirée : reconnectez-vous.")
    user = db.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Compte indisponible.")
    stored.revoked_at = _now()
    tokens = _issue_tokens(db, user, family_id=stored.family_id, ip=ip, user_agent=user_agent)
    db.commit()
    return tokens


def logout(db: Session, refresh_token: str, user: User, ip: str | None) -> None:
    """Révoque la session (la famille du refresh token). Idempotent."""
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == security.hash_token(refresh_token)))
    if stored is not None and stored.user_id == user.id:
        db.execute(update(RefreshToken).where(RefreshToken.family_id == stored.family_id,
                                              RefreshToken.revoked_at.is_(None)).values(revoked_at=_now()))
    audit_service.record(db, "auth.logout", actor_id=user.id, target_type="user", target_id=user.id, ip=ip)
    db.commit()


def revoke_all_sessions(db: Session, user_id: uuid.UUID) -> None:
    db.execute(update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
               .values(revoked_at=_now()))


def change_password(db: Session, user: User, current: str, new: str, ip: str | None) -> None:
    valid, _ = security.verify_password(current, user.hashed_password)
    if not valid:
        raise AuthenticationError("Mot de passe actuel incorrect.")
    user.hashed_password = security.hash_password(new)
    revoke_all_sessions(db, user.id)  # toutes les sessions ouvertes doivent se reconnecter
    audit_service.record(db, "user.password_changed", actor_id=user.id, target_type="user", target_id=user.id, ip=ip)
    db.commit()
