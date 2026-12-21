"""DTOs génériques."""
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    """Base des DTOs de sortie construits depuis les modèles SQLAlchemy (jamais renvoyés bruts)."""
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1)


class ErrorResponse(BaseModel):
    detail: str
    code: str
