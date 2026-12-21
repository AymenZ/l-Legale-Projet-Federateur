"""DTOs utilisateurs et profils de juristes."""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class LawyerProfileOut(ORMModel):
    status: Literal["pending", "approved", "rejected", "suspended"]
    specialty: str | None
    city: str | None
    is_listed: bool
    reviewed_at: datetime | None


class UserOut(ORMModel):
    """Jamais de mot de passe ni de haché dans une réponse."""
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: Literal["client", "juriste", "admin"]
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None
    lawyer_profile: LawyerProfileOut | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)


class LawyerProfileUpdate(BaseModel):
    specialty: str | None = Field(default=None, max_length=150)
    city: str | None = Field(default=None, max_length=100)
    is_listed: bool | None = Field(default=None, description="Apparaître dans l'annuaire (juriste validé)")


class LawyerDirectoryEntry(BaseModel):
    """Annuaire visible des clients (US-08) : uniquement les juristes validés ayant choisi d'y figurer."""
    id: uuid.UUID
    full_name: str
    email: EmailStr
    specialty: str | None
    city: str | None
