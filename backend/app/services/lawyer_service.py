"""Juristes : profil professionnel et annuaire visible des clients (US-08)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import LawyerProfile, User
from app.schemas.user import LawyerDirectoryEntry, LawyerProfileUpdate


def directory(db: Session, specialty: str | None = None, city: str | None = None) -> list[LawyerDirectoryEntry]:
    query = (
        select(User, LawyerProfile).join(LawyerProfile, LawyerProfile.user_id == User.id)
        .where(User.role == "juriste", User.is_active.is_(True), LawyerProfile.status == "approved",
               LawyerProfile.is_listed.is_(True))
        .order_by(User.full_name)
    )
    if specialty:
        query = query.where(LawyerProfile.specialty.ilike(f"%{specialty}%"))
    if city:
        query = query.where(LawyerProfile.city.ilike(f"%{city}%"))
    return [LawyerDirectoryEntry(id=u.id, full_name=u.full_name, email=u.email, specialty=p.specialty, city=p.city)
            for u, p in db.execute(query).all()]


def get_profile(db: Session, user: User) -> LawyerProfile:
    profile = db.get(LawyerProfile, user.id)
    if profile is None:
        raise NotFoundError("Profil de juriste introuvable.")
    return profile


def update_profile(db: Session, user: User, data: LawyerProfileUpdate) -> LawyerProfile:
    profile = get_profile(db, user)
    if data.specialty is not None:
        profile.specialty = data.specialty.strip() or None
    if data.city is not None:
        profile.city = data.city.strip() or None
    if data.is_listed is not None:
        if data.is_listed and profile.status != "approved":
            raise ConflictError("Seul un juriste validé par un administrateur peut figurer dans l'annuaire.")
        profile.is_listed = data.is_listed
    db.commit()
    db.refresh(profile)
    return profile
