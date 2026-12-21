"""Juristes : annuaire (clients), profil professionnel et analyses partagées (juristes)."""
from fastapi import APIRouter, Query

from app.api.deps import ApprovedLawyer, CurrentUser, DbSession, JuristeUser, PageParams
from app.core.exceptions import PermissionDeniedError
from app.schemas.analysis import AnalysisSummary
from app.schemas.common import Page
from app.schemas.user import LawyerDirectoryEntry, LawyerProfileOut, LawyerProfileUpdate
from app.services import analysis_service, lawyer_service

router = APIRouter(prefix="/lawyers", tags=["Juristes"])


@router.get("", response_model=list[LawyerDirectoryEntry], summary="Annuaire des juristes",
            description="Réservé aux clients connectés (et aux admins) : juristes validés ayant choisi d'être listés.")
def directory(user: CurrentUser, db: DbSession, specialty: str | None = Query(None, max_length=100),
              city: str | None = Query(None, max_length=100)):
    if user.role not in ("client", "admin"):
        raise PermissionDeniedError("L'annuaire est réservé aux clients.")
    return lawyer_service.directory(db, specialty, city)


@router.get("/me/profile", response_model=LawyerProfileOut, summary="Mon profil de juriste")
def my_profile(user: JuristeUser, db: DbSession):
    return lawyer_service.get_profile(db, user)


@router.patch("/me/profile", response_model=LawyerProfileOut, summary="Modifier mon profil de juriste",
              description="Spécialité, ville et présence dans l'annuaire (possible seulement une fois validé).")
def update_my_profile(data: LawyerProfileUpdate, user: JuristeUser, db: DbSession):
    return lawyer_service.update_profile(db, user, data)


@router.get("/me/shared-analyses", response_model=Page[AnalysisSummary], summary="Analyses partagées avec moi")
def shared_analyses(user: ApprovedLawyer, db: DbSession, p: PageParams):
    items, total = analysis_service.shared_with_lawyer(db, user, p.page, p.size)
    return Page(items=[analysis_service.to_summary(a) for a in items], total=total, page=p.page, size=p.size)
