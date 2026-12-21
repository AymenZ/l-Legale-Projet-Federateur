"""Administration : comptes, validation des juristes, statistiques, journal d'audit.
Par respect de la confidentialité, l'admin ne lit pas le contenu des contrats des utilisateurs."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Date, cast, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models import Analysis, AuditLog, ClauseAnalysis, Contract, LawyerProfile, User
from app.schemas.admin import AdminUserUpdate, DailyCount, LawyerReview, StatsOut
from app.services import audit_service, auth_service


def list_users(db: Session, *, role: str | None, is_active: bool | None, lawyer_status: str | None,
               search: str | None, page: int, size: int) -> tuple[list[User], int]:
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active.is_(is_active))
    if lawyer_status:
        query = query.join(LawyerProfile, LawyerProfile.user_id == User.id).where(LawyerProfile.status == lawyer_status)
    if search:
        like = f"%{search.strip()}%"
        query = query.where(or_(User.email.ilike(like), User.full_name.ilike(like)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(User.created_at.desc()).offset((page - 1) * size).limit(size)).all()
    return list(items), total


def get_user(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Utilisateur introuvable.")
    return user


def _active_admins(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(User).where(User.role == "admin", User.is_active.is_(True)))


def update_user(db: Session, admin: User, user_id: uuid.UUID, data: AdminUserUpdate, ip: str | None) -> User:
    user = get_user(db, user_id)
    if user.id == admin.id and (data.is_active is False or (data.role and data.role != "admin")):
        raise PermissionDeniedError("Un administrateur ne peut pas se désactiver ni retirer son propre rôle.")
    changes = {}
    if data.role and data.role != user.role:
        if user.role == "admin" and _active_admins(db) <= 1:
            raise ConflictError("Impossible de retirer le dernier administrateur actif.")
        changes["role"] = [user.role, data.role]
        user.role = data.role
        if data.role == "juriste" and db.get(LawyerProfile, user.id) is None:
            db.add(LawyerProfile(user_id=user.id, status="pending"))
        auth_service.revoke_all_sessions(db, user.id)  # le nouveau rôle s'applique dès la reconnexion
    if data.is_active is not None and data.is_active != user.is_active:
        changes["is_active"] = [user.is_active, data.is_active]
        user.is_active = data.is_active
        if not data.is_active:
            auth_service.revoke_all_sessions(db, user.id)
    if changes:
        audit_service.record(db, "admin.user_update", actor_id=admin.id, target_type="user", target_id=user.id,
                             ip=ip, details=changes)
    db.commit()
    db.refresh(user)
    return user


def review_lawyer(db: Session, admin: User, user_id: uuid.UUID, data: LawyerReview, ip: str | None) -> User:
    user = get_user(db, user_id)
    profile = db.get(LawyerProfile, user_id)
    if user.role != "juriste" or profile is None:
        raise ConflictError("Cet utilisateur n'est pas un juriste.")
    profile.status = {"approve": "approved", "reject": "rejected", "suspend": "suspended"}[data.decision]
    if profile.status != "approved":
        profile.is_listed = False
    profile.reviewed_by_id, profile.reviewed_at = admin.id, datetime.now(timezone.utc)
    audit_service.record(db, f"admin.lawyer_{data.decision}", actor_id=admin.id, target_type="user",
                         target_id=user.id, ip=ip, details={"note": data.note} if data.note else None)
    db.commit()
    db.refresh(user)
    return user


def _group_count(db: Session, column, *where) -> dict[str, int]:
    query = select(column, func.count()).group_by(column)
    for w in where:
        query = query.where(w)
    return {str(k): v for k, v in db.execute(query).all()}


def stats(db: Session) -> StatsOut:
    since = datetime.now(timezone.utc) - timedelta(days=30)
    day = cast(Analysis.created_at, Date)
    per_day = db.execute(select(day, func.count()).where(Analysis.created_at >= since).group_by(day).order_by(day)).all()
    avg = db.scalar(select(func.avg(Analysis.latency_ms)).where(Analysis.status == "success"))
    return StatsOut(
        users_by_role=_group_count(db, User.role),
        active_users=db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))),
        lawyers_by_status=_group_count(db, LawyerProfile.status),
        contracts=db.scalar(select(func.count()).select_from(Contract)),
        analyses_by_status=_group_count(db, Analysis.status),
        clause_verdicts=_group_count(db, ClauseAnalysis.status),
        average_latency_ms=int(avg) if avg is not None else None,
        analyses_last_30_days=[DailyCount(day=d.isoformat(), count=c) for d, c in per_day],
    )


def audit_logs(db: Session, *, action: str | None, actor_id: uuid.UUID | None, page: int, size: int
               ) -> tuple[list[AuditLog], int]:
    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action.ilike(f"{action}%"))
    if actor_id:
        query = query.where(AuditLog.actor_id == actor_id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(AuditLog.created_at.desc()).offset((page - 1) * size).limit(size)).all()
    return list(items), total
