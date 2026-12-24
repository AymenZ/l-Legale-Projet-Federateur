"""Analyses IA : lancement (synchrone ou en tâche de fond), persistance, historique, accès, partage,
annotations des juristes.

Règle d'accès : une analyse est lisible par le propriétaire du contrat, et par un juriste validé
avec qui elle a été partagée. Dans tous les autres cas : 404 (on ne révèle pas son existence)."""
import logging
import uuid
from datetime import UTC, date, datetime, time

from fastapi import BackgroundTasks
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import AppError, ConflictError, InvalidInputError, NotFoundError, PermissionDeniedError
from app.db.session import SessionLocal
from app.models import (
    Analysis,
    AnalysisShare,
    Annotation,
    ClauseAnalysis,
    ClauseSource,
    Contract,
    LawyerProfile,
    LegalArticle,
    User,
)
from app.schemas.analysis import (
    AnalysisDetail,
    AnalysisSummary,
    AnalyzeRequest,
    AnnotationCreate,
    AnnotationOut,
    AnnotationUpdate,
    ClauseOut,
    ShareOut,
    SourceOut,
)
from app.services import ai_client, audit_service, contract_service

log = logging.getLogger(__name__)


def mode_for(user: User) -> str:
    """US-07 : la profondeur de l'analyse découle du rôle."""
    return "client" if user.role == "client" else "pro"


# --------------------------------------------------------------------------- lancement
def start(db: Session, user: User, req: AnalyzeRequest, background: BackgroundTasks, ip: str | None
          ) -> tuple[Analysis, bool]:
    """Retourne (analyse, terminée_synchrone)."""
    if req.contract_id is not None:
        contract = contract_service.get_owned(db, user, req.contract_id)
    else:
        contract = contract_service.create_from_text(db, user, req.title, req.text, ip, reuse_existing=True)

    if req.synchronous and len(contract.extracted_text) > settings.ai_sync_max_chars:
        raise InvalidInputError(
            f"Analyse synchrone réservée aux textes de moins de {settings.ai_sync_max_chars} caractères "
            f"(celui-ci en compte {len(contract.extracted_text)}). Relancer avec synchronous=false."
        )

    analysis = Analysis(contract_id=contract.id, mode=mode_for(user), status="pending")
    db.add(analysis)
    db.flush()
    audit_service.record(db, "analysis.start", actor_id=user.id, target_type="analysis", target_id=analysis.id,
                         ip=ip, details={"synchronous": req.synchronous})
    db.commit()

    if req.synchronous:
        _execute(db, analysis.id, settings.ai_sync_timeout_s)  # lève 422/503/504 si l'IA échoue
        return get_readable(db, user, analysis.id), True
    background.add_task(run_in_background, analysis.id)
    return analysis, False


def run_in_background(analysis_id: uuid.UUID) -> None:
    """Tâche de fond : sa propre session ; toute erreur est enregistrée dans l'analyse (status failed)."""
    db = SessionLocal()
    try:
        _execute(db, analysis_id, settings.ai_service_timeout_s)
    except AppError:
        pass  # déjà enregistrée comme échec
    except Exception:  # erreur inattendue : tracée côté serveur, message neutre côté utilisateur
        log.exception("Échec inattendu de l'analyse %s", analysis_id)
    finally:
        db.close()


def _execute(db: Session, analysis_id: uuid.UUID, timeout_s: float) -> None:
    analysis = db.get(Analysis, analysis_id)
    contract = db.get(Contract, analysis.contract_id)
    try:
        result, raw = ai_client.analyze(contract.extracted_text, analysis.mode, timeout_s)
        _persist(db, analysis, result, raw)
        db.commit()
    except AppError as exc:
        db.rollback()
        _mark_failed(db, analysis_id, exc.detail)
        raise
    except Exception:
        db.rollback()
        _mark_failed(db, analysis_id, "Erreur interne pendant l'analyse.")
        raise


def _mark_failed(db: Session, analysis_id: uuid.UUID, message: str) -> None:
    db.execute(update(Analysis).where(Analysis.id == analysis_id).values(status="failed", error_message=message[:1000]))
    db.commit()


