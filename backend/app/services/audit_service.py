"""Journal d'audit : chaque action sensible laisse une trace (ajoutée à la transaction en cours)."""
import uuid

from sqlalchemy.orm import Session

from app.models import AuditLog


def record(
    db: Session, action: str, *, actor_id: uuid.UUID | None = None, target_type: str | None = None,
    target_id: uuid.UUID | None = None, ip: str | None = None, details: dict | None = None,
) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, target_type=target_type, target_id=target_id,
                    ip=ip, details=details))
