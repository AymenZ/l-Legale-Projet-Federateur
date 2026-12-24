"""DTOs des analyses IA, des partages et des annotations."""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel

Status = Literal["pending", "success", "failed"]
RiskLevel = Literal["faible", "moyen", "eleve"]
DISCLAIMER = "Information juridique non contractuelle, ne remplace pas l'avis d'un professionnel."


class AnalyzeRequest(BaseModel):
    """Lancer une analyse : soit sur un contrat déjà déposé (`contract_id`), soit sur un texte collé
    (`text` + `title`, le contrat est alors créé). `synchronous=true` attend le résultat (201) et n'est
    permis que pour les textes courts ; sinon l'analyse tourne en tâche de fond (202)."""
    contract_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=3, max_length=255)
    text: str | None = Field(default=None, min_length=50, max_length=60_000)
    synchronous: bool = False

    @model_validator(mode="after")
    def _one_source(self):
        if (self.contract_id is None) == (self.text is None):
            raise ValueError("fournir soit contract_id, soit text (et title)")
        if self.text is not None and not self.title:
            raise ValueError("title est obligatoire avec text")
        return self


class SourceOut(BaseModel):
    article_ref: str
    extract: str
    retrieval_score: float | None


class ClauseOut(ORMModel):
    id: uuid.UUID
    position: int
    title: str | None
    clause_text: str
    category: str
    status: Literal["conforme", "non_conforme", "a_verifier"]
    risk_level: RiskLevel
    explanation: str
    suggested_correction: str | None
    rule_quote: str | None
    clause_value: str | None
    comparison: str | None
    sources: list[SourceOut] = []


class AnnotationOut(ORMModel):
    id: uuid.UUID
    clause_analysis_id: uuid.UUID | None
    author_id: uuid.UUID
    author_name: str
    decision: Literal["valide", "conteste"] | None
    body: str
    created_at: datetime
    updated_at: datetime


class AnalysisSummary(ORMModel):
    id: uuid.UUID
    contract_id: uuid.UUID
    contract_title: str
    status: Status
    mode: Literal["client", "pro"]
    global_risk_level: RiskLevel | None
    needs_professional: bool
    latency_ms: int | None
    created_at: datetime
    updated_at: datetime


class AnalysisDetail(AnalysisSummary):
    access: Literal["owner", "shared"] = Field(
        default="owner", description="owner : analyse de l'utilisateur ; shared : partagée avec lui (juriste)")
    error_message: str | None
    verdict_counts: dict[str, int] = Field(default_factory=dict, description="Nombre de clauses par verdict")
    source_backed_rate: float | None = Field(
        default=None, ge=0, le=1,
        description="Part des clauses dont le verdict s'appuie sur au moins un article vérifié du Code du travail. "
                    "Ce n'est pas une probabilité de justesse du verdict.",
    )
    llm_model: str | None
    embedding_model: str | None
    prompt_version: str | None
    clauses: list[ClauseOut] = []
    annotations: list[AnnotationOut] = []
    disclaimer: str = DISCLAIMER


class ShareCreate(BaseModel):
    lawyer_id: uuid.UUID


class ShareOut(BaseModel):
    lawyer_id: uuid.UUID
    lawyer_name: str
    lawyer_email: str
    created_at: datetime


class AnnotationCreate(BaseModel):
    body: str = Field(min_length=5, max_length=5000)
    clause_id: uuid.UUID | None = Field(default=None, description="Clause visée ; vide = avis sur toute l'analyse")
    decision: Literal["valide", "conteste"] | None = None


class AnnotationUpdate(BaseModel):
    body: str | None = Field(default=None, min_length=5, max_length=5000)
    decision: Literal["valide", "conteste"] | None = None