def _persist(db: Session, analysis: Analysis, result: ai_client.AIResult, raw: dict) -> None:
    refs = {s.article_ref for c in result.clauses for s in c.sources}
    articles = dict(db.execute(select(LegalArticle.article_ref, LegalArticle.id)
                               .where(LegalArticle.article_ref.in_(refs))).all()) if refs else {}
    for position, c in enumerate(result.clauses, start=1):
        clause = ClauseAnalysis(
            analysis_id=analysis.id, position=position, title=(c.title or None) and c.title[:255],
            clause_text=c.text_extract, category=c.category[:50], status=c.status, risk_level=c.risk_level,
            explanation=c.explanation, suggested_correction=c.suggested_correction, rule_quote=c.rule_quote,
            clause_value=c.clause_value, comparison=c.comparison,
        )
        seen: set[str] = set()
        for s in c.sources:
            if s.article_ref in articles and s.article_ref not in seen:  # référence connue du corpus uniquement
                seen.add(s.article_ref)
                clause.sources.append(ClauseSource(article_id=articles[s.article_ref], extract=s.extract,
                                                   retrieval_score=s.retrieval_score))
        db.add(clause)
    analysis.status = "success"
    analysis.global_risk_level = result.global_risk_level
    analysis.needs_professional = result.needs_professional
    analysis.llm_model, analysis.embedding_model = result.llm_model, result.embedding_model
    analysis.prompt_version, analysis.latency_ms = result.prompt_version, result.latency_ms
    analysis.raw_output, analysis.error_message = raw, None


def fail_interrupted(db: Session) -> int:
    """Au démarrage : les analyses restées « pending » ont été interrompues par un arrêt du serveur."""
    count = db.execute(update(Analysis).where(Analysis.status == "pending").values(
        status="failed", error_message="Analyse interrompue par un redémarrage du serveur : relancer l'analyse.")).rowcount
    db.commit()
    return count


# --------------------------------------------------------------------------- lecture
def _is_owner(analysis: Analysis, user: User) -> bool:
    return analysis.contract.user_id == user.id


def _is_shared_with(db: Session, analysis_id: uuid.UUID, user: User) -> bool:
    if user.role != "juriste":
        return False
    return db.scalar(
        select(AnalysisShare.id).join(LawyerProfile, LawyerProfile.user_id == AnalysisShare.lawyer_id)
        .where(AnalysisShare.analysis_id == analysis_id, AnalysisShare.lawyer_id == user.id,
               LawyerProfile.status == "approved").limit(1)
    ) is not None


def _load(db: Session, analysis_id: uuid.UUID) -> Analysis | None:
    return db.scalar(select(Analysis).where(Analysis.id == analysis_id).options(
        selectinload(Analysis.contract),
        selectinload(Analysis.clauses).selectinload(ClauseAnalysis.sources).selectinload(ClauseSource.article),
        selectinload(Analysis.annotations).selectinload(Annotation.author),
    ))


def get_readable(db: Session, user: User, analysis_id: uuid.UUID) -> Analysis:
    analysis = _load(db, analysis_id)
    if analysis is None or not (_is_owner(analysis, user) or _is_shared_with(db, analysis_id, user)):
        raise NotFoundError("Analyse introuvable.")
    return analysis


def get_owned(db: Session, user: User, analysis_id: uuid.UUID) -> Analysis:
    analysis = _load(db, analysis_id)
    if analysis is None or not _is_owner(analysis, user):
        raise NotFoundError("Analyse introuvable.")
    return analysis


def _period(query, date_from: date | None, date_to: date | None):
    if date_from:
        query = query.where(Analysis.created_at >= datetime.combine(date_from, time.min, tzinfo=UTC))
    if date_to:
        query = query.where(Analysis.created_at <= datetime.combine(date_to, time.max, tzinfo=UTC))
    return query


