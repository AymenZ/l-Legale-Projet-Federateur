"""Contrats : dépôt (fichier PDF/DOCX ou texte), liste, consultation, téléchargement, suppression."""
import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import ClientIP, CurrentUser, DbSession, PageParams
from app.core.exceptions import NotFoundError
from app.schemas.common import ErrorResponse, Page
from app.schemas.contract import ContractDetail, ContractOut, ContractTextCreate
from app.services import contract_service, file_storage

router = APIRouter(prefix="/contracts", tags=["Contrats"])

ERRORS = {409: {"model": ErrorResponse, "description": "Contrat déjà déposé"},
          413: {"model": ErrorResponse, "description": "Fichier trop volumineux"},
          422: {"model": ErrorResponse, "description": "Fichier ou texte inexploitable"}}


@router.post("", response_model=ContractOut, status_code=status.HTTP_201_CREATED, responses=ERRORS,
             summary="Déposer un contrat (fichier)",
             description="PDF texte ou DOCX, 10 Mo maximum. Le type est vérifié sur le contenu du fichier.")
async def upload_contract(
    user: CurrentUser, db: DbSession, ip: ClientIP,
    title: Annotated[str, Form(min_length=3, max_length=255)],
    file: Annotated[UploadFile, File(description="Contrat au format PDF ou DOCX")],
):
    return await contract_service.create_from_upload(db, user, title, file, ip)


@router.post("/text", response_model=ContractOut, status_code=status.HTTP_201_CREATED, responses=ERRORS,
             summary="Déposer un contrat (texte collé)")
def create_text_contract(data: ContractTextCreate, user: CurrentUser, db: DbSession, ip: ClientIP):
    return contract_service.create_from_text(db, user, data.title, data.text, ip)


@router.get("", response_model=Page[ContractOut], summary="Mes contrats")
def list_contracts(user: CurrentUser, db: DbSession, p: PageParams):
    items, total = contract_service.list_for_user(db, user, p.page, p.size)
    return Page(items=items, total=total, page=p.page, size=p.size)


@router.get("/{contract_id}", response_model=ContractDetail, summary="Détail d'un contrat (avec son texte)",
            responses={404: {"model": ErrorResponse}})
def get_contract(contract_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return contract_service.get_owned(db, user, contract_id)


@router.get("/{contract_id}/file", summary="Télécharger le fichier d'origine", response_class=FileResponse,
            responses={404: {"model": ErrorResponse}})
def download_contract(contract_id: uuid.UUID, user: CurrentUser, db: DbSession):
    contract = contract_service.get_owned(db, user, contract_id)
    if not contract.file_path:
        raise NotFoundError("Ce contrat a été déposé sous forme de texte : aucun fichier.")
    path = file_storage.resolve(contract.file_path)
    if not path.is_file():
        raise NotFoundError("Fichier introuvable sur le serveur.")
    media = "application/pdf" if contract.source_type == "pdf" else \
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(path, media_type=media, filename=contract.file_name or f"contrat.{contract.source_type}")


@router.delete("/{contract_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer un contrat",
               description="Supprime aussi le fichier, les analyses et les partages associés.",
               responses={404: {"model": ErrorResponse}})
def delete_contract(contract_id: uuid.UUID, user: CurrentUser, db: DbSession, ip: ClientIP):
    contract_service.delete(db, user, contract_id, ip)
