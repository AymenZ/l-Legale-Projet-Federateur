"""DTOs de l'administration."""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: Literal["client", "juriste", "admin"] | None = None


class LawyerReview(BaseModel):
    decision: Literal["approve", "reject", "suspend"]
    note: str | None = Field(default=None, max_length=500, description="Motif, conservé dans le journal d'audit")


class DailyCount(BaseModel):
    day: str
    count: int


class StatsOut(BaseModel):
    users_by_role: dict[str, int]
    active_users: int
    lawyers_by_status: dict[str, int]
    contracts: int
    analyses_by_status: dict[str, int]
    clause_verdicts: dict[str, int]
    average_latency_ms: int | None
    analyses_last_30_days: list[DailyCount]


class AuditLogOut(ORMModel):
    id: uuid.UUID
    actor_id: uuid.UUID | None
    action: str
    target_type: str | None
    target_id: uuid.UUID | None
    ip: str | None
    details: dict | None
    created_at: datetime