def history(db: Session, user: User, *, status: str | None, contract_id: uuid.UUID | None,
            date_from: date | None, date_to: date | None, page: int, size: int) -> tuple[list[Analysis], int]:
    """US-09 : historique paginé, filtrable par date, statut et contrat."""
    query = select(Analysis).join(Contract).where(Contract.user_id == user.id)
    if status:
        query = query.where(Analysis.status == status)
    if contract_id:
        query = query.where(Analysis.contract_id == contract_id)
    query = _period(query, date_from, date_to)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.options(selectinload(Analysis.contract)).order_by(Analysis.created_at.desc())
                       .offset((page - 1) * size).limit(size)).all()
    return list(items), total


def shared_with_lawyer(db: Session, lawyer: User, page: int, size: int) -> tuple[list[Analysis], int]:
    query = select(Analysis).join(AnalysisShare, AnalysisShare.analysis_id == Analysis.id).where(
        AnalysisShare.lawyer_id == lawyer.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.options(selectinload(Analysis.contract)).order_by(AnalysisShare.created_at.desc())
                       .offset((page - 1) * size).limit(size)).all()
    return list(items), total


def delete(db: Session, user: User, analysis_id: uuid.UUID, ip: str | None) -> None:
    analysis = get_owned(db, user, analysis_id)
    db.delete(analysis)
    audit_service.record(db, "analysis.delete", actor_id=user.id, target_type="analysis", target_id=analysis_id, ip=ip)
    db.commit()


# --------------------------------------------------------------------------- partage avec un juriste
def _approved_lawyer(db: Session, lawyer_id: uuid.UUID) -> User:
    lawyer = db.get(User, lawyer_id)
    profile = db.get(LawyerProfile, lawyer_id)
    if lawyer is None or lawyer.role != "juriste" or not lawyer.is_active or profile is None or profile.status != "approved":
        raise NotFoundError("Juriste introuvable ou non validé.")
    return lawyer


def list_shares(db: Session, user: User, analysis_id: uuid.UUID) -> list[ShareOut]:
    get_owned(db, user, analysis_id)
    rows = db.execute(select(AnalysisShare, User).join(User, User.id == AnalysisShare.lawyer_id)
                      .where(AnalysisShare.analysis_id == analysis_id).order_by(AnalysisShare.created_at)).all()
    return [ShareOut(lawyer_id=u.id, lawyer_name=u.full_name, lawyer_email=u.email, created_at=s.created_at)
            for s, u in rows]


def share(db: Session, user: User, analysis_id: uuid.UUID, lawyer_id: uuid.UUID, ip: str | None) -> ShareOut:
    analysis = get_owned(db, user, analysis_id)
    if analysis.status != "success":
        raise ConflictError("Seule une analyse terminée peut être partagée.")
    lawyer = _approved_lawyer(db, lawyer_id)
    if db.scalar(select(AnalysisShare.id).where(AnalysisShare.analysis_id == analysis_id,
                                                AnalysisShare.lawyer_id == lawyer_id)):
        raise ConflictError("Analyse déjà partagée avec ce juriste.")
    s = AnalysisShare(analysis_id=analysis_id, lawyer_id=lawyer_id)
    db.add(s)
    audit_service.record(db, "analysis.share", actor_id=user.id, target_type="analysis", target_id=analysis_id,
                         ip=ip, details={"lawyer_id": str(lawyer_id)})
    db.commit()
    return ShareOut(lawyer_id=lawyer.id, lawyer_name=lawyer.full_name, lawyer_email=lawyer.email, created_at=s.created_at)


def unshare(db: Session, user: User, analysis_id: uuid.UUID, lawyer_id: uuid.UUID, ip: str | None) -> None:
    get_owned(db, user, analysis_id)
    s = db.scalar(select(AnalysisShare).where(AnalysisShare.analysis_id == analysis_id,
                                              AnalysisShare.lawyer_id == lawyer_id))
    if s is None:
        raise NotFoundError("Partage introuvable.")
    db.delete(s)
    audit_service.record(db, "analysis.unshare", actor_id=user.id, target_type="analysis", target_id=analysis_id,
                         ip=ip, details={"lawyer_id": str(lawyer_id)})
    db.commit()


# --------------------------------------------------------------------------- annotations des juristes
def list_annotations(db: Session, user: User, analysis_id: uuid.UUID) -> list[AnnotationOut]:
    return [to_annotation(a) for a in get_readable(db, user, analysis_id).annotations]


