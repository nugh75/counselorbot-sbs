"""Endpoint admin + identità utente (/auth/me, /admin/*)."""
import io
import json
import os
import time
from datetime import UTC, datetime, timedelta, timezone
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import cast, func, or_
from sqlalchemy import text as sa_text
from sqlalchemy.orm import Session
from sqlalchemy.types import Text
from starlette.concurrency import run_in_threadpool

from .. import (
    auth,
    content_version_service,
    database,
    models,
    openrouter_capabilities,
    pii,
    pii_ner,
    prompt_revisions,
    schemas,
)
from ..ai_service import AIService, configured_fallback_targets
from ..api_secrets import (
    API_KEY_ENV_MAP,
    provider_from_config_key,
    resolve_api_secret,
    resolve_api_secrets,
)
from ..content_versions import CATALOG_CONTENT_TYPES, CONTENT_TYPES, ContentVersionError
from ..db_compat import xact_lock
from ..dynamic_registry import invalidate_instrument_cache
from ..local_llm import LLAMACPP_KEY_CONFIG
from ..test_accounts import real_log
from ..training_dataset import (
    APPROVED_EXPORT_STATUSES,
    VALID_REVIEW_STATUSES,
    build_training_jsonl,
    generate_qsa_examples,
    training_query,
    training_summary,
)
from .chatgpt import browser_mutation

router = APIRouter()
get_db = database.get_db

# Privacy settings and the endpoints that receive chats (and the local server key): admins only.
ADMIN_ONLY_CONFIG_KEYS = {
    'external_pii_redact', 'external_pii_fallback', 'pii_ner_enabled', 'pii_ner_model',
    'ollama_ip', 'llamacpp_url', 'omniroute_url',
    'transcription_engine', 'transcription_model',
}

_KNOWN_LOG_PROVIDERS = {
    "openai",
    "anthropic",
    "gemini",
    "mistral",
    "openrouter",
    "omniroute",
    "ollama",
    "llamacpp",
    "unknown",
}


@router.get("/auth/me")
async def read_me(request: Request):
    """Identità dell'utente corrente verificata tramite ai4auth."""
    return await auth.get_identity(request)


# --- Admin Config Endpoints ---


def _to_float(value, field: str) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail=f"{field} non valido (numero atteso)")


def _multi_values(value: Optional[str]) -> List[str]:
    """Spezza un filtro multi-valore (CSV) in lista deduplicata, ordine preservato.

    Permette alla UI di mandare piu' username / codici anonimi / conversazioni separati da virgola
    (multiscelta) mantenendo retro-compatibile il valore singolo.
    """
    if not value:
        return []
    seen: dict = {}
    for part in value.split(","):
        cleaned = part.strip()
        if cleaned and cleaned not in seen:
            seen[cleaned] = None
    return list(seen.keys())


def _conversation_id_detail_match(details_text, conversation_id: str):
    return details_text.ilike(f'%\"conversation_id\"%\"{conversation_id}\"%')


def _apply_log_filters(
    q,
    *,
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    search: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: Optional[bool] = None,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: Optional[bool] = None,
):
    """Applica i filtri comuni a una query su models.Log. Muta e ritorna `q`."""
    if session_id:
        q = q.filter(models.Log.session_id == session_id)
    conversation_ids = _multi_values(conversation_id)
    if conversation_ids:
        details_text = cast(models.Log.details, Text)
        clauses = []
        for conv_id in conversation_ids:
            clauses.extend([
                models.Log.conversation_id == conv_id,
                models.Log.session_id == conv_id,
                _conversation_id_detail_match(details_text, conv_id),
            ])
        q = q.filter(or_(*clauses))
    actions = _multi_values(action)
    if actions:
        q = q.filter(models.Log.action.in_(actions))
    providers = _multi_values(provider)
    if providers:
        clauses = [models.Log.provider.in_(providers)]
        for prov in providers:
            clauses.append(cast(models.Log.details, Text).ilike(f'%\"provider\"%{prov}%'))
        q = q.filter(or_(*clauses))
    qtypes = _multi_values(questionnaire_type)
    if qtypes:
        clauses = [models.Log.questionnaire_type.in_(qtypes)]
        for qt in qtypes:
            clauses.append(cast(models.Log.details, Text).ilike(f'%\"questionnaire_type\"%{qt}%'))
        q = q.filter(or_(*clauses))
    usernames = _multi_values(username)
    if usernames:
        q = q.filter(models.Log.username.in_(usernames))
    anon_codes = _multi_values(anonymous_research_code)
    if anon_codes:
        q = q.filter(models.Log.anonymous_research_code.in_(anon_codes))
    models_list = _multi_values(model)
    if models_list:
        clauses = [models.Log.model_name.in_(models_list)]
        for md in models_list:
            clauses.append(cast(models.Log.details, Text).ilike(f'%\"model\"%{md}%'))
        q = q.filter(or_(*clauses))
    phases = _multi_values(phase)
    if phases:
        q = q.filter(models.Log.phase.in_(phases))
    modes = _multi_values(mode)
    if modes:
        q = q.filter(models.Log.mode.in_(modes))
    if paid_only:
        q = q.filter(models.Log.cost_usd.isnot(None), models.Log.cost_usd > 0)
    cmin = _to_float(cost_min, "cost_min")
    if cmin is not None:
        q = q.filter(models.Log.cost_usd >= cmin)
    cmax = _to_float(cost_max, "cost_max")
    if cmax is not None:
        q = q.filter(models.Log.cost_usd <= cmax)
    if has_pii:
        txt = cast(models.Log.details, Text)
        q = q.filter(or_(txt.ilike("%[email]%"), txt.ilike("%[telefono]%"), txt.ilike("%[cf]%")))
    if feedback in ("helpful", "not_helpful", "unrated"):
        # Sottoquery sui response_id valorizzati in shared_chat_responses, per
        # evitare join che duplicherebbero le righe o confliggerebbero con il
        # join feedback gia' presente in logs_stats.
        rated_ids = q.session.query(models.SharedChatResponse.id).filter(
            models.SharedChatResponse.helpful.isnot(None)
        )
        if feedback == "unrated":
            q = q.filter(or_(
                models.Log.response_id.is_(None),
                models.Log.response_id.notin_(rated_ids),
            ))
        else:
            want = feedback == "helpful"
            wanted_ids = q.session.query(models.SharedChatResponse.id).filter(
                models.SharedChatResponse.helpful.is_(want)
            )
            q = q.filter(models.Log.response_id.in_(wanted_ids))
    if from_date:
        try:
            q = q.filter(models.Log.timestamp >= datetime.fromisoformat(from_date))
        except ValueError:
            raise HTTPException(status_code=400, detail="from_date non valido (usa ISO 8601)")
    if to_date:
        try:
            q = q.filter(models.Log.timestamp <= datetime.fromisoformat(to_date))
        except ValueError:
            raise HTTPException(status_code=400, detail="to_date non valido (usa ISO 8601)")
    if search:
        # Ricerca case-insensitive nel JSON details (CAST details AS TEXT).
        # details e' JSON: serve il cast.
        like = f"%{search.lower()}%"
        q = q.filter(cast(models.Log.details, Text).ilike(like))
    return q


def _details_dict(details) -> dict:
    if isinstance(details, dict):
        return details
    if isinstance(details, str):
        try:
            parsed = json.loads(details)
            return parsed if isinstance(parsed, dict) else {}
        except (ValueError, TypeError):
            return {}
    return {}


def _text_value(value) -> Optional[str]:
    if value in (None, ""):
        return None
    if isinstance(value, str):
        return value.strip() or None
    return str(value)


def _looks_like_provider(value: Optional[str]) -> bool:
    return bool(value and value.strip().lower() in _KNOWN_LOG_PROVIDERS)


def _normalize_log_metadata(log: models.Log) -> models.Log:
    """Normalizza in risposta i log legacy.

    I vecchi record salvavano provider/model/questionnaire_type solo nel JSON
    details. Inoltre eventuali valori modello finiti per errore in provider non
    devono alimentare la tendina provider.
    """
    details = _details_dict(log.details)
    provider = _text_value(getattr(log, "provider", None))
    model_name = _text_value(getattr(log, "model_name", None))
    details_provider = _text_value(details.get("provider"))
    details_model = _text_value(details.get("model"))

    if not _looks_like_provider(provider):
        if _looks_like_provider(details_provider):
            if provider and not model_name and provider != details_provider:
                setattr(log, "model_name", provider)
            setattr(log, "provider", details_provider)
        else:
            if provider and not model_name:
                setattr(log, "model_name", provider)
            setattr(log, "provider", None)

    if not _text_value(getattr(log, "model_name", None)) and details_model:
        setattr(log, "model_name", details_model)
    if not _text_value(getattr(log, "questionnaire_type", None)):
        setattr(log, "questionnaire_type", _text_value(details.get("questionnaire_type")))
    if not _text_value(getattr(log, "phase", None)):
        setattr(log, "phase", _text_value(details.get("phase")) or _text_value(details.get("audience")))
    if not _text_value(getattr(log, "mode", None)):
        setattr(log, "mode", _text_value(details.get("mode")))
    if not _text_value(getattr(log, "conversation_id", None)):
        setattr(log, "conversation_id", _text_value(details.get("conversation_id")) or _text_value(log.session_id))
    return log


def _normalize_logs_metadata(logs: list[models.Log]) -> list[models.Log]:
    for log in logs:
        _normalize_log_metadata(log)
    return logs


def _attach_log_feedback(db: Session, logs: list[models.Log]) -> list[models.Log]:
    """Aggiunge `helpful` come attributo dinamico sui Log serializzati da Pydantic."""
    response_ids = sorted({log.response_id for log in logs if log.response_id})
    if not response_ids:
        return logs
    rows = (
        db.query(models.SharedChatResponse.id, models.SharedChatResponse.helpful)
        .filter(models.SharedChatResponse.id.in_(response_ids))
        .all()
    )
    helpful_by_id = {rid: helpful for rid, helpful in rows}
    for log in logs:
        setattr(log, "helpful", helpful_by_id.get(log.response_id))
    return logs


