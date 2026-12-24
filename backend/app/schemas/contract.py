"""DTOs des contrats."""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ContractTextCreate(BaseModel):
    """Dépôt d'un contrat sous forme de texte collé (le dépôt de fichier passe par multipart)."""
    title: str = Field(min_length=3, max_length=255)
    text: str = Field(min_length=50, max_length=60_000, description="Texte intégral du contrat")


class ContractOut(ORMModel):
    id: uuid.UUID
    title: str
    source_type: Literal["pdf", "docx", "text"]
    file_name: str | None
    file_size_bytes: int | None
    content_hash: str
    uploaded_at: datetime


class ContractDetail(ContractOut):
    extracted_text: str