def annotate(db: Session, user: User, analysis_id: uuid.UUID, data: AnnotationCreate, ip: str | None) -> AnnotationOut:
    if not _is_shared_with(db, analysis_id, user):
        raise NotFoundError("Analyse introuvable.")  # seul un juriste validé destinataire du partage annote
    if data.clause_id and not db.scalar(select(ClauseAnalysis.id).where(
            ClauseAnalysis.id == data.clause_id, ClauseAnalysis.analysis_id == analysis_id)):
        raise NotFoundError("Clause introuvable dans cette analyse.")
    annotation = Annotation(analysis_id=analysis_id, clause_analysis_id=data.clause_id, author_id=user.id,
                            decision=data.decision, body=data.body.strip())
    db.add(annotation)
    db.flush()
    audit_service.record(db, "annotation.create", actor_id=user.id, target_type="analysis", target_id=analysis_id, ip=ip)
    db.commit()
    db.refresh(annotation)
    return to_annotation(annotation)


def _own_annotation(db: Session, user: User, annotation_id: uuid.UUID) -> Annotation:
    annotation = db.get(Annotation, annotation_id)
    if annotation is None or not _is_shared_with(db, annotation.analysis_id, user):
        raise NotFoundError("Annotation introuvable.")
    if annotation.author_id != user.id:
        raise PermissionDeniedError("Seul l'auteur peut modifier ou supprimer cette annotation.")
    return annotation


def update_annotation(db: Session, user: User, annotation_id: uuid.UUID, data: AnnotationUpdate) -> AnnotationOut:
    annotation = _own_annotation(db, user, annotation_id)
    if data.body is not None:
        annotation.body = data.body.strip()
    if "decision" in data.model_fields_set:
        annotation.decision = data.decision
    db.commit()
    db.refresh(annotation)
    return to_annotation(annotation)


def delete_annotation(db: Session, user: User, annotation_id: uuid.UUID) -> None:
    db.delete(_own_annotation(db, user, annotation_id))
    db.commit()


# --------------------------------------------------------------------------- conversion en DTO
def to_summary(a: Analysis) -> AnalysisSummary:
    return AnalysisSummary(
        id=a.id, contract_id=a.contract_id, contract_title=a.contract.title, status=a.status, mode=a.mode,
        global_risk_level=a.global_risk_level, needs_professional=a.needs_professional, latency_ms=a.latency_ms,
        created_at=a.created_at, updated_at=a.updated_at,
    )


def to_annotation(a: Annotation) -> AnnotationOut:
    return AnnotationOut(
        id=a.id, clause_analysis_id=a.clause_analysis_id, author_id=a.author_id, author_name=a.author.full_name,
        decision=a.decision, body=a.body, created_at=a.created_at, updated_at=a.updated_at,
    )


def to_detail(a: Analysis, viewer: User | None = None) -> AnalysisDetail:
    clauses = []
    for c in a.clauses:
        clauses.append(ClauseOut(
            id=c.id, position=c.position, title=c.title, clause_text=c.clause_text, category=c.category,
            status=c.status, risk_level=c.risk_level, explanation=c.explanation,
            suggested_correction=c.suggested_correction, rule_quote=c.rule_quote, clause_value=c.clause_value,
            comparison=c.comparison,
            sources=[SourceOut(article_ref=s.article.article_ref, extract=s.extract, retrieval_score=s.retrieval_score)
                     for s in c.sources],
        ))
    counts = {k: sum(c.status == k for c in clauses) for k in ("conforme", "non_conforme", "a_verifier")}
    rate = round(sum(bool(c.sources) for c in clauses) / len(clauses), 3) if clauses else None
    return AnalysisDetail(
        **to_summary(a).model_dump(), error_message=a.error_message,
        access="shared" if viewer is not None and a.contract.user_id != viewer.id else "owner", verdict_counts=counts, source_backed_rate=rate, llm_model=a.llm_model,
        embedding_model=a.embedding_model, prompt_version=a.prompt_version, clauses=clauses,
        annotations=[to_annotation(x) for x in a.annotations],
    )
