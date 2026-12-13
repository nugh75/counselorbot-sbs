"""Endpoint survey + feedback strategie (pubblici e admin)."""
import hashlib
import json
import logging
from types import SimpleNamespace
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import (
    administration_context,
    auth,
    class_access,
    content_version_service,
    database,
    experimental_directives,
    i18n_fields,
    models,
    recommendation_service,
    schemas,
    scoring_service,
    stage_layout,
)
from ..ai_service import AIService
from ..anonymous_codes import get_or_create_anonymous_research_code
from ..control_markers import strip_control_markers
from ..diagram_blocks import strip_for_speech
from ..dynamic_registry import DynamicInstrumentSet
from ..message_diagrams import attach_message_diagrams
from ..pdf_generator import generate_questionnaire_pdf
from ..privacy.consent import record_legacy_choice
from ..strategy_memory import (
    APPROVED_STRATEGIES_CONFIG_KEY,
    shared_response_memory,
    strategy_memory,
)
from ..validation_export import (
    build_validation_csv,
    validation_query,
    validation_summary,
)
from ..visual_tools import load_workspace

router = APIRouter()
get_db = database.get_personal_ai_db
logger = logging.getLogger(__name__)

# Strumenti con risultati propri: i questionari e Idea + i due percorsi evento.
# I percorsi Obiettivo restano fuori: la sintesi precompila gli obiettivi.
HISTORIC_SURVEY_TYPES = (
    "QSA", "QSAr", "ZTPI", "SAVICKAS", "QPCS", "QPCC", "QAP", "RIASEC", "IDEA",
    "EVENTO_STUDIO", "EVENTO_PROFESSIONALE", "FUTURO",
)
INSTRUMENT_TYPES = DynamicInstrumentSet(HISTORIC_SURVEY_TYPES)


def _get_owned_questionnaire_result(session_id: str, current_user: dict, db: Session):
    result = db.query(models.QuestionnaireResult).filter(
        models.QuestionnaireResult.session_id == session_id
    ).first()
    if not result:
        practice = db.query(models.TeacherPracticeResult).filter(
            models.TeacherPracticeResult.session_id == session_id
        ).first()
        if practice:
            if not current_user.get("is_admin") and practice.owner_username != current_user.get("username"):
                raise HTTPException(status_code=403, detail="Azione non consentita")
            return practice
        binding = db.query(models.ClassPathDeepDiveSession).filter_by(session_id=session_id).first()
        bound = db.get(models.QuestionnaireResult, binding.result_id) if binding else None
        if bound:
            if not current_user.get("is_admin") and binding.username != current_user.get("username"):
                raise HTTPException(status_code=403, detail="Azione non consentita")
            # A plan's results analysis has its own session: read its conversation
            # on the bound result, without touching the result row.
            return SimpleNamespace(
                id=bound.id, session_id=binding.session_id, username=bound.username,
                questionnaire_type=bound.questionnaire_type, scores=bound.scores,
                submitted_at=bound.submitted_at,
            )
        raise HTTPException(status_code=404, detail="Risultato non trovato")
    if not current_user.get("is_admin") and result.username != current_user.get("username"):
        raise HTTPException(status_code=403, detail="Azione non consentita")
    return result


def _normalize_instrument(questionnaire_type: str) -> str:
    for code in INSTRUMENT_TYPES:
        if code.lower() == str(questionnaire_type or "").lower():
            return code
    raise HTTPException(status_code=404, detail="Strumento non supportato")


def _normalize_validation_metadata(metadata: Optional[dict], username: Optional[str], db: Session) -> dict:
    # Credentials and grants are never persisted in research metadata.
    normalized = administration_context.strip_secrets(dict(metadata or {}))
    if username:
        code = get_or_create_anonymous_research_code(db, username)
        normalized["participant_code"] = code
        normalized["anonymous_research_code"] = code
        normalized["participant_code_source"] = "server_db"
    return normalized


def _metadata_study_code(metadata: dict) -> Optional[str]:
    for key in ("study_code", "study"):
        value = metadata.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().upper()
    return None


def _plan_researcher_names(db: Session, plan_id: int) -> list[str]:
    links = (
        db.query(models.AdministrationPlanResearcher)
        .filter(models.AdministrationPlanResearcher.plan_id == plan_id)
        .order_by(models.AdministrationPlanResearcher.id.asc())
        .all()
    )
    contact_ids = [link.research_contact_id for link in links if link.research_contact_id]
    contacts = {
        contact.id: contact
        for contact in db.query(models.ResearchContact)
        .filter(models.ResearchContact.id.in_(contact_ids))
        .all()
    } if contact_ids else {}
    names = []
    for link in links:
        if link.research_contact_id and link.research_contact_id in contacts:
            names.append(contacts[link.research_contact_id].name)
        elif link.external_name:
            names.append(link.external_name)
    return names


