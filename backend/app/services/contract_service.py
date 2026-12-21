"""Dépôt, consultation et suppression des contrats. Un utilisateur n'accède qu'à SES contrats."""
import hashlib
import uuid

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError, PayloadTooLargeError
from app.models import Contract, User
from app.services import audit_service, file_storage, text_extraction


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _ensure_not_duplicate(db: Session, user: User, content_hash: str) -> None:
    existing = db.scalar(select(Contract.id).where(Contract.user_id == user.id, Contract.content_hash == content_hash))
    if existing:
        raise ConflictError("Ce contrat a déjà été déposé.", existing_id=str(existing))


async def create_from_upload(db: Session, user: User, title: str, upload: UploadFile, ip: str | None) -> Contract:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = await upload.read(max_bytes + 1)  # lecture bornée : jamais plus que la limite en mémoire
    if len(content) > max_bytes:
        raise PayloadTooLargeError(f"Fichier trop volumineux (maximum {settings.max_upload_mb} Mo).")
    kind = text_extraction.detect_type(upload.filename or "", content)
    text = text_extraction.extract(kind, content)
    content_hash = _hash(text)
    _ensure_not_duplicate(db, user, content_hash)

    relative_path = file_storage.save(user.id, kind, content)
    contract = Contract(
        user_id=user.id, title=title.strip(), source_type=kind, file_name=(upload.filename or "")[:255],
        file_path=relative_path, file_size_bytes=len(content), content_hash=content_hash, extracted_text=text,
    )
    db.add(contract)
    try:
        db.flush()
        audit_service.record(db, "contract.create", actor_id=user.id, target_type="contract",
                             target_id=contract.id, ip=ip, details={"source_type": kind})
        db.commit()
    except Exception:
        db.rollback()
        file_storage.delete(relative_path)
        raise
    db.refresh(contract)
    return contract


def create_from_text(db: Session, user: User, title: str, text: str, ip: str | None,
                     reuse_existing: bool = False) -> Contract:
    text = text_extraction.validate_text(text_extraction.clean_text(text))
    content_hash = _hash(text)
    if reuse_existing:  # /analyze avec un texte déjà déposé : on réutilise le contrat existant
        existing = db.scalar(select(Contract).where(Contract.user_id == user.id, Contract.content_hash == content_hash))
        if existing:
            return existing
    _ensure_not_duplicate(db, user, content_hash)
    contract = Contract(user_id=user.id, title=title.strip(), source_type="text", content_hash=content_hash,
                        extracted_text=text)
    db.add(contract)
    db.flush()
    audit_service.record(db, "contract.create", actor_id=user.id, target_type="contract", target_id=contract.id,
                         ip=ip, details={"source_type": "text"})
    db.commit()
    db.refresh(contract)
    return contract


def list_for_user(db: Session, user: User, page: int, size: int) -> tuple[list[Contract], int]:
    query = select(Contract).where(Contract.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Contract.uploaded_at.desc()).offset((page - 1) * size).limit(size)).all()
    return list(items), total


def get_owned(db: Session, user: User, contract_id: uuid.UUID) -> Contract:
    """404 aussi quand le contrat existe mais appartient à quelqu'un d'autre : on ne révèle pas son existence."""
    contract = db.get(Contract, contract_id)
    if contract is None or contract.user_id != user.id:
        raise NotFoundError("Contrat introuvable.")
    return contract


def delete(db: Session, user: User, contract_id: uuid.UUID, ip: str | None) -> None:
    contract = get_owned(db, user, contract_id)
    path = contract.file_path
    db.delete(contract)  # analyses, clauses, citations, partages et annotations suivent (CASCADE)
    audit_service.record(db, "contract.delete", actor_id=user.id, target_type="contract", target_id=contract_id, ip=ip)
    db.commit()
    file_storage.delete(path)