def _prepare_log_response(db: Session, logs: list[models.Log], current_user: Optional[Any] = None) -> list[models.Log]:
    _attach_log_feedback(db, logs)
    _normalize_logs_metadata(logs)

    from ..privacy.authz import get_active_break_glass, is_l1, safe_subject_pid
    if is_l1() and current_user:
        admin_username = str(current_user.get("username") if isinstance(current_user, dict) else getattr(current_user, "username", "") or "").strip()
        for log in logs:
            if not log.username:
                continue
            bg = get_active_break_glass(db, admin_username, log.username, "log", str(log.id))
            if bg is None:
                try:
                    db.expunge(log)
                except Exception:
                    pass
                log.username = safe_subject_pid(db, log.username)
                log.email = None
    return logs


def _log_retention_days(db: Session) -> int:
    cfg = db.query(models.Config).filter(models.Config.key == "log_retention_days").first()
    try:
        return int(cfg.value) if cfg and cfg.value not in (None, "") else 90
    except (ValueError, TypeError):
        return 90


def _retention_cutoff(days: int) -> datetime:
    return datetime.utcnow() - timedelta(days=days)


def _count_purgeable_logs(db: Session, days: int) -> int:
    if days <= 0:
        return 0
    dialect = database.engine.dialect.name
    try:
        if dialect == "postgresql":
            return int(db.execute(
                sa_text("SELECT count(*) FROM logs WHERE timestamp < now() - (:days || ' days')::interval"),
                {"days": days},
            ).scalar() or 0)
        return int(db.query(func.count(models.Log.id)).filter(models.Log.timestamp < _retention_cutoff(days)).scalar() or 0)
    except Exception:
        return 0


def _delete_purgeable_logs(db: Session, days: int) -> int:
    if days <= 0:
        return 0
    dialect = database.engine.dialect.name
    if dialect == "postgresql":
        result = db.execute(
            sa_text("DELETE FROM logs WHERE timestamp < now() - (:days || ' days')::interval"),
            {"days": days},
        )
        db.commit()
        return int(getattr(result, "rowcount", 0) or 0)
    deleted = (
        db.query(models.Log)
        .filter(models.Log.timestamp < _retention_cutoff(days))
        .delete(synchronize_session=False)
    )
    db.commit()
    return int(deleted or 0)