def _resolve_administration_context(db: Session, metadata: dict, username: Optional[str] = None,
                                    grant: Optional[str] = None,
                                    instrument_code: Optional[str] = None) -> tuple[Optional[int], Optional[int]]:
    study_code = _metadata_study_code(metadata)
    if not study_code:
        return None, None

    plan = (
        db.query(models.AdministrationPlan)
        .filter(func.upper(models.AdministrationPlan.code) == study_code)
        .first()
    )
    if plan:
        # Shared contract: raises before any result or validation row is added.
        administration_context.require_result_context(db, plan.id, username, grant, instrument_code)
        institution = db.get(models.Institution, plan.institution_id) if plan.institution_id else None
        researcher_names = _plan_researcher_names(db, plan.id)
        metadata.update({
            "administration_plan_id": plan.id,
            "administration_plan_code": plan.code,
            "administration_plan_title": plan.title,
            "administration_plan_instrument_code": plan.instrument_code,
            "administration_plan_locale": plan.locale,
            "administration_plan_scheduled_at": plan.scheduled_at.isoformat() if plan.scheduled_at else "",
            "administration_plan_location": plan.location or "",
            "administration_plan_notes": plan.notes or "",
            "administration_plan_researchers": "; ".join(researcher_names),
            "administration_plan_institution_code": institution.institution_code if institution else None,
        })
        return plan.id, None

    contact = (
        db.query(models.ResearchContact)
        .filter(func.upper(models.ResearchContact.code) == study_code)
        .first()
    )
    if contact:
        metadata.update({
            "research_contact_id": contact.id,
            "research_contact_code": contact.code,
            "research_contact_name": contact.name,
            "research_contact_email": contact.email or "",
            "research_contact_institution": contact.institution or "",
        })
        return None, contact.id

    return None, None


@router.post("/survey", response_model=schemas.SurveyResponseSchema)
async def submit_survey(survey: schemas.SurveyCreate, db: Session = Depends(get_db)):
    """Submit an anonymous survey response (public endpoint)"""
    db_survey = models.SurveyResponse(**survey.model_dump())
    db.add(db_survey)
    record_legacy_choice(db, source="survey_feedback")
    db.commit()
    db.refresh(db_survey)
    return db_survey


@router.post("/strategy-feedback")
async def submit_strategy_feedback(feedback: schemas.StrategyFeedbackCreate, db: Session = Depends(get_db)):
    """Registra feedback anonimo e promuove risposte AI utili alla memoria condivisa."""
    strategies_config = db.query(models.Config).filter(models.Config.key == APPROVED_STRATEGIES_CONFIG_KEY).first()
    valid_ids = strategy_memory.approved_ids(strategies_config.value if strategies_config else None)
    accepted = [strategy_id for strategy_id in feedback.strategy_ids if strategy_id in valid_ids]
    for strategy_id in accepted:
        db.add(models.StrategyFeedback(
            strategy_id=strategy_id,
            questionnaire_type=feedback.questionnaire_type,
            phase=feedback.phase,
            language=feedback.language,
            helpful=feedback.helpful,
        ))
    response_recorded = bool(
        feedback.response_id
        and shared_response_memory.rate(db, feedback.response_id, feedback.helpful)
    )
    if not accepted and not response_recorded:
        raise HTTPException(status_code=400, detail="No valid feedback target supplied")
    db.commit()
    return {"status": "success", "recorded": len(accepted) + int(response_recorded)}


