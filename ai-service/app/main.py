"""API interne du service IA, appelée uniquement par le backend (jamais directement par le frontend).

Lancer (depuis ai-service/, venv activé) :
    uvicorn app.main:app --port 8001
L'accès exige l'en-tête X-Internal-Token (secret partagé AI_SERVICE_TOKEN du fichier .env)."""
import hmac
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.extract import InvalidInputError
from app.pipeline import LLMUnavailableError
from app.schemas import ContractAnalysis
from app.service import AIService

log = logging.getLogger("ai-service")
state: dict[str, AIService] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["service"] = AIService(warm_up=True)  # ~15 s à 1 min : modèles chargés une seule fois
    yield
    state.clear()


app = FastAPI(title="I-Légale — service IA (interne)", version="1.0.0", lifespan=lifespan,
              docs_url="/docs" if settings.environment != "production" else None)


def check_token(x_internal_token: Annotated[str | None, Header()] = None) -> None:
    # compare_digest : comparaison en temps constant (pas de fuite du secret par le temps de réponse)
    if not x_internal_token or not hmac.compare_digest(x_internal_token, settings.ai_service_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Jeton interne invalide.")


class AnalyzeInput(BaseModel):
    text: str = Field(min_length=50, max_length=60_000)
    mode: Literal["client", "pro"] = "client"


@app.get("/health", tags=["Système"])
def health():
    return {"status": "ok" if "service" in state else "starting", "llm": settings.llm_model_name,
            "embedding_model": settings.embedding_model_name}


@app.post("/api/v1/analyze", response_model=ContractAnalysis, dependencies=[Depends(check_token)], tags=["Analyse"])
def analyze(data: AnalyzeInput):
    """Route synchrone exécutée dans un thread (le calcul ne bloque pas la boucle d'événements)."""
    try:
        return state["service"].analyze(data.text, data.mode)
    except InvalidInputError as exc:
        return JSONResponse(status_code=422, content={"detail": str(exc)})
    except LLMUnavailableError as exc:
        return JSONResponse(status_code=503, content={"detail": str(exc)})