@router.get("/admin/logs/options")
async def log_filter_options(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Valori distinti per le tendine filtro, normalizzati sui log legacy."""
    logs = db.query(models.Log).order_by(models.Log.timestamp.desc()).limit(50000).all()
    _normalize_logs_metadata(logs)
    actions = sorted({log.action for log in logs if log.action})
    providers = sorted({
        log.provider for log in logs
        if _looks_like_provider(_text_value(log.provider))
    })
    questionnaire_types = sorted({
        log.questionnaire_type for log in logs
        if _text_value(log.questionnaire_type)
    })
    usernames = sorted({log.username for log in logs if _text_value(log.username)})
    anonymous_research_codes = sorted({
        _text_value(log.anonymous_research_code) for log in logs
        if _text_value(log.anonymous_research_code)
    })
    conversation_ids = sorted({
        _text_value(log.conversation_id) for log in logs
        if _text_value(log.conversation_id)
    })
    models_list = sorted({_text_value(log.model_name) for log in logs if _text_value(log.model_name)})
    phases = sorted({_text_value(log.phase) for log in logs if _text_value(log.phase)})
    modes = sorted({_text_value(log.mode) for log in logs if _text_value(log.mode)})
    return {
        "actions": actions,
        "providers": providers,
        "questionnaire_types": questionnaire_types,
        "usernames": usernames,
        "anonymous_research_codes": anonymous_research_codes,
        "conversation_ids": conversation_ids,
        "models": models_list,
        "phases": phases,
        "modes": modes,
    }


@router.get("/admin/logs", response_model=List[schemas.LogResponse])
async def read_logs(
    skip: int = 0,
    limit: int = 100,
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    q: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: bool = False,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: bool = False,
    sort: Optional[str] = "desc",
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Log conversazionali con filtri opzionali (sessione, azione, provider,
    questionario, username, range date, ricerca testuale nel details, modello,
    solo-a-pagamento, range costo, feedback, fase, mode, PII rilevata).
    ``sort`` controlla l'ordine temporale: "desc" (piu' recenti prima, default)
    o "asc" (cronologico crescente)."""
    query = db.query(models.Log)
    query = _apply_log_filters(
        query,
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=from_date, to_date=to_date, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    order_col = models.Log.timestamp.asc() if (sort or "desc").lower() == "asc" else models.Log.timestamp.desc()
    logs = query.order_by(order_col).offset(skip).limit(min(limit, 500)).all()
    return _prepare_log_response(db, logs, current_user=current_user)


@router.get("/admin/logs/count")
async def count_logs(
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    q: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: bool = False,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: bool = False,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Totale dei log corrispondenti ai filtri (per paginazione lato UI)."""
    query = db.query(func.count(models.Log.id))
    query = _apply_log_filters(
        query,
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=from_date, to_date=to_date, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    return {"count": int(query.scalar() or 0)}


@router.get("/admin/logs/session/{session_id}", response_model=List[schemas.LogResponse])
async def read_session_logs(
    session_id: str,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Ricostruisce un'intera conversazione: tutti i turni di una sessione,
    in ordine cronologico."""
    logs = (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id)
        .order_by(models.Log.timestamp.asc())
        .all()
    )
    return _prepare_log_response(db, logs, current_user=current_user)


@router.get("/admin/logs/conversation/{conversation_id}", response_model=List[schemas.LogResponse])
async def read_conversation_logs(
    conversation_id: str,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Ricostruisce tutti i turni con lo stesso conversation_id.

    Per compatibilita' con i record storici, se conversation_id non e' valorizzato
    usa anche session_id come chiave equivalente.
    """
    logs = (
        db.query(models.Log)
        .filter(or_(
            models.Log.conversation_id == conversation_id,
            models.Log.session_id == conversation_id,
            _conversation_id_detail_match(cast(models.Log.details, Text), conversation_id),
        ))
        .order_by(models.Log.timestamp.asc())
        .all()
    )
    return _prepare_log_response(db, logs, current_user=current_user)


@router.get("/admin/logs/stats")
async def logs_stats(
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    q: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: bool = False,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: bool = False,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Aggregati sui log: turni totali, sessioni distinte, split per
    action/provider/questionnaire_type, % feedback positivi (join
    shared_chat_responses via response_id)."""
    base = db.query(models.Log)
    base = _apply_log_filters(
        base,
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=from_date, to_date=to_date, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    base = base.filter(real_log())  # #835: no practice or demo turns in statistics

    total = base.count()
    distinct_sessions = (
        base.with_entities(models.Log.session_id).distinct().count()
    )
    distinct_conversations = (
        base.with_entities(func.coalesce(models.Log.conversation_id, models.Log.session_id)).distinct().count()
    )

    def _group(field):
        rows = base.with_entities(field, func.count(models.Log.id)).group_by(field).all()
        return {str(k) if k is not None else "(nessuno)": int(v) for k, v in rows}

    by_action = _group(models.Log.action)

    dialect = database.engine.dialect.name
    day_expr = func.date_trunc("day", models.Log.timestamp) if dialect == "postgresql" else func.date(models.Log.timestamp)
    turn_rows = (
        base.with_entities(day_expr.label("day"), func.count(models.Log.id))
        .group_by(day_expr)
        .order_by(day_expr.asc())
        .all()
    )
    turns_by_day = [
        {"date": day.isoformat() if hasattr(day, "isoformat") else str(day), "turns": int(count)}
        for day, count in turn_rows
    ]

    # Feedback: join con shared_chat_responses sui response_id valorizzati.
    feedback = {"rated": 0, "helpful": 0, "not_helpful": 0}
    try:
        rated_rows = (
            base.join(
                models.SharedChatResponse,
                models.Log.response_id == models.SharedChatResponse.id,
            )
            .filter(models.SharedChatResponse.helpful.isnot(None))
            .with_entities(models.SharedChatResponse.helpful)
            .all()
        )
        feedback["rated"] = len(rated_rows)
        feedback["helpful"] = sum(1 for r in rated_rows if r[0] is True)
        feedback["not_helpful"] = sum(1 for r in rated_rows if r[0] is False)
    except Exception:
        pass

    stat_logs = base.order_by(models.Log.timestamp.desc()).limit(50000).all()
    _normalize_logs_metadata(stat_logs)

    def _group_normalized(attr: str):
        out: dict[str, int] = {}
        for log in stat_logs:
            value = _text_value(getattr(log, attr, None)) or "(nessuno)"
            out[value] = out.get(value, 0) + 1
        return out

    by_provider = _group_normalized("provider")
    by_questionnaire = _group_normalized("questionnaire_type")

    positive_pct = round(100.0 * feedback["helpful"] / feedback["rated"], 1) if feedback["rated"] else 0.0

    return {
        "total": int(total),
        "distinct_sessions": int(distinct_sessions),
        "distinct_conversations": int(distinct_conversations),
        "by_action": by_action,
        "by_provider": by_provider,
        "by_questionnaire_type": by_questionnaire,
        "turns_by_day": turns_by_day,
        "feedback": feedback,
        "positive_feedback_pct": positive_pct,
    }


def _usage_tokens(usage) -> tuple[int, int]:
    """Estrae (prompt_tokens, completion_tokens) da un dict usage eterogeneo
    (OpenAI/OpenRouter: prompt/completion_tokens; Anthropic: input/output_tokens)."""
    if not isinstance(usage, dict):
        return 0, 0
    pin = usage.get("prompt_tokens") or usage.get("input_tokens") or 0
    pout = usage.get("completion_tokens") or usage.get("output_tokens") or 0
    try:
        return int(pin or 0), int(pout or 0)
    except (ValueError, TypeError):
        return 0, 0


def _runrate(cost_to_date: float, start: datetime, end: datetime, now: datetime) -> dict:
    """Proiezione lineare del costo di periodo basata sul ritmo finora (run-rate)."""
    elapsed = (now - start).total_seconds()
    total = (end - start).total_seconds()
    projected = cost_to_date / elapsed * total if elapsed > 0 else cost_to_date
    return {
        "cost_to_date": round(cost_to_date, 8),
        "projected_cost": round(projected, 8),
        "days_elapsed": round(elapsed / 86400.0, 2),
        "days_total": round(total / 86400.0, 2),
    }


def _cost_period_aggregate(db: Session, unit: str, filt: dict) -> list[dict]:
    """Somma costo + turni per periodo (week/month/year) sui due motori SQL.

    Calcolato su tutta la storia (i filtri data sono azzerati dal chiamante),
    rispettando gli altri filtri (provider/modello/questionario/...)."""
    period_col = func.date_trunc(unit, models.Log.timestamp)
    q = db.query(
        period_col.label("period"),
        func.coalesce(func.sum(models.Log.cost_usd), 0.0).label("cost"),
        func.count(models.Log.id).label("turns"),
    )
    q = _apply_log_filters(q, **filt)
    q = q.group_by(period_col).order_by(period_col)

    rows: list[dict] = []
    for period_dt, cost, turns in q.all():
        if period_dt is None:
            continue
        if unit == "week":
            label = period_dt.strftime("%G-W%V")
        elif unit == "month":
            label = period_dt.strftime("%Y-%m")
        else:  # year
            label = period_dt.strftime("%Y")
        rows.append({
            "period": label,
            "start": period_dt.date().isoformat(),
            "cost": round(float(cost or 0.0), 8),
            "turns": int(turns or 0),
        })
    return rows


def _current_period_bounds(now: datetime) -> dict:
    """Inizio/fine (inclusivo→esclusivo) della settimana/mese/anno correnti."""
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = day - timedelta(days=now.isoweekday() - 1)
    month_start = day.replace(day=1)
    if month_start.month == 12:
        month_end = month_start.replace(year=month_start.year + 1, month=1)
    else:
        month_end = month_start.replace(month=month_start.month + 1)
    year_start = day.replace(month=1, day=1)
    year_end = year_start.replace(year=year_start.year + 1)
    return {
        "week": (week_start, week_start + timedelta(days=7), now.strftime("%G-W%V")),
        "month": (month_start, month_end, now.strftime("%Y-%m")),
        "year": (year_start, year_end, now.strftime("%Y")),
    }


def _usd_eur_rate(db: Session) -> float:
    row = db.query(models.Config).filter(models.Config.key == "usd_eur_rate").first()
    try:
        rate = float(row.value) if row and row.value else 0.92
    except (TypeError, ValueError):
        rate = 0.92
    return rate if rate > 0 else 0.92


def _budget_status(db: Session, now: datetime) -> dict:
    """Stato del budget mensile: limite, speso (TUTTI i costi del mese corrente),
    residuo, superamento. month_to_date e' sull'intera storia del mese, senza
    filtri (coerente con l'enforcement in AIService)."""
    def _cfg(key: str, default: str = "") -> str:
        row = db.query(models.Config).filter(models.Config.key == key).first()
        return row.value if row and row.value is not None else default

    try:
        budget = float(_cfg("monthly_budget_usd", "0") or 0)
    except (TypeError, ValueError):
        budget = 0.0
    fallback = (_cfg("budget_fallback_model", "qwen3.5:9b") or "qwen3.5:9b").strip()
    # Ripiego per budget: non piu' Ollama cablato, ma il primo ripiego
    # configurato (`ai_fallback_targets`). Vuoto = a budget superato l'invio
    # si ferma con un errore invece di tentare un provider assente.
    fallback_target = configured_fallback_targets({"ai_fallback_targets": _cfg("ai_fallback_targets", "[]")})
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    spent = db.query(func.coalesce(func.sum(models.Log.cost_usd), 0.0)).filter(
        models.Log.timestamp >= month_start,
        models.Log.cost_usd.isnot(None),
    ).scalar() or 0.0
    spent = round(float(spent), 8)
    return {
        "monthly_budget_usd": round(budget, 8),
        "budget_fallback_model": fallback,
        "budget_fallback_target": ", ".join(f"{provider}/{model}" for provider, model in fallback_target),
        "month_to_date_cost": spent,
        "budget_remaining": round(budget - spent, 8) if budget > 0 else 0.0,
        "budget_exceeded": bool(budget > 0 and spent >= budget),
        "budget_used_pct": round(spent / budget * 100, 2) if budget > 0 else 0.0,
    }


@router.get("/admin/cost-stats")
async def cost_stats(
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    q: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: bool = False,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: bool = False,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Statistiche di costo per valutare la sostenibilita': costo totale,
    costo medio per turno/sessione/utente, ripartizione per modello/provider,
    per utente (codice anonimo), trend giornaliero e split benchmark vs
    produzione. Il costo viene dalla colonna logs.cost_usd; i token sono
    best-effort dal campo details.usage."""
    base = db.query(models.Log)
    base = _apply_log_filters(
        base,
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=from_date, to_date=to_date, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    logs = base.order_by(models.Log.timestamp.desc()).limit(50000).all()
    _normalize_logs_metadata(logs)

    total_cost = 0.0
    paid_turns = 0
    sessions: set = set()
    paid_sessions: set = set()
    users: set = set()
    paid_users: set = set()
    by_model: dict = {}
    by_user: dict = {}
    by_day: dict = {}
    split = {
        "production": {"cost": 0.0, "turns": 0},
        "benchmark": {"cost": 0.0, "turns": 0},
    }

    for log in logs:
        if log.session_id:
            sessions.add(log.session_id)
        code = _text_value(log.anonymous_research_code)
        if code:
            users.add(code)

        has_cost = log.cost_usd is not None
        c = float(log.cost_usd) if has_cost else 0.0
        if has_cost:
            total_cost += c
            paid_turns += 1
            if log.session_id:
                paid_sessions.add(log.session_id)
            if code:
                paid_users.add(code)

        details = _details_dict(log.details)
        usage = details.get("usage") if isinstance(details.get("usage"), dict) else details
        pin, pout = _usage_tokens(usage)

        m = _text_value(log.model_name) or "(nessuno)"
        bm = by_model.setdefault(m, {
            "model": m, "provider": _text_value(log.provider) or "-",
            "turns": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0,
        })
        bm["turns"] += 1
        bm["prompt_tokens"] += pin
        bm["completion_tokens"] += pout
        bm["cost"] += c

        if code:
            bu = by_user.setdefault(code, {
                "anonymous_research_code": code, "turns": 0, "_sessions": set(), "cost": 0.0,
            })
            bu["turns"] += 1
            if log.session_id:
                bu["_sessions"].add(log.session_id)
            bu["cost"] += c

        if log.timestamp:
            d = log.timestamp.date().isoformat()
            bd = by_day.setdefault(d, {"date": d, "cost": 0.0, "turns": 0})
            bd["cost"] += c
            bd["turns"] += 1

        bucket = "benchmark" if (log.action or "").startswith("benchmark") else "production"
        split[bucket]["cost"] += c
        split[bucket]["turns"] += 1

    by_model_list = sorted(by_model.values(), key=lambda r: r["cost"], reverse=True)
    for r in by_model_list:
        r["total_tokens"] = r["prompt_tokens"] + r["completion_tokens"]
        r["avg_cost_per_turn"] = round(r["cost"] / r["turns"], 8) if r["turns"] else 0.0
        r["cost"] = round(r["cost"], 8)

    by_user_list = []
    for r in by_user.values():
        r["sessions"] = len(r.pop("_sessions"))
        r["avg_cost_per_turn"] = round(r["cost"] / r["turns"], 8) if r["turns"] else 0.0
        r["cost"] = round(r["cost"], 8)
        by_user_list.append(r)
    by_user_list.sort(key=lambda r: r["cost"], reverse=True)
    by_user_list = by_user_list[:100]

    by_day_list = sorted(by_day.values(), key=lambda r: r["date"])
    for r in by_day_list:
        r["cost"] = round(r["cost"], 8)
    for b in split.values():
        b["cost"] = round(b["cost"], 8)

    # Aggregati di periodo su TUTTA la storia (filtri data azzerati): totali
    # reali settimana/mese/anno + proiezione run-rate del periodo corrente.
    period_filt = dict(
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=None, to_date=None, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    by_week = _cost_period_aggregate(db, "week", period_filt)
    by_month = _cost_period_aggregate(db, "month", period_filt)
    by_year = _cost_period_aggregate(db, "year", period_filt)

    now = datetime.now(UTC)
    bounds = _current_period_bounds(now)
    cost_by_label = {
        "week": {r["period"]: r["cost"] for r in by_week},
        "month": {r["period"]: r["cost"] for r in by_month},
        "year": {r["period"]: r["cost"] for r in by_year},
    }
    periods = {}
    for unit, (start, end, label) in bounds.items():
        cost_to_date = cost_by_label[unit].get(label, 0.0)
        periods[unit] = {**_runrate(cost_to_date, start, end, now), "period": label}

    return {
        "currency": "USD",
        "usd_eur_rate": _usd_eur_rate(db),
        "total_cost": round(total_cost, 8),
        "total_turns": len(logs),
        "paid_turns": paid_turns,
        "distinct_sessions": len(sessions),
        "distinct_users": len(users),
        "avg_cost_per_turn": round(total_cost / paid_turns, 8) if paid_turns else 0.0,
        "avg_cost_per_session": round(total_cost / len(paid_sessions), 8) if paid_sessions else 0.0,
        "avg_cost_per_user": round(total_cost / len(paid_users), 8) if paid_users else 0.0,
        "avg_turns_per_user": round(len(logs) / len(users), 2) if users else 0.0,
        "avg_turns_per_session": round(len(logs) / len(sessions), 2) if sessions else 0.0,
        "avg_sessions_per_user": round(len(sessions) / len(users), 2) if users else 0.0,
        "by_model": by_model_list,
        "by_user": by_user_list,
        "by_day": by_day_list,
        "by_week": by_week,
        "by_month": by_month,
        "by_year": by_year,
        "periods": periods,
        "split": split,
        **_budget_status(db, now),
    }


@router.delete("/admin/logs/session/{session_id}")
async def delete_session_logs(
    session_id: str,
    confirm: bool = Query(False),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Cancella tutti i log di una sessione (diritto all'oblio GDPR)."""
    count = db.query(func.count(models.Log.id)).filter(models.Log.session_id == session_id).scalar() or 0
    if not confirm:
        return {
            "requires_confirmation": True,
            "matching_logs": int(count),
            "deleted": 0,
            "session_id": session_id,
        }
    deleted = (
        db.query(models.Log)
        .filter(models.Log.session_id == session_id)
        .delete(synchronize_session=False)
    )
    db.commit()
    return {"deleted": int(deleted or 0), "session_id": session_id}


@router.get("/admin/logs/retention-status")
async def logs_retention_status(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Stato della conservazione: giorni configurati, totale record, conteggio
    per fascia d'eta' e stima dei record candidati alla purge."""
    days = _log_retention_days(db)

    total = db.query(func.count(models.Log.id)).scalar() or 0
    purgeable = _count_purgeable_logs(db, days)
    now = datetime.utcnow()
    buckets = {
        "0_30_days": int(db.query(func.count(models.Log.id)).filter(models.Log.timestamp >= now - timedelta(days=30)).scalar() or 0),
        "31_90_days": int(db.query(func.count(models.Log.id)).filter(models.Log.timestamp < now - timedelta(days=30), models.Log.timestamp >= now - timedelta(days=90)).scalar() or 0),
        "91_180_days": int(db.query(func.count(models.Log.id)).filter(models.Log.timestamp < now - timedelta(days=90), models.Log.timestamp >= now - timedelta(days=180)).scalar() or 0),
        "over_180_days": int(db.query(func.count(models.Log.id)).filter(models.Log.timestamp < now - timedelta(days=180)).scalar() or 0),
    }
    oldest = db.query(func.min(models.Log.timestamp)).scalar()

    return {
        "retention_days": days,
        "retention_enabled": days > 0,
        "total_logs": int(total),
        "purgeable_logs": purgeable,
        "purge_cutoff": _retention_cutoff(days).isoformat() if days > 0 else None,
        "oldest_log_timestamp": oldest.isoformat() if oldest else None,
        "age_buckets": buckets,
    }


@router.post("/admin/logs/retention-run")
async def run_logs_retention(
    confirm: bool = Query(False),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Esegue manualmente la retention sui log. Senza confirm ritorna solo il
    numero di record candidati alla cancellazione."""
    days = _log_retention_days(db)
    purgeable = _count_purgeable_logs(db, days)
    if not confirm:
        return {
            "requires_confirmation": True,
            "retention_days": days,
            "purgeable_logs": purgeable,
            "deleted": 0,
        }
    deleted = _delete_purgeable_logs(db, days)
    return {
        "requires_confirmation": False,
        "retention_days": days,
        "purgeable_logs": purgeable,
        "deleted": deleted,
    }


@router.get("/admin/logs/pii-report")
async def logs_pii_report(
    limit: int = Query(10000, ge=1, le=50000),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Report operativo: scansiona i details dei log e conta possibili PII
    residue, senza restituire i valori rilevati."""
    logs = db.query(models.Log.id, models.Log.details).order_by(models.Log.timestamp.desc()).limit(limit).all()
    by_type = {"email": 0, "telefono": 0, "cf": 0}
    suspect_logs = 0
    for _, details in logs:
        text = json.dumps(details, ensure_ascii=False) if not isinstance(details, str) else details
        found = pii.detect_pii_types(text)
        if found:
            suspect_logs += 1
            for key in found:
                by_type[key] = by_type.get(key, 0) + 1
    cfg = db.query(models.Config).filter(models.Config.key == "log_pii_redact").first()
    redaction_enabled = not (cfg and (cfg.value or "").strip().lower() in ("0", "false", "no", "off"))
    return {
        "redaction_enabled": redaction_enabled,
        "scanned_logs": len(logs),
        "suspect_logs": suspect_logs,
        "by_type": by_type,
    }


@router.get("/admin/logs/export")
async def export_logs(
    format: str = "csv",
    session_id: Optional[str] = None,
    conversation_id: Optional[str] = None,
    action: Optional[str] = None,
    provider: Optional[str] = None,
    questionnaire_type: Optional[str] = None,
    username: Optional[str] = None,
    anonymous_research_code: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    q: Optional[str] = None,
    model: Optional[str] = None,
    paid_only: bool = False,
    cost_min: Optional[str] = None,
    cost_max: Optional[str] = None,
    feedback: Optional[str] = None,
    phase: Optional[str] = None,
    mode: Optional[str] = None,
    has_pii: bool = False,
    sort: Optional[str] = "desc",
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Esporta i log (CSV/JSON) con gli stessi filtri di /admin/logs.
    Rispetta gli stessi filtri di read_logs. Risanitizza anche i log storici.
    ``sort`` controlla l'ordine temporale: "desc" (default) o "asc"."""
    query = db.query(models.Log)
    query = _apply_log_filters(
        query,
        session_id=session_id, conversation_id=conversation_id, action=action, provider=provider,
        questionnaire_type=questionnaire_type, username=username,
        anonymous_research_code=anonymous_research_code,
        from_date=from_date, to_date=to_date, search=q,
        model=model, paid_only=paid_only, cost_min=cost_min, cost_max=cost_max,
        feedback=feedback, phase=phase, mode=mode, has_pii=has_pii,
    )
    query = query.filter(real_log())  # #835: no practice or demo turns in exports
    order_col = models.Log.timestamp.asc() if (sort or "desc").lower() == "asc" else models.Log.timestamp.desc()
    logs = query.order_by(order_col).limit(10000).all()
    _prepare_log_response(db, logs, current_user=current_user)

    fmt = (format or "csv").lower()
    payload = [
        {
            "id": log.id,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "session_id": log.session_id,
            "conversation_id": log.conversation_id,
            "username": log.username,
            "email": log.email,
            "anonymous_research_code": log.anonymous_research_code,
            "action": log.action,
            "provider": log.provider,
            "model_name": log.model_name,
            "questionnaire_type": log.questionnaire_type,
            "phase": log.phase,
            "mode": log.mode,
            "response_id": log.response_id,
            "cost_usd": log.cost_usd,
            "helpful": getattr(log, "helpful", None),
            "details": log.details,
        }
        for log in logs
    ]
    try:
        from ..privacy.detect import SchoolContext
        usernames = {log.username for log in logs if log.username}
        display_names = db.query(models.UserDisplayName.display_name).filter(
            models.UserDisplayName.username.in_(usernames)).all() if usernames else []
        schools = db.query(models.Institution.name).all()
        school = SchoolContext(
            people=tuple(usernames) + tuple(name for (name,) in display_names if name),
            institutions=tuple(name for (name,) in schools if name),
        )
        with pii.log_redaction_context(school):
            payload = pii.redact_diagnostics(payload)
    except Exception:
        raise HTTPException(status_code=503, detail="privacy.errors.diagnosticsUnavailable") from None
    if not isinstance(payload, list) or not all(isinstance(row, dict) and "details" in row for row in payload):
        raise HTTPException(status_code=503, detail="privacy.errors.diagnosticsUnavailable")
    if fmt == "json":
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=logs.json"},
        )

    # CSV default
    import csv as _csv
    output = io.StringIO()
    writer = _csv.writer(output)
    writer.writerow([
        "id", "timestamp", "session_id", "conversation_id", "username", "anonymous_research_code", "action",
        "provider", "model_name", "questionnaire_type", "phase", "mode",
        "response_id", "cost_usd", "helpful", "details",
    ])
    columns = [
        "id", "timestamp", "session_id", "conversation_id", "username", "anonymous_research_code", "action",
        "provider", "model_name", "questionnaire_type", "phase", "mode",
        "response_id", "cost_usd", "helpful",
    ]
    for row in payload:
        writer.writerow([row.get(column) for column in columns] + [
            json.dumps(row["details"], ensure_ascii=False),
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=logs.csv"},
    )


@router.get("/admin/model-context-levels")
def get_model_context_levels(current_user: dict = Depends(auth.get_current_active_admin),
                             db: Session = Depends(get_db)):
    from ..model_context import context_channels, context_levels, context_profile
    values = {row.key: row.value for row in db.query(models.Config).filter(
        models.Config.key.in_(["model_context_profiles", "model_context_levels", "model_context_channels"])
    ).all()}
    profiles = json.loads(values.get("model_context_profiles") or "{}")
    # Transparency: the channel and level each counselor's model runs with.
    targets = {(provider, model) for provider, model in db.query(models.ModelPreset.provider, models.ModelPreset.model)
               .join(models.Counselor, models.Counselor.preset_id == models.ModelPreset.id)
               .filter(models.Counselor.is_active.is_(True)).all()}
    targets |= {tuple(name.split("/", 1)) for name in profiles}
    resolved = {}
    for provider, model in sorted(targets):
        try:
            profile = context_profile(values, provider, model)
        except ValueError:
            continue
        resolved[f"{provider}/{model}"] = {"channel": profile["channel"], "level": profile.get("level", "totale")}
    return {"levels": context_levels(values), "profiles": profiles,
            "channels": context_channels(values), "resolved": resolved}


@router.get("/admin/config", response_model=List[schemas.ConfigResponse])
async def read_config(current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    # Secrets have a dedicated masked endpoint and must never reach the browser.
    configs = db.query(models.Config).filter(~models.Config.key.like("api_key_%"), ~models.Config.key.like("chatgpt_%"), ~models.Config.key.like("personal_api_%")).all()
    return configs


@router.post("/admin/config", response_model=schemas.ConfigResponse)
async def create_or_update_config(config: schemas.ConfigCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    if config.key.startswith("chatgpt_"):
        raise HTTPException(409, "chatgpt.errors.adminSettings")
    if config.key.startswith("personal_api_"):
        if not current_user.get("is_admin"):
            raise HTTPException(403, "Accesso riservato agli amministratori")
        raise HTTPException(409, "Usare il pannello API personali in Amministrazione")
    if provider_from_config_key(config.key) or config.key == LLAMACPP_KEY_CONFIG:
        raise HTTPException(
            status_code=409,
            detail="Le chiavi API si modificano in ai4educ Console, pagina Segreti",
        )
    if config.key in ADMIN_ONLY_CONFIG_KEYS and not current_user.get('is_admin'):
        raise HTTPException(403, 'Accesso riservato agli amministratori')
    from ..model_context import context_channels, context_levels, validate_routing_config
    try:
        from ..embedding_service import validate_config as validate_embedding_config
        from ..vision_service import validate_config as validate_vision_config
        validate_embedding_config(config.key, config.value)
        validate_vision_config(config.key, config.value)
        validate_routing_config(config.key, config.value)
        if config.key in {"model_context_profiles", "model_context_levels", "model_context_channels"}:
            # The three Config rows form one contract, including first insertions.
            # Serialize saves so concurrent requests cannot create dangling levels.
            xact_lock(db, 73051005)
            values = {row.key: row.value for row in db.query(models.Config).filter(
                models.Config.key.in_(["model_context_profiles", "model_context_levels", "model_context_channels"])
            ).all()}
            values[config.key] = config.value
            levels = context_levels(values)
            profiles = json.loads(values.get("model_context_profiles") or "{}")
            if any(profile.get("level") and profile["level"] not in levels for profile in profiles.values()):
                raise ValueError("Un modello usa un livello inesistente: aggiorna prima la sua assegnazione.")
            if any(level not in levels for level in context_channels(values).values()):
                raise ValueError("Un canale usa un livello inesistente: aggiorna prima i canali.")
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # Coordinate even an unchanged-text ownership claim with factory alignment.
    db_config = db.query(models.Config).filter(models.Config.key == config.key).with_for_update().first()
    versioned = prompt_revisions.is_versioned_config_key(config.key)
    if db_config:
        if versioned and (db_config.value or "") != (config.value or ""):
            prompt_revisions.ensure_baseline(db, prompt_revisions.SCOPE_CONFIG, config.key, db_config.value)
        db_config.value = config.value
        db_config.description = config.description
    else:
        db_config = models.Config(key=config.key, value=config.value, description=config.description)
        db.add(db_config)
    if versioned:
        prompt_revisions.record(
            db,
            prompt_revisions.SCOPE_CONFIG,
            config.key,
            config.value,
            prompt_revisions.ORIGIN_ADMIN,
            author=current_user.get("username"),
        )
    db.commit()
    db.refresh(db_config)
    if config.key == "log_pii_redact":
        pii.set_pii_redact_enabled((config.value or "").strip().lower() not in ("0", "false", "no", "off"))
    if config.key == "pii_ner_enabled":
        pii_ner.set_ner_enabled((config.value or "").strip().lower() not in ("0", "false", "no", "off"))
    if config.key == "pii_ner_model":
        pii_ner.set_ner_model((config.value or "").strip())
    return db_config


@router.get("/admin/prompt-factory-alignment/preview", response_model=schemas.PromptFactoryAlignmentPreview)
async def preview_prompt_factory_alignment(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    from ..prompt_factory_alignment import make_plan, review_hash
    plan = make_plan(db)
    return {**plan, "review_hash": review_hash(plan)}


@router.post("/admin/prompt-factory-alignment/apply", response_model=schemas.PromptFactoryAlignmentResult)
async def apply_prompt_factory_alignment(
    approval: schemas.PromptFactoryAlignmentApply,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    from ..prompt_factory_alignment import apply_review
    selected = None if approval.selected is None else [item.model_dump() for item in approval.selected]
    try:
        return apply_review(db, approval.review_hash, author=current_user.get("username"), selected=selected)
    except LookupError as exc:
        raise HTTPException(status_code=422, detail="prompt_alignment_invalid_selection") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail="prompt_alignment_changed") from exc


@router.get("/admin/prompt-revisions", response_model=List[schemas.PromptRevisionResponse])
async def list_prompt_revisions(
    scope: Optional[str] = Query(None, description="config | guided_step | counselor_persona"),
    target_key: Optional[str] = Query(None, description="chiave config, id step o id counselor"),
    limit: int = Query(50, ge=1, le=500),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Storia delle modifiche a un prompt, dalla piu' recente."""
    if scope and scope not in prompt_revisions.SCOPES:
        raise HTTPException(status_code=400, detail=f"scope non valido: {scope}")
    return prompt_revisions.history(db, scope=scope, target_key=target_key, limit=limit)


@router.post("/admin/prompt-revisions/{revision_id}/restore", response_model=schemas.PromptRevisionResponse)
async def restore_prompt_revision(
    revision_id: int,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Riporta un prompt a una versione precedente.

    Il ripristino viene appeso alla storia come modifica admin: la tabella resta
    append-only e il prompt risulta personalizzato, quindi le migrazioni
    d'avvio non lo riscriveranno.
    """
    revision = db.query(models.PromptRevision).filter(models.PromptRevision.id == revision_id).first()
    if revision is None:
        raise HTTPException(status_code=404, detail="Revisione non trovata")
    if not prompt_revisions.restore(db, revision, author=current_user.get("username")):
        raise HTTPException(
            status_code=409,
            detail=f"La riga '{revision.target_key}' non esiste piu': impossibile ripristinare",
        )
    db.commit()
    return prompt_revisions.latest(db, revision.scope, revision.target_key)


@router.get("/admin/models")
async def list_provider_models(provider: str = None, refresh: bool = False, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Modelli realmente serviti dal provider (live) e, per OpenRouter, le capacità reasoning del catalogo."""
    svc = AIService(db)
    resolved = provider or svc.config.get('active_provider', 'openai')
    models_list = svc.list_models(provider)
    payload = {"provider": resolved, "models": models_list}
    if resolved == "openrouter":
        # Best-effort: senza chiave o catalogo irraggiungibile la chat usa il
        # fallback statico e il pannello mostra le opzioni generiche.
        capabilities = await run_in_threadpool(
            openrouter_capabilities.refresh,
            svc._get_api_key("api_key_openrouter"), force=refresh,
        )
        payload["capabilities"] = {
            model: capability.as_dict()
            for model, capability in capabilities.items()
            if not models_list or model in models_list
        }
        payload["capabilities_source"] = openrouter_capabilities.source()
    return payload


@router.get("/admin/config/env-status")
async def get_env_override_status(current_user: models.User = Depends(auth.get_current_active_admin)):
    """Restituisce quali chiavi config sono sovrascritte da variabili d'ambiente."""
    from ..ai_service import ENV_KEY_MAP
    from ..privacy import diagnostics
    status = {
        db_key: any(bool(os.environ.get(v)) for v in env_vars)
        for db_key, env_vars in ENV_KEY_MAP.items()
    }
    # Read-only startup check: host non fidato o modello NER assente (no secrets).
    status["privacy_gateway"] = diagnostics.state()
    return status


class APIKeyUpdate(BaseModel):
    value: str


def _api_key_status(provider: str, resolved) -> dict:
    return {
        "provider": provider,
        "configured": bool(resolved.value),
        "source": resolved.source,
        "editable": False,
        "environment_variable": resolved.environment_variable,
        "preferred_environment_variable": API_KEY_ENV_MAP[provider][0],
        "updated_at": None,
    }


@router.get("/admin/api-keys")
async def list_api_keys(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Return source and presence only. Secret values never leave the backend."""
    resolved = resolve_api_secrets(db)
    return [_api_key_status(provider, resolved[provider]) for provider in API_KEY_ENV_MAP]


@router.put("/admin/api-keys/{provider}")
async def update_api_key(
    provider: str,
    update: APIKeyUpdate,
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    if provider not in API_KEY_ENV_MAP:
        raise HTTPException(status_code=404, detail="Provider non supportato")
    raise HTTPException(
        status_code=409,
        detail="Le chiavi API si modificano in ai4educ Console, pagina Segreti",
    )


@router.delete("/admin/api-keys/{provider}")
async def remove_api_key(
    provider: str,
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    if provider not in API_KEY_ENV_MAP:
        raise HTTPException(status_code=404, detail="Provider non supportato")
    raise HTTPException(
        status_code=409,
        detail="Le chiavi API si rimuovono in ai4educ Console, pagina Segreti",
    )


@router.post("/admin/api-keys/{provider}/verify")
async def verify_api_key(
    provider: str,
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    if provider not in API_KEY_ENV_MAP:
        raise HTTPException(status_code=404, detail="Provider non supportato")
    resolved = resolve_api_secret(db, provider)
    if not resolved.value:
        raise HTTPException(status_code=400, detail="Chiave API non configurata")
    working = AIService(db).verify_api_key(provider)
    return {"provider": provider, "working": working}


def classify_system_ai_error(exc: Exception) -> str:
    """Classify provider test failure without leaking secrets or payload data."""
    candidate_errors = [exc]
    cause = getattr(exc, "__cause__", None)
    if cause:
        candidate_errors.append(cause)

    for err in candidate_errors:
        code = getattr(err, "code", None)
        if isinstance(code, str) and code:
            lowered_code = code.lower()
            if "auth" in lowered_code:
                return "auth"
            if "quota" in lowered_code:
                return "quota"
            if "model" in lowered_code:
                return "model_not_found"
            if "timeout" in lowered_code:
                return "timeout"
            if "network" in lowered_code or "connection" in lowered_code:
                return "network"
            if "rate" in lowered_code:
                return "rate_limit"

        status = getattr(err, "status_code", None)
        body = getattr(err, "body", None)
        detail = body.get("error", body) if isinstance(body, dict) else {}
        if not isinstance(detail, dict):
            detail = {}
        provider_code = str(detail.get("code", "")).lower()
        err_msg = (str(detail.get("message", "")) + " " + str(err)).lower()

        if (
            status in (401, 403)
            or "auth" in err_msg
            or "unauthorized" in err_msg
            or "forbidden" in err_msg
            or "non configurata" in err_msg
            or "api key" in provider_code
        ):
            return "auth"
        if (
            status == 404
            or provider_code == "model_not_found"
            or "does not exist" in err_msg
            or "model_not_found" in err_msg
            or "no endpoints" in err_msg
            or "sconosciuto" in err_msg
        ):
            return "model_not_found"
        if (
            status == 402
            or "insufficient_quota" in provider_code
            or "quota" in err_msg
            or "credit" in err_msg
            or "balance" in err_msg
            or "daily limit" in err_msg
        ):
            return "quota"
        if status == 429 or "rate limit" in err_msg or "rate_limit" in provider_code:
            return "rate_limit"
        if (
            status in (408, 504)
            or "timeout" in err_msg
            or "timed out" in err_msg
            or isinstance(err, (TimeoutError,))
        ):
            return "timeout"
        if (
            status in (502, 503)
            or "connection" in err_msg
            or "connect" in err_msg
            or "network" in err_msg
            or isinstance(err, (ConnectionError,))
        ):
            return "network"
        if status in (400, 422):
            return "invalid_request"

    type_name = type(cause or exc).__name__.lower()
    if "timeout" in type_name:
        return "timeout"
    if "network" in type_name or "connect" in type_name:
        return "network"
    if "auth" in type_name:
        return "auth"

    return "unknown"


def _probe_system_ai_target(ai_service: AIService, provider: str, model: str) -> dict:
    if not provider or not model:
        return {
            "provider": provider or "",
            "model": model or "",
            "effective_model": None,
            "ok": False,
            "error_code": "not_configured",
            "elapsed_ms": 0,
        }
    started = time.monotonic()
    try:
        ai_service.call_model(
            provider=provider,
            model=model,
            user_message="Ping",
            system_prompt="Test",
            max_tokens=16,
        )
        elapsed_ms = max(1, int((time.monotonic() - started) * 1000))
        effective = getattr(ai_service, "last_model", None) or model
        return {
            "provider": provider,
            "model": model,
            "effective_model": effective,
            "ok": True,
            "error_code": None,
            "elapsed_ms": elapsed_ms,
        }
    except Exception as exc:
        elapsed_ms = max(1, int((time.monotonic() - started) * 1000))
        error_code = classify_system_ai_error(exc)
        return {
            "provider": provider,
            "model": model,
            "effective_model": None,
            "ok": False,
            "error_code": error_code,
            "elapsed_ms": elapsed_ms,
        }


def _test_system_ai(db: Session) -> dict:
    active_prov_row = db.query(models.Config).filter(models.Config.key == "active_provider").first()
    active_mod_row = db.query(models.Config).filter(models.Config.key == "model_name").first()
    fallback_row = db.query(models.Config).filter(models.Config.key == "ai_fallback_targets").first()

    active_provider = (active_prov_row.value or "").strip() if active_prov_row else ""
    model_name = (active_mod_row.value or "").strip() if active_mod_row else ""
    fallback_raw = (fallback_row.value or "[]") if fallback_row else "[]"

    ai_service = AIService(db)
    ai_service.personal_target = None
    ai_service.chatgpt_model = None
    ai_service.personal_error = None

    system_configured = bool(active_provider and model_name)
    results = []

    # 1. Primary
    primary_probe = _probe_system_ai_target(ai_service, active_provider, model_name)
    primary_probe["role"] = "primary"
    results.append(primary_probe)

    # 2. Fallbacks in order
    targets = configured_fallback_targets({"ai_fallback_targets": fallback_raw})
    for fb_prov, fb_mod in targets:
        fb_probe = _probe_system_ai_target(ai_service, fb_prov, fb_mod)
        fb_probe["role"] = "fallback"
        results.append(fb_probe)

    return {
        "system_configured": system_configured,
        "results": results,
    }


@router.post("/admin/system-ai/test", dependencies=[Depends(browser_mutation)])
async def test_system_ai_configuration(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    return await run_in_threadpool(_test_system_ai, db)



# --- Admin Guided Steps CRUD ---

def _guided_step_response(row):
    from ..chat_logic import guided_step_system_prompt_key
    from ..prompt_config import qsa_component_defaults
    return schemas.GuidedStepResponse.model_validate(row).model_copy(update={
        "component_defaults": qsa_component_defaults(row.id)
        if row.questionnaire_type == "QSA" else None,
        "system_prompt_key": guided_step_system_prompt_key(row),
    })


@router.get("/admin/guided-steps", response_model=List[schemas.GuidedStepResponse])
async def admin_list_guided_steps(current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    rows = db.query(models.GuidedStep).order_by(models.GuidedStep.sort_order).all()
    return [_guided_step_response(row) for row in rows]


@router.get("/admin/guided-steps/modes", response_model=List[schemas.GuidedStepModeResponse])
async def admin_list_guided_step_modes(current_user: models.User = Depends(auth.get_current_active_admin)):
    """Mode ammessi per uno step e chiave del prompt di sistema che scelgono.

    `intro` non ha una chiave fissa: il prompt di apertura dipende dall'id dello step.
    """
    from ..prompt_config import MODE_TO_SYSTEM_PROMPT_KEY
    return [{"mode": "intro", "system_prompt_key": None}] + [
        {"mode": mode, "system_prompt_key": key} for mode, key in MODE_TO_SYSTEM_PROMPT_KEY.items()
    ]


@router.get("/admin/prompt-map/instruments")
async def admin_prompt_map_instruments(current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Strumenti con chat guidata, per la vista "Mappa dei prompt"."""
    from ..prompt_map import ordered_instruments
    return ordered_instruments(db)


@router.get("/admin/prompt-map")
async def admin_prompt_map(instrument: str, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Prompt delle chat guidate di uno strumento, dal comune al particolare (4 livelli).

    Calcolata dalle funzioni della chat; sola lettura. Ogni voce indica l'endpoint
    esistente che la salva (POST /admin/config, PUT /admin/guided-steps/{id}, ...).
    """
    from ..prompt_map import build_prompt_map
    prompt_map = build_prompt_map(db, instrument)
    if prompt_map is None:
        raise HTTPException(status_code=404, detail=f"Instrument '{instrument}' has no guided steps")
    return prompt_map


@router.post("/admin/guided-steps", response_model=schemas.GuidedStepResponse)
async def admin_create_guided_step(step: schemas.GuidedStepCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    existing = db.query(models.GuidedStep).filter(models.GuidedStep.id == step.id).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Step with id '{step.id}' already exists")
    db_step = models.GuidedStep(**step.model_dump())
    db.add(db_step)
    prompt_revisions.record(
        db,
        prompt_revisions.SCOPE_GUIDED_STEP,
        db_step.id,
        db_step.prompt,
        prompt_revisions.ORIGIN_ADMIN,
        author=current_user.get("username"),
    )
    db.commit()
    db.refresh(db_step)
    return _guided_step_response(db_step)


@router.put("/admin/guided-steps/{step_id}", response_model=schemas.GuidedStepResponse)
async def admin_update_guided_step(step_id: str, update: schemas.GuidedStepUpdate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).with_for_update().first()
    if not db_step:
        raise HTTPException(status_code=404, detail="Step not found")
    update_data = update.model_dump(exclude_unset=True)
    if "prompt" in update_data and (db_step.prompt or "") != (update_data["prompt"] or ""):
        prompt_revisions.ensure_baseline(db, prompt_revisions.SCOPE_GUIDED_STEP, db_step.id, db_step.prompt)
    for field, value in update_data.items():
        setattr(db_step, field, value)
    if "prompt" in update_data:
        prompt_revisions.record(
            db,
            prompt_revisions.SCOPE_GUIDED_STEP,
            db_step.id,
            db_step.prompt,
            prompt_revisions.ORIGIN_ADMIN,
            author=current_user.get("username"),
        )
    db.commit()
    db.refresh(db_step)
    return _guided_step_response(db_step)


@router.delete("/admin/guided-steps/{step_id}")
async def admin_delete_guided_step(step_id: str, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first()
    if not db_step:
        raise HTTPException(status_code=404, detail="Step not found")
    db.delete(db_step)
    db.commit()
    return {"status": "success", "message": f"Step '{step_id}' deleted"}


@router.get("/admin/guided-steps/{step_id}/usage")
async def admin_guided_step_usage(step_id: str, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    """Uso dello step da parte degli studenti, in sola lettura (conferma di eliminazione).

    Le trascrizioni sono le righe di `logs` con lo strumento e la fase dello step;
    le domande suggerite restano in tabella anche dopo l'eliminazione.
    """
    db_step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first()
    if not db_step:
        raise HTTPException(status_code=404, detail="Step not found")
    logs = db.query(models.Log).filter(
        models.Log.questionnaire_type == db_step.questionnaire_type, models.Log.phase == step_id,
    )
    sessions = logs.filter(models.Log.session_id.isnot(None)).with_entities(
        models.Log.session_id, func.count(models.Log.id).label("messages"),
    ).group_by(models.Log.session_id).order_by(models.Log.session_id).all()
    questions = db.query(models.GuidedStepQuestion).filter(
        models.GuidedStepQuestion.questionnaire_type == db_step.questionnaire_type,
        models.GuidedStepQuestion.step_id == step_id,
    ).count()
    return {
        "step_id": step_id,
        "questionnaire_type": db_step.questionnaire_type,
        "sessions": len(sessions),
        "session_details": [{"session_id": session.session_id, "messages": session.messages} for session in sessions],
        "messages": logs.count(),
        "suggested_questions": questions,
    }


@router.patch("/admin/guided-steps/reorder")
async def admin_reorder_guided_steps(items: List[schemas.ReorderItem], current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    for item in items:
        db_step = db.query(models.GuidedStep).filter(models.GuidedStep.id == item.id).first()
        if db_step:
            db_step.sort_order = item.sort_order
    db.commit()
    return {"status": "success"}


# Ordine di presentazione degli strumenti nell'export (gli altri seguono in coda).
_EXPORT_INSTRUMENT_ORDER = ["QSA", "QSAr", "ZTPI", "SAVICKAS", "EVENTO_STUDIO", "EVENTO_PROFESSIONALE", "FUTURO", "OBIETTIVO_STUDIO", "OBIETTIVO_DOCENZA", "QPCS", "QPCC", "QAP", "IDEA"]


@router.get("/admin/guided-steps/export")
async def admin_export_guided_steps_md(
    instrument: Optional[str] = Query(None),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Esporta in Markdown i prompt degli strumenti.

    Senza ``instrument`` esporta tutti gli strumenti; con ``instrument`` solo quello.
    Per ogni strumento, in ordine di step: nome, meta, prompt e domande suggerite.
    """
    steps = db.query(models.GuidedStep).order_by(models.GuidedStep.sort_order).all()
    active_questions = (
        db.query(models.GuidedStepQuestion)
        .filter(models.GuidedStepQuestion.is_active.is_(True))
        .order_by(models.GuidedStepQuestion.sort_order)
        .all()
    )

    questions_by_step: dict = {}
    for q in active_questions:
        questions_by_step.setdefault((q.questionnaire_type, q.step_id), []).append(q)

    steps_by_instrument: dict = {}
    for step in steps:
        steps_by_instrument.setdefault(step.questionnaire_type, []).append(step)

    ordered_instruments = [i for i in _EXPORT_INSTRUMENT_ORDER if i in steps_by_instrument]
    ordered_instruments += [i for i in sorted(steps_by_instrument) if i not in _EXPORT_INSTRUMENT_ORDER]

    if instrument:
        if instrument not in steps_by_instrument:
            raise HTTPException(status_code=404, detail=f"Nessuno step per lo strumento '{instrument}'")
        ordered_instruments = [instrument]

    exported_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lines: List[str] = [
        "# Prompt degli strumenti — CounselorBot",
        "",
        f"_Esportato il {exported_at}_",
        "",
        f"Strumenti inclusi: {', '.join(ordered_instruments) or '—'}",
        "",
    ]

    for instrument in ordered_instruments:
        instrument_steps = sorted(steps_by_instrument[instrument], key=lambda s: s.sort_order)
        lines += [f"## {instrument}", "", f"_{len(instrument_steps)} step_", ""]
        for step in instrument_steps:
            lines += [
                f"### {step.sort_order}. {step.label}",
                "",
                f"- **id**: `{step.id}`",
                f"- **questionnaire_type**: {step.questionnaire_type}",
                f"- **system_prompt_mode**: {step.system_prompt_mode}",
                f"- **color_theme**: {step.color_theme}",
                "",
                "**Prompt:**",
                "",
                "```text",
                (step.prompt or "").rstrip(),
                "```",
                "",
            ]
            step_questions = questions_by_step.get((step.questionnaire_type, step.id), [])
            if step_questions:
                lines += ["**Domande suggerite:**", ""]
                lines += [f"- ({q.language}) {q.text}" for q in step_questions]
                lines.append("")
        lines += ["---", ""]

    markdown = "\n".join(lines)
    slug = f"_{instrument}" if instrument else ""
    filename = f"counselorbot_prompts{slug}_{datetime.now(UTC).strftime('%Y%m%d')}.md"
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- Admin Training Dataset Review ---

@router.get("/admin/training-dataset/summary", response_model=schemas.TrainingSummaryResponse)
async def admin_training_summary(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    phase: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    return training_summary(db, instrument_code, locale, phase, status)


@router.get("/admin/training-dataset/examples", response_model=List[schemas.TrainingExampleResponse])
async def admin_training_examples(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    phase: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    return (
        training_query(db, instrument_code, locale, phase, status)
        .order_by(models.TrainingExample.created_at.desc(), models.TrainingExample.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("/admin/training-dataset/examples", response_model=schemas.TrainingExampleResponse)
async def admin_create_training_example(
    example: schemas.TrainingExampleCreate,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    data = example.model_dump()
    if data.get("status") not in VALID_REVIEW_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid training example status")
    db_obj = models.TrainingExample(**data)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.post("/admin/training-dataset/generate", response_model=List[schemas.TrainingExampleResponse])
async def admin_generate_training_examples(
    payload: schemas.TrainingGenerateRequest,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    if payload.instrument_code != "QSA":
        raise HTTPException(status_code=400, detail="Only QSA synthetic generation is available")
    return generate_qsa_examples(db, payload.locale, payload.phase, payload.count)


@router.patch("/admin/training-dataset/examples/{example_id}", response_model=schemas.TrainingExampleResponse)
async def admin_update_training_example(
    example_id: int,
    update: schemas.TrainingExampleUpdate,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    db_obj = db.query(models.TrainingExample).filter(models.TrainingExample.id == example_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Training example not found")
    data = update.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in VALID_REVIEW_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid training example status")
    for field, value in data.items():
        setattr(db_obj, field, value)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.delete("/admin/training-dataset/examples/{example_id}")
async def admin_delete_training_example(
    example_id: int,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    db_obj = db.query(models.TrainingExample).filter(models.TrainingExample.id == example_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Training example not found")
    db.delete(db_obj)
    db.commit()
    return {"status": "success"}


@router.get("/admin/training-dataset/export.jsonl")
async def admin_export_training_jsonl(
    instrument_code: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    phase: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    if status:
        statuses = {status}
    else:
        statuses = APPROVED_EXPORT_STATUSES
    rows = (
        training_query(db, instrument_code, locale, phase)
        .filter(models.TrainingExample.status.in_(statuses))
        .order_by(models.TrainingExample.created_at.asc(), models.TrainingExample.id.asc())
        .all()
    )
    jsonl_text = build_training_jsonl(rows)
    suffix = "-".join(part for part in [instrument_code, locale, phase, status] if part)
    filename = f"training-dataset{('-' + suffix) if suffix else ''}.jsonl"
    return Response(
        content=jsonl_text,
        media_type="application/x-ndjson; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- Admin Instruments / Factors / Items CRUD (catalogo editabile) ---

@router.get("/admin/instruments", response_model=List[schemas.InstrumentResponse])
async def admin_list_instruments(current_user: models.User = Depends(auth.get_current_catalog_editor), db: Session = Depends(get_db)):
    return db.query(models.Instrument).order_by(models.Instrument.code).all()


@router.post("/admin/instruments", response_model=schemas.InstrumentResponse)
async def admin_create_instrument(instrument: schemas.InstrumentCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    if db.query(models.Instrument).filter(models.Instrument.code == instrument.code).first():
        raise HTTPException(status_code=400, detail=f"Instrument '{instrument.code}' already exists")
    db_obj = models.Instrument(**instrument.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    invalidate_instrument_cache()
    return db_obj


# Spiegazioni lunghe degli strumenti usate dalla Bussola. Testi in inglese
# (istruzioni per il modello) e curati: il seed crea le voci mancanti, qui si
# rivedono senza un deploy.
class ToolBriefUpdate(BaseModel):
    brief: str
    is_active: bool = True


def _tool_brief_payload(row) -> dict:
    return {
        "tool_id": row.tool_id,
        "brief": row.brief,
        "is_active": bool(row.is_active),
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


@router.get("/admin/orientation/tool-briefs")
def list_tool_briefs(
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(models.OrientationToolBrief).order_by(models.OrientationToolBrief.tool_id).all()
    return [_tool_brief_payload(row) for row in rows]


@router.put("/admin/orientation/tool-briefs/{tool_id}")
def update_tool_brief(
    tool_id: str,
    payload: ToolBriefUpdate,
    current_user: models.User = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    row = db.query(models.OrientationToolBrief).filter(models.OrientationToolBrief.tool_id == tool_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Tool brief not found")
    brief = (payload.brief or "").strip()
    if not brief:
        raise HTTPException(status_code=422, detail="The brief cannot be empty")
    row.brief = brief
    row.is_active = payload.is_active
    db.commit()
    db.refresh(row)
    return _tool_brief_payload(row)


@router.put("/admin/instruments/{code}", response_model=schemas.InstrumentResponse)
async def admin_update_instrument(code: str, update: schemas.InstrumentUpdate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.Instrument).filter(models.Instrument.code == code).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Instrument not found")
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(db_obj, field, value)
    db.commit()
    db.refresh(db_obj)
    invalidate_instrument_cache()
    return db_obj


@router.get("/admin/instruments/{code}/factors", response_model=List[schemas.FactorResponse])
async def admin_list_factors(code: str, current_user: models.User = Depends(auth.get_current_catalog_editor), db: Session = Depends(get_db)):
    query = db.query(models.Factor).filter(models.Factor.instrument_code == code)
    if code in ("QPCS", "QPCC"):
        from .. import qpcs, qpcc
        CODES = (qpcs if code == "QPCS" else qpcc).CODES
        query = query.filter(models.Factor.code.in_(CODES))
    return query.order_by(models.Factor.sort_order).all()


@router.post("/admin/instruments/{code}/factors", response_model=schemas.FactorResponse)
async def admin_create_factor(code: str, factor: schemas.FactorCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    data = factor.model_dump()
    data["instrument_code"] = code
    db_obj = models.Factor(**data)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.put("/admin/factors/{factor_id}", response_model=schemas.FactorResponse)
async def admin_update_factor(factor_id: int, update: schemas.FactorUpdate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.Factor).filter(models.Factor.id == factor_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Factor not found")
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(db_obj, field, value)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.delete("/admin/factors/{factor_id}")
async def admin_delete_factor(factor_id: int, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.Factor).filter(models.Factor.id == factor_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Factor not found")
    db.delete(db_obj)
    db.commit()
    return {"status": "success"}


@router.get("/admin/instruments/{code}/items", response_model=List[schemas.ItemResponse])
async def admin_list_items(code: str, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    return db.query(models.QuestionnaireItem).filter(models.QuestionnaireItem.instrument_code == code).order_by(models.QuestionnaireItem.sort_order).all()


@router.post("/admin/instruments/{code}/items", response_model=schemas.ItemResponse)
async def admin_create_item(code: str, item: schemas.ItemCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    data = item.model_dump()
    data["instrument_code"] = code
    db_obj = models.QuestionnaireItem(**data)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.put("/admin/items/{item_id}", response_model=schemas.ItemResponse)
async def admin_update_item(item_id: int, update: schemas.ItemUpdate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.QuestionnaireItem).filter(models.QuestionnaireItem.id == item_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Item not found")
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(db_obj, field, value)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.delete("/admin/items/{item_id}")
async def admin_delete_item(item_id: int, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.QuestionnaireItem).filter(models.QuestionnaireItem.id == item_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(db_obj)
    db.commit()
    return {"status": "success"}


@router.get("/admin/instruments/{code}/norm-thresholds", response_model=List[schemas.NormThresholdResponse])
async def admin_list_norm_thresholds(code: str, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    return db.query(models.NormThreshold).filter(models.NormThreshold.instrument_code == code).all()


@router.post("/admin/instruments/{code}/norm-thresholds", response_model=schemas.NormThresholdResponse)
async def admin_create_norm_threshold(code: str, threshold: schemas.NormThresholdCreate, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    data = threshold.model_dump()
    data["instrument_code"] = code
    db_obj = models.NormThreshold(**data)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


@router.delete("/admin/norm-thresholds/{threshold_id}")
async def admin_delete_norm_threshold(threshold_id: int, current_user: models.User = Depends(auth.get_current_active_admin), db: Session = Depends(get_db)):
    db_obj = db.query(models.NormThreshold).filter(models.NormThreshold.id == threshold_id).first()
    if not db_obj:
        raise HTTPException(status_code=404, detail="Norm threshold not found")
    db.delete(db_obj)
    db.commit()
    return {"status": "success"}


# --- registro delle versioni linguistiche -----------------------------------

@router.get("/admin/content-versions", response_model=List[schemas.ContentLanguageVersionResponse])
async def admin_list_content_versions(
    content_type: Optional[str] = Query(None),
    content_key: Optional[str] = Query(None),
    locale: Optional[str] = Query(None),
    current_user: models.User = Depends(auth.get_current_catalog_editor),
    db: Session = Depends(get_db),
):
    """Stato di certificazione per (contenuto, lingua), filtrabile."""
    q = db.query(models.ContentLanguageVersion)
    if not (current_user.get("is_admin") or current_user.get("is_researcher")):
        q = q.filter(models.ContentLanguageVersion.content_type.in_(CATALOG_CONTENT_TYPES))
    if content_type:
        q = q.filter(models.ContentLanguageVersion.content_type == content_type)
    if content_key:
        q = q.filter(models.ContentLanguageVersion.content_key == content_key)
    if locale:
        q = q.filter(models.ContentLanguageVersion.locale == locale)
    return q.order_by(
        models.ContentLanguageVersion.content_type,
        models.ContentLanguageVersion.content_key,
        models.ContentLanguageVersion.locale,
    ).all()


@router.get("/admin/content-versions/ladders")
async def admin_content_version_ladders(
    current_user: models.User = Depends(auth.get_current_catalog_editor),
):
    """I vocabolari di stato, cosi' il pannello non ne tiene una copia propria."""
    return {content_type: list(ladder) for content_type, ladder in CONTENT_TYPES.items()
            if current_user.get("is_admin") or current_user.get("is_researcher") or content_type in CATALOG_CONTENT_TYPES}


@router.post(
    "/admin/content-versions/{version_id}/promote",
    response_model=schemas.ContentLanguageVersionResponse,
)
async def admin_promote_content_version(
    version_id: int,
    payload: schemas.ContentVersionPromoteRequest,
    current_user: models.User = Depends(auth.get_current_catalog_editor),
    db: Session = Depends(get_db),
):
    """Transizione di stato. Rifiuta i salti che nasconderebbero un passo del protocollo."""
    row = db.query(models.ContentLanguageVersion).filter(
        models.ContentLanguageVersion.id == version_id
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Versione linguistica non trovata")
    if not (current_user.get("is_admin") or current_user.get("is_researcher")) and row.content_type not in CATALOG_CONTENT_TYPES:
        raise HTTPException(status_code=403, detail="Puoi pubblicare solo strategie, letture e materiali")
    approved_by = (
        current_user.get("username")
        if isinstance(current_user, dict)
        else getattr(current_user, "username", None)
    ) or "admin"
    try:
        return content_version_service.promote(
            db, row, payload.target_status,
            approved_by=approved_by,
        )
    except ContentVersionError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- Users & Groups summary (admin dashboard) --------------------------------


@router.get("/admin/users-summary")
async def admin_users_summary(
    current_user: models.User = Depends(auth.get_current_plan_manager),
    db: Session = Depends(get_db),
):
    """Aggregazione utenti e classi.

    Admin/ricercatori: tutti gli utenti e tutte le classi. Docenti: solo gli
    utenti staff (per la condivisione classi) e le classi proprie o condivise.
    """
    from ..user_names import store_user_display_name
    from .groups import _visible_group_query

    # Salva il nome visualizzato dell'utente corrente (da Remote-Name).
    store_user_display_name(db, current_user)
    db.commit()

    is_admin = bool(current_user.get("is_admin") or current_user.get("is_researcher"))
    current_username = (current_user.get("username") or "").strip()

    display_names: dict[str, str] = {
        row.username: row.display_name or row.username
        for row in db.query(models.UserDisplayName).all()
    }

    users: dict[str, dict] = {}

    def _ensure(username: str):
        if username and username not in users:
            users[username] = {
                "username": username,
                "display_name": display_names.get(username, username),
                "in_plans": False,
                "in_groups": False,
                "in_notes": False,
                "in_results": False,
                "in_memberships": False,
                "in_logs": False,
                "in_research_contacts": False,
                "research_contact_id": None,
                "plans_count": 0,
                "groups_count": 0,
                "notes_count": 0,
                "results_count": 0,
                "memberships_count": 0,
            }

    count_sources = [
        ("plans", models.AdministrationPlan.created_by_username),
        ("groups", models.StudentGroup.owner_username),
        ("notes", models.TeacherNote.author_username),
        ("results", models.QuestionnaireResult.username),
        ("memberships", models.GroupMembership.username),
    ]
    for field, column in count_sources:
        rows = db.query(column, func.count()).filter(column.isnot(None)).group_by(column).all()
        for username, count in rows:
            if username:
                _ensure(username)
                users[username][f"in_{field}"] = True
                users[username][f"{field}_count"] = count

    for username, in db.query(models.Log.username).filter(models.Log.username.isnot(None)).distinct().all():
        if username:
            _ensure(username)
            users[username]["in_logs"] = True

    # Include sempre l'utente corrente, anche se non ha ancora lasciato tracce
    if current_username:
        _ensure(current_username)

    # Aggiungi i contatti ricerca come utenti (per condivisione classi)
    for contact in db.query(models.ResearchContact).filter(models.ResearchContact.is_active.is_(True)).all():
        rc_username = (contact.email or contact.code or "").strip().lower()
        if not rc_username:
            continue
        _ensure(rc_username)
        if not users[rc_username]["in_research_contacts"]:
            users[rc_username]["display_name"] = contact.name
            users[rc_username]["in_research_contacts"] = True
            users[rc_username]["research_contact_id"] = contact.id

    all_users = sorted(users.values(), key=lambda u: u["username"].lower())
    if not is_admin:
        # Docenti: niente studenti degli altri, solo utenti staff per la condivisione.
        all_users = [
            u for u in all_users
            if u["in_plans"] or u["in_groups"] or u["in_notes"] or u["in_research_contacts"]
            or u["username"] == current_username
        ]

    # Studenti per classe (username + nome), una query sola.
    group_members: dict[int, list[dict]] = {}
    for member in db.query(models.GroupMembership).order_by(models.GroupMembership.username).all():
        group_members.setdefault(member.group_id, []).append({
            "username": member.username,
            "display_name": display_names.get(member.username, member.username),
        })

    group_query = db.query(models.StudentGroup) if is_admin else _visible_group_query(db, current_user)
    groups = []
    for group in group_query.order_by(models.StudentGroup.created_at.desc()).all():
        members = group_members.get(group.id, [])
        groups.append({
            "id": group.id,
            "code": group.code,
            "name": group.name,
            "school": group.school,
            "owner_username": group.owner_username,
            "is_active": group.is_active,
            "members_count": len(members),
            "members": members,
            "created_at": group.created_at.isoformat() if group.created_at else None,
        })

    return {
        "users": all_users,
        "groups": groups,
        "total_users": len(all_users),
        "total_groups": len(groups),
    }