@router.get("/admin/surveys", response_model=List[schemas.SurveyResponseSchema])
async def get_surveys(skip: int = 0, limit: int = 100, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Get all survey responses (admin only)"""
    surveys = db.query(models.SurveyResponse).order_by(models.SurveyResponse.submitted_at.desc()).offset(skip).limit(limit).all()
    return surveys


@router.delete("/admin/survey/{survey_id}")
async def delete_survey(survey_id: int, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Delete a survey response (admin only)"""
    survey = db.query(models.SurveyResponse).filter(models.SurveyResponse.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="Survey not found")

    db.delete(survey)
    db.commit()
    return {"status": "success", "message": "Survey deleted"}


@router.get("/admin/strategy-feedback")
async def strategy_feedback_summary(current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Aggregati anonimi utili alla revisione editoriale delle strategie."""
    totals = {}
    for feedback in db.query(models.StrategyFeedback).all():
        row = totals.setdefault(feedback.strategy_id, {"strategy_id": feedback.strategy_id, "positive": 0, "negative": 0})
        row["positive" if feedback.helpful else "negative"] += 1
    return sorted(totals.values(), key=lambda row: (row["positive"] - row["negative"]), reverse=True)


@router.post("/questionnaire-result", response_model=schemas.QuestionnaireResultResponse)
async def submit_questionnaire_result(
    result: schemas.QuestionnaireResultCreate,
    identity: dict = Depends(auth.get_identity_view_as),
    db: Session = Depends(get_db),
):
    """Salva i risultati di un questionario completato (endpoint pubblico)."""
    class_access.require_tool(db, identity, result.questionnaire_type)
    username = identity.get("username") if identity.get("authenticated") else None
    administration_context.require_result_context(
        db, result.administration_plan_id, username, result.institution_grant, result.questionnaire_type)

    data = result.model_dump(exclude={"institution_grant"})
    data["username"] = username
    # Typed scores (or an empty agent-only start); the external origin is not proven.
    data.update(source="in-app", capture_method="manual_scores" if result.scores else "no_scores")

    db_result = models.QuestionnaireResult(**data)
    db.add(db_result)
    db.commit()
    db.refresh(db_result)
    return db_result


@router.get("/user/anonymous-research-code")
async def get_anonymous_research_code(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Restituisce il codice pseudonimo stabile per l'utente autenticato."""
    code = get_or_create_anonymous_research_code(db, current_user["username"])
    db.commit()
    return {"anonymous_research_code": code}


def _locale_unavailable_detail(e: "scoring_service.LocaleUnavailable") -> dict:
    return {
        "message": str(e),
        "locale": e.locale,
        "status": e.status,
        "available_locales": e.available,
    }


@router.get("/instruments")
async def list_instruments(
    db: Session = Depends(get_db),
    identity: dict = Depends(auth.get_identity_view_as),
):
    """Strumenti con, per ogni lingua, lo stato di certificazione.

    Alimenta selettore e pagina di somministrazione: quali lingue siano offerte
    non e' piu' una lista scritta a mano nel frontend.
    Filtra gli strumenti non attivi per gli studenti/utenti non-admin, mentre
    permette agli amministratori di vedere anche le bozze (is_active=False).
    """
    is_admin = bool(identity.get("is_admin"))
    query = db.query(models.Instrument)
    if not is_admin:
        query = query.filter(models.Instrument.is_active == True)

    out = []
    for instrument in query.order_by(models.Instrument.code).all():
        item_count = (
            db.query(models.QuestionnaireItem)
            .filter(
                models.QuestionnaireItem.instrument_code == instrument.code,
                models.QuestionnaireItem.active == True,
            )
            .count()
        )
        out.append({
            "code": instrument.code,
            "name_i18n": i18n_fields.merged_i18n(instrument, "name"),
            "status": instrument.status,
            "report_scale_type": instrument.report_scale_type,
            "is_active": bool(instrument.is_active),
            "tool_category": instrument.tool_category or "guided",
            "description_i18n": instrument.description_i18n or {},
            "target_audience": instrument.target_audience or "student",
            "icon": instrument.icon or "compass",
            "color_theme": instrument.color_theme or "blue",
            "interview_mode": instrument.interview_mode or "interactive",
            "item_count": 0 if instrument.code in scoring_service.IMPORT_ONLY_INSTRUMENTS else item_count,
            "locales": content_version_service.status_map(db, "instrument", instrument.code),
            "available_locales": [] if instrument.code in scoring_service.IMPORT_ONLY_INSTRUMENTS else content_version_service.served_locales(
                db, "instrument", instrument.code
            ),
        })
    return out


@router.get("/instruments/{code}/rules")
async def get_instrument_rules(code: str, locale: str = Query("en"), db: Session = Depends(get_db)):
    """Regole di scala leggibili (item->fattore, reverse, scala, fattori) per la vista frontend."""
    try:
        return scoring_service.get_rules(db, code, locale)
    except scoring_service.LocaleUnavailable as e:
        # 409, non 404: lo strumento esiste, quella lingua non e' ancora pronta.
        raise HTTPException(status_code=409, detail=_locale_unavailable_detail(e))
    except scoring_service.ScoringError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/instruments/{code}/score")
async def score_instrument(
    code: str,
    payload: schemas.ScoreRequest,
    identity: dict = Depends(auth.get_identity_view_as),
    db: Session = Depends(get_db),
):
    """Calcola il profilo lato server dalle risposte item-level e (opzionale) lo salva.

    Sostituisce il calcolo nel browser (PROGETTO §10.5). Ritorna il profilo completo;
    se save=True salva uno QuestionnaireResult con i punteggi stanine mappati.
    """
    class_access.require_tool(db, identity, code)
    try:
        profile = scoring_service.compute_profile(db, code, payload.locale, payload.answers)
    except scoring_service.LocaleUnavailable as e:
        raise HTTPException(status_code=409, detail=_locale_unavailable_detail(e))
    except scoring_service.ScoringError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if payload.save:
        username = identity.get("username") if identity.get("authenticated") else None
        if payload.save_validation and not username:
            raise HTTPException(
                status_code=401,
                detail="Authentication required to save validation responses with an anonymous research code",
            )
        factor_scores = scoring_service.mapped_result_scores(profile)
        # Context first: a rejected administration must not leave any write behind.
        context_metadata = dict(payload.response_metadata or {})
        administration_plan_id, research_contact_id = _resolve_administration_context(
            db, context_metadata, username, payload.institution_grant, code)
        response_metadata = _normalize_validation_metadata(context_metadata, username, db)
        db.add(models.QuestionnaireResult(
            session_id=payload.session_id,
            questionnaire_type=code,
            scores=factor_scores,
            username=username,
            administration_plan_id=administration_plan_id,
            research_contact_id=research_contact_id,
            locale=payload.locale,
            source="in-app",
            capture_method="item_runner",
            source_system="counselorbot",
        ))
        if payload.save_validation:
            db.add(models.ValidationResponse(
                session_id=payload.session_id,
                instrument_code=code,
                locale=payload.locale,
                version_label=(payload.version_label or "draft").strip() or "draft",
                answers={str(k): v for k, v in payload.answers.items()},
                factor_scores=factor_scores,
                response_metadata=response_metadata,
                username=username,
                administration_plan_id=administration_plan_id,
                research_contact_id=research_contact_id,
                duration_seconds=payload.duration_seconds,
            ))
        record_legacy_choice(db, source="administration_validation", subject=username,
                             choice=(payload.response_metadata or {}).get("consent"))
        db.commit()

    return profile


@router.get("/admin/validation/summary", response_model=schemas.ValidationSummaryResponse)
async def get_validation_summary(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    version_label: Optional[str] = Query(None),
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Statistiche rapide sul dataset grezzo disponibile per validazione."""
    return validation_summary(db, instrument_code, locale, version_label)


@router.get("/admin/validation/responses", response_model=List[schemas.ValidationResponseResponse])
async def get_validation_responses(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    version_label: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Risposte grezze item-level per controllo admin."""
    return (
        validation_query(db, instrument_code, locale, version_label)
        .order_by(models.ValidationResponse.submitted_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/admin/validation/export.csv")
async def export_validation_csv(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    version_label: Optional[str] = Query(None),
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Export CSV item-per-item per analisi in R/JASP/SPSS/Mplus."""
    rows = (
        validation_query(db, instrument_code, locale, version_label)
        .order_by(models.ValidationResponse.submitted_at.asc())
        .all()
    )
    csv_text = build_validation_csv(rows, db)
    suffix = "-".join(part for part in [instrument_code, locale, version_label] if part)
    filename = f"validation-responses{('-' + suffix) if suffix else ''}.csv"
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/user/questionnaire-results", response_model=List[schemas.QuestionnaireResultResponse])
async def get_user_questionnaire_results(
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Recupera i risultati dei questionari salvati dall'utente corrente (autenticato)."""
    results = db.query(models.QuestionnaireResult).filter(
        models.QuestionnaireResult.username == current_user["username"]
    ).order_by(models.QuestionnaireResult.submitted_at.desc()).all()
    return results


# Il libretto è confluito in letture, obiettivi e linea del tempo: i vecchi
# indirizzi rispondono 410 a chiunque, così un client rimasto indietro lo capisce.
_BOOKLET_ROUTES = (
    ("GET", "/user/student-booklets/instrument/{questionnaire_type}"),
    ("PUT", "/user/student-booklets/instrument/{questionnaire_type}"),
    ("POST", "/user/student-booklets/instrument/{questionnaire_type}"),
    ("GET", "/user/student-booklets/instrument/{questionnaire_type}/pdf"),
    ("GET", "/user/student-booklets/instrument/{questionnaire_type}/list"),
    ("GET", "/user/student-booklets/id/{booklet_id}"),
    ("PUT", "/user/student-booklets/id/{booklet_id}"),
    ("DELETE", "/user/student-booklets/id/{booklet_id}"),
    ("GET", "/user/student-booklets/id/{booklet_id}/pdf"),
    ("GET", "/user/student-booklets/{session_id}"),
    ("PUT", "/user/student-booklets/{session_id}"),
    ("GET", "/user/student-booklets/{session_id}/pdf"),
)


def _booklet_gone():
    raise HTTPException(410, "The booklet moved to results, goals and timeline")


for _method, _path in _BOOKLET_ROUTES:
    router.add_api_route(_path, _booklet_gone, methods=[_method], include_in_schema=False)


def _localized_strategy_field(
    db: Session, row: models.CertifiedStrategy, prefix: str, lang: str
) -> str:
    locale = content_version_service.served_locale(
        db, "certified_strategy", row.slug, lang, fallbacks=("it",)
    )
    return (i18n_fields.localized(row, prefix, locale) or "").strip() if locale else ""


@router.get("/user/certified-strategies")
async def list_certified_strategies_for_student(
    questionnaire_type: Optional[str] = Query(None, description="Strumento (QSA, QSAr, ...); facoltativo dal metodo degli obiettivi"),
    lang: str = Query("it", description="Lingua (it, en, es, fr, de, sv)"),
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Strategie certificate attive, filtrate per strumento (se dato), per il metodo degli obiettivi."""
    code = _normalize_instrument(questionnaire_type) if questionnaire_type else None
    language = (lang or "it").strip().lower().replace("_", "-").split("-", 1)[0]
    if language not in scoring_service.SUPPORTED_LOCALES:
        language = "it"
    rows = (
        db.query(models.CertifiedStrategy)
        .filter(
            models.CertifiedStrategy.status == "certified",
            models.CertifiedStrategy.is_active.is_(True),
        )
        .order_by(models.CertifiedStrategy.sort_order.asc(), models.CertifiedStrategy.id.asc())
        .all()
    )
    result = []
    for row in rows:
        scope = {item.upper() for item in (row.questionnaire_types or [])}
        if code and scope and code.upper() not in scope:
            continue
        name = _localized_strategy_field(db, row, "name", language)
        description = _localized_strategy_field(db, row, "description", language)
        if not (name or description):
            continue
        result.append({
            "slug": row.slug,
            "name": name,
            "recommended_when": _localized_strategy_field(db, row, "recommended_when", language),
            "description": description,
            "factor_codes": row.factor_codes or [],
        })
    return result


@router.get("/admin/questionnaire-results", response_model=List[schemas.QuestionnaireResultResponse])
async def get_questionnaire_results(
    skip: int = 0,
    limit: int = 100,
    questionnaire_type: Optional[str] = Query(None, description="Filtra per tipo (QSA, QSAr, ZTPI, SAVICKAS)"),
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Recupera i risultati dei questionari (solo admin). Pseudonimizzati su L1 salvo break-glass."""
    q = db.query(models.QuestionnaireResult)
    if questionnaire_type:
        q = q.filter(models.QuestionnaireResult.questionnaire_type == questionnaire_type)
    results = q.order_by(models.QuestionnaireResult.submitted_at.desc()).offset(skip).limit(limit).all()

    from ..privacy.authz import get_active_break_glass, is_l1, safe_subject_pid
    if is_l1():
        admin_username = str(current_user.get("username") or "").strip()
        output = []
        for r in results:
            bg = get_active_break_glass(db, admin_username, r.username or "", "result", str(r.id))
            if bg is not None:
                output.append(r)
            else:
                output.append(schemas.QuestionnaireResultResponse(
                    id=r.id,
                    session_id=r.session_id,
                    questionnaire_type=r.questionnaire_type,
                    scores=r.scores,
                    username=safe_subject_pid(db, r.username or "") if r.username else None,
                    submitted_at=r.submitted_at,
                    administration_plan_id=r.administration_plan_id,
                    research_contact_id=r.research_contact_id,
                    source=r.source,
                    capture_method=r.capture_method,
                    source_system=r.source_system,
                    source_record_id=r.source_record_id,
                    locale=r.locale,
                ))
        return output

    return results


@router.delete("/questionnaire-result/{session_id}")
async def delete_questionnaire_result(
    session_id: str,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Elimina un risultato di questionario associato all'utente corrente."""
    result = db.query(models.QuestionnaireResult).filter(
        models.QuestionnaireResult.session_id == session_id
    ).first()
    if not result:
        raise HTTPException(status_code=404, detail="Risultato non trovato")

    # Check ownership: only the user who created it (or an admin) can delete it
    if not current_user.get("is_admin") and result.username != current_user.get("username"):
        raise HTTPException(status_code=403, detail="Azione non consentita")

    db.delete(result)
    db.commit()
    return {"status": "success", "message": "Risultato eliminato con successo"}


PDF_SUMMARY_ACTION = "questionnaire_pdf_summary"
# Contratto della sintesi: cambia quando cambiano prompt o sezioni. Entra
# nell'impronta, cosi' una sintesi scritta col prompt vecchio non torna a galla.
SUMMARY_PROMPT_VERSION = "2"
# Quanta conversazione entra in una sola chiamata. Oltre, si riassume a
# scaglioni e poi si fondono le note: nessun pezzo di discussione resta fuori.
_SUMMARY_CHUNK_CHARS = 12000


_PDF_SUMMARY_FALLBACK = {
    "it": "La sintesi automatica non e' disponibile in questo momento. La trascrizione completa della discussione resta consultabile nelle pagine successive.",
    "en": "The automatic summary is not available right now. The full discussion transcript remains available in the following pages.",
    "es": "El resumen automático no está disponible en este momento. La transcripción completa de la conversación sigue disponible en las páginas siguientes.",
    "fr": "La synthèse automatique n'est pas disponible pour le moment. La transcription complète reste disponible dans les pages suivantes.",
    "de": "Die automatische Zusammenfassung ist momentan nicht verfügbar. Das vollständige Gesprächsprotokoll bleibt auf den folgenden Seiten verfügbar.",
    "sv": "Den automatiska sammanfattningen är inte tillgänglig just nu. Hela samtalsutskriften finns på följande sidor.",
}


# Il PDF breve non porta la trascrizione: rimandarci sarebbe una bugia.
_PDF_SUMMARY_FALLBACK_BRIEF = {
    "it": "La sintesi automatica non e' disponibile in questo momento: scarica il documento completo per rileggere la conversazione.",
    "en": "The automatic summary is not available right now: download the full document to read the conversation again.",
    "es": "El resumen automático no está disponible en este momento: descarga el documento completo para releer la conversación.",
    "fr": "La synthèse automatique n'est pas disponible pour le moment : télécharge le document complet pour relire la conversation.",
    "de": "Die automatische Zusammenfassung ist momentan nicht verfügbar: Lade das vollständige Dokument herunter, um das Gespräch noch einmal zu lesen.",
    "sv": "Den automatiska sammanfattningen är inte tillgänglig just nu: ladda ner det fullständiga dokumentet för att läsa samtalet igen.",
}


_PDF_SUMMARY_LANG_NAME = {
    "it": "Italian",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "sv": "Swedish",
}


def _pdf_language(lang: str) -> str:
    code = (lang or "it").split("-")[0].lower()
    return code if code in _PDF_SUMMARY_LANG_NAME else "it"


def _session_conversation_messages(db: Session, session_id: str, username: str | None = None) -> list[dict]:
    messages: list[dict] = []
    query = db.query(models.Log).filter(models.Log.action == "chat_message", models.Log.session_id == session_id)
    if username is not None:
        query = query.filter(models.Log.username == username)
    log_rows = query.order_by(models.Log.timestamp.asc()).all()
    for row in log_rows:
        d = row.details or {}
        user_input = (d.get("user_input") or "").strip()
        # Log scritti prima del filtro comune possono ancora contenere segnali.
        bot_response = strip_control_markers(d.get("bot_response"))
        if user_input:
            messages.append({"role": "student", "text": user_input})
        if bot_response:
            messages.append({"role": "counselor", "text": bot_response})
    # I diagrammi salvati a mano vivono in un log separato: senza riattaccarli
    # il PDF perde figure che lo studente vede accanto al messaggio in chat.
    return attach_message_diagrams(db, session_id, messages)


def _final_step_summary(
    db: Session,
    result: models.QuestionnaireResult,
) -> tuple[str | None, int | None]:
    """Ultima risposta dello step di sintesi dello strumento, con il suo id di log.

    L'id serve a sapere se la sintesi e' ancora attuale: da sola direbbe solo
    che qualcosa e' stato scritto, non quando.
    """
    steps = (
        db.query(models.GuidedStep)
        .filter(models.GuidedStep.questionnaire_type == result.questionnaire_type)
        .order_by(models.GuidedStep.sort_order.desc(), models.GuidedStep.id.desc())
        .all()
    )
    if not steps:
        return None, None

    summary_ids = {
        "QSA": "sl-synthesis",
        "QSAR": "qsar-synthesis",
        "ZTPI": "ztpi-btp",
        "SAVICKAS": "savickas-final",
        "QPCS": "qpcs-sintesi",
        "QPCC": "qpcc-sintesi",
        "QAP": "qap-sintesi",
        "IDEA": "idea-synthesis",
        "EVENTO_STUDIO": "evstudio-final",
        "EVENTO_PROFESSIONALE": "evprof-final",
        "FUTURO": "futuro-passo",
        "OBIETTIVO_STUDIO": "obbstudio-final",
        "OBIETTIVO_DOCENZA": "obbdocenza-final",
    }
    preferred_id = summary_ids.get((result.questionnaire_type or "").upper())
    final_step = next((step for step in steps if step.id == preferred_id), None)
    if final_step is None:
        final_step = next(
            (step for step in steps if (step.system_prompt_mode or "").endswith("-summary")),
            steps[0],
        )

    row = (
        db.query(models.Log)
        .filter(
            models.Log.action == "chat_message",
            models.Log.session_id == result.session_id,
            models.Log.phase.in_([final_step.id, "qsa-essential-summary"] if result.questionnaire_type == "QSA" else [final_step.id]),
        )
        .order_by(models.Log.timestamp.desc(), models.Log.id.desc())
        .first()
    )
    summary = strip_control_markers((row.details or {}).get("bot_response")) if row else ""
    return (summary or None), (row.id if row else None)


def _student_spoke_after(db: Session, session_id: str, log_id: int) -> bool:
    """Vero se lo studente ha ancora parlato dopo la sintesi dello step.

    Quello che la persona decide dopo la sintesi non e' dentro la sintesi:
    riservirla in silenzio consegnerebbe una fotografia vecchia.
    """
    rows = (
        db.query(models.Log)
        .filter(
            models.Log.action == "chat_message",
            models.Log.session_id == session_id,
            models.Log.id > log_id,
        )
        .all()
    )
    return any(((row.details or {}).get("user_input") or "").strip() for row in rows)


def _summary_fingerprint(
    *,
    messages: list[dict],
    scores: dict,
    recommendations: dict[str, list[dict]] | None,
    lang: str,
) -> str:
    """Impronta di tutto cio' da cui la sintesi dipende.

    Contare i turni non basta: correggere l'ultimo messaggio lascia il conto
    invariato e riconsegnerebbe la sintesi scritta prima della correzione.
    """
    payload = json.dumps(
        {
            "version": SUMMARY_PROMPT_VERSION,
            "lang": lang,
            "scores": scores or {},
            "messages": [[msg.get("role", ""), msg.get("text", "")] for msg in messages],
            "recommendations": recommendations or {},
        },
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cached_summary(db: Session, session_id: str, fingerprint: str) -> str | None:
    rows = (
        db.query(models.Log)
        .filter(models.Log.action == PDF_SUMMARY_ACTION, models.Log.session_id == session_id)
        .order_by(models.Log.timestamp.desc(), models.Log.id.desc())
        .all()
    )
    for row in rows:
        d = row.details or {}
        if d.get("fingerprint") == fingerprint:
            summary = (d.get("summary") or "").strip()
            if summary:
                return summary
    return None


def _store_summary(
    db: Session,
    *,
    result: models.QuestionnaireResult,
    lang: str,
    fingerprint: str,
    summary: str,
    source: str,
    turn_count: int,
) -> None:
    db.add(models.Log(
        session_id=result.session_id,
        action=PDF_SUMMARY_ACTION,
        questionnaire_type=result.questionnaire_type,
        details={
            "language": lang,
            "fingerprint": fingerprint,
            "source": source,
            "turn_count": turn_count,
            "summary": summary,
        },
    ))
    db.commit()


def _summary_chunks(messages: list[dict], lang: str) -> list[str]:
    from ..journey_context import transcript_chunks
    return transcript_chunks(messages, lang, _SUMMARY_CHUNK_CHARS)


_SUMMARY_SYSTEM_PROMPT = (
    "You write concise, student-facing counseling summaries. Avoid diagnosis. "
    "Use only what the questionnaire results, the listed certified material and the "
    "conversation support: never invent readings, exercises or personalised actions "
    "that are absent from that material or from what the student already decided."
)


def _ask_model(ai: AIService, user_prompt: str, session_id: str, *, max_tokens: int, provider: str = None, model: str = None) -> str | None:
    """Risposta del modello, o None quando non e' raggiungibile."""
    try:
        answer = ai.get_response(user_prompt, _SUMMARY_SYSTEM_PROMPT, "generic", max_tokens=max_tokens, provider=provider, model=model)
    except Exception as exc:
        logger.warning("Summary generation failed for session %s: %s", session_id, exc)
        return None
    return (answer or "").strip() or None


def _chunk_prompt(index: int, total: int, lang: str, chunk: str) -> str:
    return f"""
Write in {_PDF_SUMMARY_LANG_NAME[lang]}.

This is part {index} of {total} of a single counseling conversation, in order.

Take dense notes on this part: what the student said about themselves, the themes
discussed, the material proposed and, above all, the decisions, commitments and
corrections the student stated. Keep decisions and corrections in the student's own
words when they are short. Notes only, no preamble and no conclusions, at most 250 words.

Transcript of part {index}:
{chunk}
""".strip()


def _summary_prompt(
    *,
    questionnaire_type: str,
    scores: dict,
    material: str,
    strategies: str,
    transcript: str,
    lang: str,
    from_notes: bool,
) -> str:
    source = (
        "Ordered notes on consecutive parts of the conversation. Later parts are more "
        "recent: where they disagree with earlier ones, the later statement is the one that holds"
        if from_notes
        else "Conversation transcript"
    )
    return f"""
Write in {_PDF_SUMMARY_LANG_NAME[lang]}.

Questionnaire: {questionnaire_type}
Scores: {scores or '-'}
Certified readings and strategies shown to the student:
{material}
Certified or retrieved strategies mentioned in the conversation:
{strategies}

{source}:
{transcript}

Create a short Markdown summary with these four sections:
1. Discussion summary
2. Main results or themes
3. Suggested strategies
4. First practical steps

Report the decisions the student actually made and, where they changed their mind,
the version that holds at the end. Keep it concrete, warm, and useful for the
student. Maximum 350 words.
""".strip()


def _summary_material(recommendations: dict[str, list[dict]] | None) -> str:
    """Le voci certificate ancora in piedi: il modello non puo' andare oltre."""
    lines: list[str] = []
    for item in (recommendations or {}).get("reading") or []:
        if _recommendation_status(item) == "dismissed":
            continue
        lines.append(json.dumps({"type": "reading", **item}, ensure_ascii=False))
    for item in (recommendations or {}).get("strategy") or []:
        if _recommendation_status(item) == "dismissed":
            continue
        lines.append(json.dumps({"type": "strategy", **item}, ensure_ascii=False))
    return "\n".join(dict.fromkeys(line for line in lines if line.strip())) or "-"


def _recommendation_status(item: dict) -> str:
    return str(item.get("status") or "proposed").strip().lower()


def _generate_summary(
    db: Session,
    *,
    result: models.QuestionnaireResult,
    scores: dict,
    messages: list[dict],
    recommendations: dict[str, list[dict]] | None,
    lang: str,
) -> str | None:
    chunks = _summary_chunks(messages, lang)
    if not chunks:
        return None
    last_log = (
        db.query(models.Log)
        .filter(models.Log.session_id == result.session_id, models.Log.action == "chat_message")
        .order_by(models.Log.id.desc())
        .first()
    )
    provider = last_log.provider if last_log else None
    model = last_log.model_name if last_log else None
    ai = AIService(db, username=result.username)
    from_notes = False
    while len(chunks) > 1:
        notes: list[str] = []
        for index, chunk in enumerate(chunks, start=1):
            note = _ask_model(ai, _chunk_prompt(index, len(chunks), lang, chunk), result.session_id, max_tokens=700, provider=provider, model=model)
            if note is None:
                return None
            notes.append(f"[Part {index}/{len(chunks)}]\n{note}")
        combined = "\n\n".join(notes)
        if len(combined) >= sum(len(chunk) for chunk in chunks):
            # A provider ignoring the note limit must not create an endless reduction.
            return None
        chunks = [combined[start:start + _SUMMARY_CHUNK_CHARS]
                  for start in range(0, len(combined), _SUMMARY_CHUNK_CHARS)]
        from_notes = True
    transcript = chunks[0]
    return _ask_model(
        ai,
        _summary_prompt(
            questionnaire_type=result.questionnaire_type,
            scores=scores,
            material=_summary_material(recommendations),
            strategies="See the confirmed material above; proposed does not mean chosen.",
            transcript=transcript,
            lang=lang,
            from_notes=from_notes,
        ),
        result.session_id,
        max_tokens=900,
        provider=provider,
        model=model,
    )


def canonical_summary(
    db: Session,
    *,
    result: models.QuestionnaireResult,
    scores: dict,
    messages: list[dict],
    recommendations: dict[str, list[dict]] | None,
    lang: str,
    regenerate: bool = False,
) -> tuple[str | None, str]:
    """La sintesi che leggono sia l'anteprima sia il PDF, con il suo stato.

    Una sola sintesi per impronta: guardarla nel profilo e poi scaricarla non
    fa girare il modello due volte, e i due posti non possono divergere.
    """
    lang = _pdf_language(lang)
    if not messages:
        return None, "empty"
    fingerprint = _summary_fingerprint(
        messages=messages, scores=scores, recommendations=recommendations, lang=lang,
    )
    if not regenerate:
        cached = _cached_summary(db, result.session_id, fingerprint)
        if cached:
            return cached, "ready"
        step_summary, log_id = _final_step_summary(db, result)
        step_log = db.query(models.Log).filter(models.Log.id == log_id).first() if log_id is not None else None
        same_language = step_log and (step_log.details or {}).get("language") == lang
        choices_changed = any(item.get("status", "proposed") != "proposed" or item.get("helpful") is not None
                              for items in (recommendations or {}).values() for item in items)
        full_coverage = step_log and (step_log.details or {}).get("journey_coverage") == "complete"
        if step_summary and full_coverage and same_language and not choices_changed and not _student_spoke_after(db, result.session_id, log_id):
            _store_summary(
                db, result=result, lang=lang, fingerprint=fingerprint,
                summary=step_summary, source="guided_step", turn_count=len(messages),
            )
            return step_summary, "ready"

    summary = _generate_summary(
        db, result=result, scores=scores, messages=messages,
        recommendations=recommendations, lang=lang,
    )
    if not summary:
        return None, "unavailable"
    _store_summary(
        db, result=result, lang=lang, fingerprint=fingerprint,
        summary=summary, source="generated", turn_count=len(messages),
    )
    return summary, "ready"


def _summary_inputs(db: Session, result: models.QuestionnaireResult, lang: str) -> dict:
    """Gli stessi ingredienti per anteprima e PDF: impronta uguale, sintesi unica."""
    return {
        "result": result,
        "scores": result.scores if isinstance(result.scores, dict) else {},
        "messages": _session_conversation_messages(db, result.session_id),
        "recommendations": recommendation_service.list_for_session(
            db, session_id=result.session_id, username=result.username or "", language=_pdf_language(lang),
        ),
        "lang": lang,
    }


@router.get("/user/questionnaire-result/{session_id}/conversation")
async def get_user_session_conversation(
    session_id: str,
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Restituisce i messaggi della conversazione per una specifica sessione dell'utente."""
    _get_owned_questionnaire_result(session_id, current_user, db)
    return _session_conversation_messages(db, session_id)


def _stage_coverage_payload(db: Session, result: models.QuestionnaireResult, lang: str) -> dict | None:
    """Tappe svolte/mancanti del report (F6), solo con interruttore e percorso libero."""
    if not stage_layout.is_free_order(result.questionnaire_type):
        return None
    row = db.query(models.Config).filter(models.Config.key == experimental_directives.CONFIG_KEY).first()
    if not experimental_directives.is_enabled(
        {experimental_directives.CONFIG_KEY: row.value if row else ""}, "stage_coverage"
    ):
        return None
    progress = stage_layout.stage_progress(
        db, result.session_id, result.questionnaire_type, result.username or "",
    )
    return {
        "covered": stage_layout.stage_labels(db, progress.covered, lang),
        "missing": stage_layout.stage_labels(db, progress.missing, lang),
    }


@router.get("/user/questionnaire-result/{session_id}/summary")
async def get_user_session_summary(
    session_id: str,
    lang: str = Query("it", description="Lingua della sintesi (it, en, es, fr, de, sv)"),
    regenerate: bool = Query(False, description="Riscrive la sintesi anche quando ne esiste una in cache"),
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Anteprima della sintesi: e' lo stesso testo che finisce nel PDF."""
    result = _get_owned_questionnaire_result(session_id, current_user, db)
    summary, status = canonical_summary(
        db, **_summary_inputs(db, result, lang), regenerate=regenerate,
    )
    payload = {"summary": summary, "status": status}
    coverage = _stage_coverage_payload(db, result, lang)
    if coverage is not None:
        payload["stage_coverage"] = coverage
    return payload


@router.get("/questionnaire-result/{session_id}/pdf")
async def download_questionnaire_pdf(
    session_id: str,
    lang: str = Query("it", description="Lingua del PDF (it, en, es, fr, de, sv)"),
    mode: Literal["brief", "full"] = Query("full", description="full: dettaglio e trascrizione; brief: sintesi, consigli e diagrammi"),
    current_user: dict = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Scarica il PDF con i risultati del questionario per una sessione."""
    result = _get_owned_questionnaire_result(session_id, current_user, db)
    return questionnaire_pdf_response(db, result, lang=lang, mode=mode)


def questionnaire_pdf_response(db: Session, result: models.QuestionnaireResult, *, lang: str, mode: str = "full"):
    """Same student document, after the caller has authorized this exact result."""

    # ponytail: usa solo user_input (la vera interazione studente).
    # effective_user_input contiene il prompt di sistema inglese dei guided
    # step: non è una vera interazione e non va nel PDF studente.
    inputs = _summary_inputs(db, result, lang)
    summary_text, summary_status = canonical_summary(db, **inputs)
    brief = (mode or "full").strip().lower() == "brief"
    if summary_status == "unavailable":
        # Il PDF dice perche' la sintesi manca e rimanda dove il testo resta.
        fallback = _PDF_SUMMARY_FALLBACK_BRIEF if brief else _PDF_SUMMARY_FALLBACK
        summary_text = fallback[_pdf_language(lang)]

    pdf_bytes = generate_questionnaire_pdf(
        questionnaire_type=result.questionnaire_type,
        scores=inputs["scores"],
        session_id=result.session_id,
        submitted_at=str(result.submitted_at) if result.submitted_at else None,
        language=lang,
        messages=inputs["messages"] or None,
        summary_text=summary_text,
        recommendations=inputs["recommendations"],
        visual_workspace=load_workspace(db, result.session_id, result.username or "")["workspace"],
        mode="brief" if brief else "full",
        stage_coverage=_stage_coverage_payload(db, result, lang),
    )

    filename = f"counselorbot_{result.questionnaire_type}_{result.id}{'_brief' if brief else ''}.pdf"
    return Response(
        content=pdf_bytes.read(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Summary-Status": summary_status,
        },
    )
