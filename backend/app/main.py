"""Point d'entrée de l'API I-Légale : application FastAPI, middlewares, gestion des erreurs, routes.

Lancer (depuis backend/, venv activé) :
    uvicorn app.main:app --reload --port 8000
Documentation interactive : http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppError, ConflictError
from app.db.session import SessionLocal
from app.services import analysis_service

log = logging.getLogger("app")

DESCRIPTION = """
API d'**I-Légale** : vérification de la conformité des contrats de travail au droit français.

**Authentification** : OAuth2 (flux mot de passe) avec JWT. Cliquer sur **Authorize**, saisir l'e-mail
dans `username` et le mot de passe. Le token d'accès dure 15 minutes ; `POST /auth/refresh` le renouvelle.

**Rôles** : `client` (dépose et analyse ses contrats), `juriste` (validé par un admin : annote les analyses
partagées avec lui), `admin` (comptes, validation des juristes, statistiques, audit).

*Information juridique non contractuelle, ne remplace pas l'avis d'un professionnel.*
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        interrupted = analysis_service.fail_interrupted(db)
    if interrupted:
        log.warning("%s analyse(s) interrompue(s) au dernier arrêt marquée(s) en échec", interrupted)
    yield


app = FastAPI(
    title=settings.project_name,
    version="1.0.0",
    description=DESCRIPTION,
    lifespan=lifespan,
    # Pas de documentation publique en production.
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
    swagger_ui_parameters={"persistAuthorization": True},
)

# --------------------------------------------------------------------------- middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,  # origines explicites, jamais « * » avec des identifiants
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Location", "Retry-After"],
)

MAX_BODY_BYTES = (settings.max_upload_mb + 1) * 1024 * 1024


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Refus précoce des corps trop gros (avant même la lecture du fichier).
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={
            "detail": f"Requête trop volumineuse (maximum {settings.max_upload_mb} Mo).", "code": "payload_too_large"})
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")  # réponses avec données personnelles
    if settings.is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# --------------------------------------------------------------------------- erreurs
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    body = {"detail": exc.detail, "code": exc.code}
    if isinstance(exc, ConflictError) and exc.existing_id:
        body["existing_id"] = exc.existing_id
    return JSONResponse(status_code=exc.status_code, content=body, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [{"field": ".".join(str(p) for p in e.get("loc", [])[1:]), "message": e.get("msg")}
              for e in exc.errors()]
    return JSONResponse(status_code=422,
                        content={"detail": "Données invalides.", "code": "validation_error", "errors": errors})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    # Détail complet dans les logs du serveur, jamais dans la réponse (pas de fuite d'informations).
    log.exception("Erreur non gérée sur %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur.", "code": "internal_error"})


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", include_in_schema=False)
def liveness():
    """Sonde pour Docker et l'hébergeur : l'API répond, sans interroger la base ni le service IA.
    L'état détaillé des dépendances est sur GET /api/v1/health."""
    return {"status": "healthy", "service": settings.project_name}
