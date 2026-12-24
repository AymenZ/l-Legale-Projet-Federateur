"""Analyses IA : lancement, historique, détail, suppression, partage avec un juriste, annotations."""
import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Query, Response, status

from app.api.deps import ApprovedLawyer, ClientIP, CurrentUser, DbSession, PageParams
from app.schemas.analysis import (
    AnalysisDetail,
    AnalysisSummary,
    AnalyzeRequest,
    AnnotationCreate,
    AnnotationOut,
    AnnotationUpdate,
    ShareCreate,
    ShareOut,
)
from app.schemas.common import ErrorResponse, Page
from app.services import analysis_service

router = APIRouter(tags=["Analyses IA"])

AI_ERRORS = {
    404: {"model": ErrorResponse, "description": "Contrat introuvable"},
    422: {"model": ErrorResponse, "description": "Requête invalide ou contrat inexploitable"},
    503: {"model": ErrorResponse, "description": "Service d'analyse indisponible"},
    504: {"model": ErrorResponse, "description": "Service d'analyse trop lent"},
}


@router.post(
    "/analyze", response_model=AnalysisDetail | AnalysisSummary, status_code=status.HTTP_202_ACCEPTED,
    responses={201: {"model": AnalysisDetail, "description": "Analyse synchrone terminée"},
               202: {"model": AnalysisSummary, "description": "Analyse lancée en tâche de fond"}, **AI_ERRORS},
    summary="Analyser un contrat",
    description="Sur un contrat déposé (`contract_id`) ou un texte collé (`title` + `text`).\n\n"
                "- `synchronous=false` (défaut) : **202 Accepted**, l'analyse tourne en tâche de fond ; suivre "
                "`GET /analyses/{id}` jusqu'au statut `success` ou `failed` (en-tête `Location`).\n"
                "- `synchronous=true` : **201 Created** avec le résultat complet ; réservé aux textes courts.\n\n"
                "Le mode (client ou pro) découle du rôle de l'utilisateur.",
)
def analyze(data: AnalyzeRequest, background: BackgroundTasks, response: Response, user: CurrentUser,
            db: DbSession, ip: ClientIP):
    analysis, finished = analysis_service.start(db, user, data, background, ip)
    if finished:
        response.status_code = status.HTTP_201_CREATED
        return analysis_service.to_detail(analysis)
    response.headers["Location"] = f"/api/v1/analyses/{analysis.id}"
    db.refresh(analysis)
    return analysis_service.to_summary(analysis)


@router.get("/analyses", response_model=Page[AnalysisSummary], summary="Historique de mes analyses",
            description="Filtrable par période, statut et contrat (US-09).")
def history(user: CurrentUser, db: DbSession, p: PageParams,
            status_: Literal["pending", "success", "failed"] | None = Query(None, alias="status"),
            contract_id: uuid.UUID | None = None, date_from: date | None = None, date_to: date | None = None):
    items, total = analysis_service.history(db, user, status=status_, contract_id=contract_id,
                                            date_from=date_from, date_to=date_to, page=p.page, size=p.size)
    return Page(items=[analysis_service.to_summary(a) for a in items], total=total, page=p.page, size=p.size)


@router.get("/analyses/{analysis_id}", response_model=AnalysisDetail, summary="Détail d'une analyse",
            description="Accessible au propriétaire et aux juristes avec qui l'analyse est partagée.",
            responses={404: {"model": ErrorResponse}})
def get_analysis(analysis_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return analysis_service.to_detail(analysis_service.get_readable(db, user, analysis_id), viewer=user)


@router.delete("/analyses/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer une analyse",
               responses={404: {"model": ErrorResponse}})
def delete_analysis(analysis_id: uuid.UUID, user: CurrentUser, db: DbSession, ip: ClientIP):
    analysis_service.delete(db, user, analysis_id, ip)


# --------------------------------------------------------------------------- partage
@router.get("/analyses/{analysis_id}/shares", response_model=list[ShareOut], tags=["Partage avec un juriste"],
            summary="Juristes ayant accès à l'analyse")
def list_shares(analysis_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return analysis_service.list_shares(db, user, analysis_id)


@router.post("/analyses/{analysis_id}/shares", response_model=ShareOut, status_code=status.HTTP_201_CREATED,
             tags=["Partage avec un juriste"], summary="Partager l'analyse avec un juriste",
             description="Le juriste doit être validé par un administrateur. Il pourra lire et annoter l'analyse.",
             responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}})
def share(analysis_id: uuid.UUID, data: ShareCreate, user: CurrentUser, db: DbSession, ip: ClientIP):
    return analysis_service.share(db, user, analysis_id, data.lawyer_id, ip)


@router.delete("/analyses/{analysis_id}/shares/{lawyer_id}", status_code=status.HTTP_204_NO_CONTENT,
               tags=["Partage avec un juriste"], summary="Retirer l'accès d'un juriste")
def unshare(analysis_id: uuid.UUID, lawyer_id: uuid.UUID, user: CurrentUser, db: DbSession, ip: ClientIP):
    analysis_service.unshare(db, user, analysis_id, lawyer_id, ip)


# --------------------------------------------------------------------------- annotations
@router.get("/analyses/{analysis_id}/annotations", response_model=list[AnnotationOut], tags=["Annotations"],
            summary="Annotations des juristes sur une analyse")
def list_annotations(analysis_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return analysis_service.list_annotations(db, user, analysis_id)


@router.post("/analyses/{analysis_id}/annotations", response_model=AnnotationOut,
             status_code=status.HTTP_201_CREATED, tags=["Annotations"], summary="Annoter une analyse (juriste)",
             description="Avis global ou sur une clause (`clause_id`), avec une décision facultative "
                         "(`valide` / `conteste`). Réservé au juriste avec qui l'analyse est partagée.")
def annotate(analysis_id: uuid.UUID, data: AnnotationCreate, user: ApprovedLawyer, db: DbSession, ip: ClientIP):
    return analysis_service.annotate(db, user, analysis_id, data, ip)


@router.patch("/annotations/{annotation_id}", response_model=AnnotationOut, tags=["Annotations"],
              summary="Modifier mon annotation")
def update_annotation(annotation_id: uuid.UUID, data: AnnotationUpdate, user: ApprovedLawyer, db: DbSession):
    return analysis_service.update_annotation(db, user, annotation_id, data)


@router.delete("/annotations/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Annotations"],
               summary="Supprimer mon annotation")
def delete_annotation(annotation_id: uuid.UUID, user: ApprovedLawyer, db: DbSession):
    analysis_service.delete_annotation(db, user, annotation_id)
