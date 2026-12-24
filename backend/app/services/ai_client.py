"""Client HTTP du service IA (ai-service/). La réponse est validée par Pydantic avant usage :
le backend ne fait pas confiance aveuglément à un autre service."""
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.config import settings
from app.core.exceptions import AIServiceTimeoutError, AIServiceUnavailableError, InvalidInputError


class AISource(BaseModel):
    article_ref: str
    extract: str
    retrieval_score: float | None = None


class AIClause(BaseModel):
    clause_id: str
    title: str | None = None
    text_extract: str
    category: str
    status: Literal["conforme", "non_conforme", "a_verifier"]
    risk_level: Literal["faible", "moyen", "eleve"]
    explanation: str
    suggested_correction: str | None = None
    rule_quote: str | None = None
    clause_value: str | None = None
    comparison: Literal["respecte", "contredit", "non_precise", "aucune_regle"] | None = None
    sources: list[AISource] = []


class AIResult(BaseModel):
    mode: Literal["client", "pro"]
    global_risk_level: Literal["faible", "moyen", "eleve"]
    needs_professional: bool
    clauses: list[AIClause] = Field(min_length=1)
    latency_ms: int | None = None
    llm_model: str
    embedding_model: str
    prompt_version: str


def analyze(text: str, mode: str, timeout_s: float) -> tuple[AIResult, dict]:
    """Retourne (résultat validé, JSON brut). Erreurs converties en exceptions métier (503/504/422)."""
    try:
        response = httpx.post(
            f"{settings.ai_service_url}/api/v1/analyze",
            json={"text": text, "mode": mode},
            headers={"X-Internal-Token": settings.ai_service_token},
            timeout=httpx.Timeout(timeout_s, connect=5.0),
        )
    except httpx.TimeoutException as exc:
        raise AIServiceTimeoutError("Le service d'analyse a mis trop de temps à répondre.") from exc
    except httpx.HTTPError as exc:
        raise AIServiceUnavailableError("Le service d'analyse est indisponible.") from exc

    if response.status_code == 422:
        detail = response.json().get("detail") if response.headers.get("content-type", "").startswith("application/json") else None
        raise InvalidInputError(detail if isinstance(detail, str) else "Contrat inexploitable par le service d'analyse.")
    if response.status_code != 200:
        raise AIServiceUnavailableError(f"Le service d'analyse a renvoyé une erreur ({response.status_code}).")
    try:
        raw = response.json()
        return AIResult.model_validate(raw), raw
    except (ValueError, ValidationError) as exc:
        raise AIServiceUnavailableError("Réponse du service d'analyse invalide.") from exc


def health() -> bool:
    try:
        return httpx.get(f"{settings.ai_service_url}/health", timeout=2.0).status_code == 200
    except httpx.HTTPError:
        return False
