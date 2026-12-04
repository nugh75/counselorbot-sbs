"""Chatbot informativo sul sito competenzestrategiche.it.

RAG locale sui documenti in `docs/` (indice ibrido vettori + grafo graphify),
due modalità di pubblico: docente / studente. Risponde SOLO dai materiali.

Endpoint:
- POST /site-chat/stream   → risposta in streaming (SSE), grounded
- GET  /site-chat/status   → stato dell'indice RAG
- POST /site-chat/reindex  → ricostruzione forzata dell'indice (solo admin)
"""
import json as _json
import logging
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from .. import auth, control_markers, database, model_pricing, models, personal_api, pii, prompt_usage
from ..ai_service import AIError, AIService, generation_details
from ..api_models import SiteChatRequest
from ..chat_continuation import continuation_message, merge_continuation
from ..chat_logic import (
    DEFAULT_NO_REASONING_DIRECTIVE,
    ThinkStreamSplitter,
    _apply_language_directive,
    _apply_reasoning_directive,
    _apply_response_length_directive,
    _limit_visible_words,
    _portfolio_context,
    _reasoning_disabled_for,
    _reasoning_suppressed_for,
    _response_length_max_tokens,
    _strip_generic_acknowledgement,
    conversation_id_for,
    log_error,
    reflective_empty_fallback,
    strip_thinking,
)
from ..chat_preferences import apply_response_format
from ..class_access import require_tool
from ..memory_service import session_memory
from ..platform_guidance import GUIDE_FILENAME, relevant_platform_guidance

# The guide excerpts travel in the system prompt, where a small model can drop
# them whole; the materials keep only this pointer as the cited source.
GUIDE_POINTER = ("Current CounselorBot function reference: the excerpts relevant to this "
                 "question are in the PLATFORM REFERENCE block of the instructions, when present.")
from ..prompt_config import (
    COUNSELORBOT_CHAT_MODE_TO_PROMPT_KEY,
    DEFAULT_COUNSELORBOT_CHAT_CONTEXT,
    DEFAULT_FRAMEWORK_CHAT_CONTEXT,
    DEFAULT_QUESTIONARI_CHAT_CONTEXT,
    DEFAULT_SITE_CHAT_KNOWLEDGE_CARD,
    DEFAULT_SITE_CHAT_PLATFORM_CONTEXT,
    DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_DOCENTE,
    DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_STUDENTE,
    DEFAULT_SYSTEM_PROMPT_SITE_DOCENTE,
    DEFAULT_SYSTEM_PROMPT_SITE_STUDENTE,
    SITE_CHAT_MODE_TO_PROMPT_KEY,
)
from ..prompt_contract import persona_context
from ..prompt_variants import level_envelopes
from ..rag_index import (
    COLLECTION_COMPETENZE,
    COLLECTION_COUNSELORBOT,
    COLLECTION_FRAMEWORK,
    COLLECTION_QUESTIONARI,
    DEFAULT_TOP_K,
    EmbeddingUnavailable,
    build_context,
    collection_exists,
    get_document_preview,
    get_index,
    list_collections,
)
from ..reasoning_profiles import plan_details
from ..sse import heartbeat
from ..strategy_memory import shared_response_memory

router = APIRouter()
get_db = database.get_personal_ai_db
logger = logging.getLogger(__name__)

_SITE_CHAT_GROUP_MARKERS = (
    "docente", "teacher", "educator", "professor", "faculty", "staff",
    "ricerc", "research", "researcher",
)


def _can_use_site_chat(identity: dict) -> bool:
    return bool(identity.get("authenticated"))


async def _require_site_chat_user(identity: dict = Depends(auth.get_current_user)) -> dict:
    if not _can_use_site_chat(identity):
        raise HTTPException(status_code=403, detail="Assistente disponibile solo per utenti autenticati")
    return identity


def _usage_cost_usd(usage: dict | None, provider: str | None = None, model: str | None = None) -> float | None:
    # 1. Costo esplicito (OpenRouter). 2. Stima da tabella prezzi (provider diretti).
    if isinstance(usage, dict):
        for key in ("cost", "cost_usd", "total_cost"):
            value = usage.get(key)
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                try:
                    return float(value)
                except ValueError:
                    continue
    return model_pricing.estimate_cost_usd(provider, model, usage)

_AUDIENCE_DEFAULT_PROMPT = {
    "docente": DEFAULT_SYSTEM_PROMPT_SITE_DOCENTE,
    "studente": DEFAULT_SYSTEM_PROMPT_SITE_STUDENTE,
}

_AUDIENCE_DEFAULT_PROMPT_COUNSELORBOT = {
    "docente": DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_DOCENTE,
    "studente": DEFAULT_SYSTEM_PROMPT_COUNSELORBOT_STUDENTE,
}

# Texts with a short variant for the local channel, with the default each falls back to.
_LEAN_TEXTS = {
    "counselorbot_chat_context": DEFAULT_COUNSELORBOT_CHAT_CONTEXT,
    "site_chat_knowledge_card": DEFAULT_SITE_CHAT_KNOWLEDGE_CARD,
    **{COUNSELORBOT_CHAT_MODE_TO_PROMPT_KEY[a]: p for a, p in _AUDIENCE_DEFAULT_PROMPT_COUNSELORBOT.items()},
    **{SITE_CHAT_MODE_TO_PROMPT_KEY[a]: p for a, p in _AUDIENCE_DEFAULT_PROMPT.items()},
}


def _normalize_collection(collection: str | None) -> str:
    # Accetta builtin + collezioni dinamiche create dall'admin.
    return collection if collection_exists(collection) else COLLECTION_COMPETENZE


def _resolve_counselor(db, counselor_id):
    """(persona, name) dal counselor attivo. None se non selezionato/non trovato."""
    if not counselor_id:
        return None, None
    counselor = personal_api.require_visible_counselor(db, counselor_id)
    if not counselor:
        return None, None
    return counselor.persona, counselor.name


_NO_MATERIAL_MESSAGE_BY_LANG = {
    "it": "Al momento non ho materiali del sito da consultare per rispondere. "
          "Riprova più tardi o contatta un amministratore.",
    "en": "I currently have no website materials to draw on to answer. "
          "Please try again later or contact an administrator.",
    "es": "Por el momento no tengo materiales del sitio para responder. "
          "Inténtalo de nuevo más tarde o contacta con un administrador.",
    "fr": "Je n'ai pour l'instant aucun matériel du site à consulter pour répondre. "
          "Réessaie plus tard ou contacte un administrateur.",
    "de": "Mir liegen derzeit keine Website-Materialien vor, um zu antworten. "
          "Bitte versuche es später erneut oder wende dich an einen Administrator.",
    "sv": "Jag har för närvarande inget webbplatsmaterial att utgå från för att svara. "
          "Försök igen senare eller kontakta en administratör.",
}


def _no_material_message(language: str | None) -> str:
    return _NO_MATERIAL_MESSAGE_BY_LANG.get(language or "it", _NO_MATERIAL_MESSAGE_BY_LANG["it"])


# Ricerca nei materiali non disponibile (backend di embedding irraggiungibile):
# testo per l'utente al posto dell'errore tecnico, che resta solo nei log.
_RETRIEVAL_UNAVAILABLE_MESSAGE_BY_LANG = {
    "it": "La ricerca nei materiali non è disponibile in questo momento. "
          "Riprova tra qualche minuto o contatta un amministratore.",
    "en": "Searching the materials is not available right now. "
          "Please try again in a few minutes or contact an administrator.",
    "es": "La búsqueda en los materiales no está disponible en este momento. "
          "Inténtalo de nuevo dentro de unos minutos o contacta con un administrador.",
    "fr": "La recherche dans les documents n'est pas disponible pour le moment. "
          "Réessaie dans quelques minutes ou contacte un administrateur.",
    "de": "Die Suche in den Materialien ist im Moment nicht verfügbar. "
          "Bitte versuche es in ein paar Minuten erneut oder wende dich an einen Administrator.",
    "sv": "Sökningen i materialet är inte tillgänglig just nu. "
          "Försök igen om några minuter eller kontakta en administratör.",
}


def _retrieval_unavailable_message(language: str | None) -> str:
    return _RETRIEVAL_UNAVAILABLE_MESSAGE_BY_LANG.get(
        language or "it", _RETRIEVAL_UNAVAILABLE_MESSAGE_BY_LANG["it"]
    )

# Etichetta interna per separare i like del site-chat nella memoria condivisa
# e nella vista admin (riusa il sistema feedback degli altri strumenti).
_SITE_QTYPE = "SITE"

# Le fonti sono mostrate come chip nel frontend: rimuovi i marcatori "[FONTE n]"
# / "(FONTE n)" che il modello a volte lascia inline nonostante il prompt.
_FONTE_RE = re.compile(
    r"\s*[\(\[]\s*(?:font[ei]|source[s]?)\s*\d+(?:\s*[;,e]+\s*(?:(?:font[ei]|source[s]?)\s*)?\d+)*\s*[\)\]]",
    re.IGNORECASE,
)


def _strip_fonte_tokens(text: str) -> str:
    if not text:
        return text
    t = _FONTE_RE.sub("", text)
    t = re.sub(r"\s*,(\s*,)+", ",", t)            # virgole multiple residue
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)        # spazio prima della punteggiatura
    t = re.sub(r"([,;:])\s*([.!?])", r"\2", t)    # ", ." -> "."
    t = re.sub(r"[ \t]{2,}", " ", t)
    return t


_INSTRUMENT_QUERY_PATTERNS = {
    code: re.compile(rf"(?<!\w){token}(?!\w)", re.IGNORECASE)
    for code, token in {
        "QSAR": "qsar",
        "QSA": "qsa",
        "ZTPI": "ztpi",
        "QPCS": "qpcs",
        "QPCC": "qpcc",
        "QAP": "qap",
        "SAVICKAS": "savickas",
    }.items()
}


def _without_inline_thinking(stream):
    """Separa il ragionamento inline (<think>...) prima di display, limite parole e voce.

    Stesso separatore della chat guidata: un provider che scrive il ragionamento
    nel contenuto non deve farlo comparire nemmeno per un istante.
    """
    splitter = ThinkStreamSplitter()
    for item in stream:
        if isinstance(item, dict) and item.get("type") in ("usage", "reasoning"):
            yield item
            continue
        text = item.get("text") if isinstance(item, dict) else item
        yield from splitter.feed(text or "")
    yield from splitter.flush()


def _filter_single_instrument_results(question: str, results: list[dict]) -> list[dict]:
    """Per richieste esplicite su un solo strumento esclude chunk estranei."""
    mentioned = [code for code, pattern in _INSTRUMENT_QUERY_PATTERNS.items() if pattern.search(question)]
    if len(mentioned) != 1:
        return results
    pattern = _INSTRUMENT_QUERY_PATTERNS[mentioned[0]]
    return [
        result for result in results
        if pattern.search(" ".join(str(result.get(key) or "") for key in ("source", "title", "text")))
    ]


def _platform_facts() -> str:
    """Strumenti, lingue e requisiti dell'analisi combinata letti dal codice (#751, C07).

    Il contesto salvato in Amministrazione tiene solo le attribuzioni: i fatti
    che il codice cambia non possono restare indietro in una copia.
    """
    from ..content_versions import APP_LOCALES
    from ..cross_synthesis import MIN_INSTRUMENTS, SCORED_INSTRUMENTS
    from ..orientation import TOOL_GROUPS

    groups = "; ".join(f"{label.split(' - ')[0].lower()}: {', '.join(ids)}" for label, ids in TOOL_GROUPS)
    return (
        "PLATFORM FACTS (generated from the running code, always current):\n"
        f"- This platform (CounselorBot) hosts these tools. {groups}.\n"
        f"- Interface and guided chat languages: {', '.join(APP_LOCALES)}. Which questionnaires can be filled "
        "in item by item, and in which language, depends on the language versions published for each one.\n"
        f"- A combined analysis is available when at least {MIN_INSTRUMENTS} of {', '.join(SCORED_INSTRUMENTS)} "
        "have a result."
    )


def _resolve_site_prompt(ai_service: AIService, audience: str, collection: str = COLLECTION_COMPETENZE,
                         platform_reference: str | None = None) -> str:
    audience = audience if audience in SITE_CHAT_MODE_TO_PROMPT_KEY else "studente"
    if collection == COLLECTION_COUNSELORBOT:
        key = COUNSELORBOT_CHAT_MODE_TO_PROMPT_KEY[audience]
        prompt = ai_service.config.get(key, _AUDIENCE_DEFAULT_PROMPT_COUNSELORBOT[audience])
        ctx = ai_service.config.get("counselorbot_chat_context", DEFAULT_COUNSELORBOT_CHAT_CONTEXT)
        card = ai_service.config.get("site_chat_knowledge_card", DEFAULT_SITE_CHAT_KNOWLEDGE_CARD)
    elif collection == COLLECTION_FRAMEWORK:
        key = SITE_CHAT_MODE_TO_PROMPT_KEY[audience]
        prompt = ai_service.config.get(key, _AUDIENCE_DEFAULT_PROMPT[audience])
        ctx = ai_service.config.get("framework_chat_context", DEFAULT_FRAMEWORK_CHAT_CONTEXT)
        card = ""
    elif collection == COLLECTION_QUESTIONARI:
        key = SITE_CHAT_MODE_TO_PROMPT_KEY[audience]
        prompt = ai_service.config.get(key, _AUDIENCE_DEFAULT_PROMPT[audience])
        ctx = ai_service.config.get("questionari_chat_context", DEFAULT_QUESTIONARI_CHAT_CONTEXT)
        card = ai_service.config.get("site_chat_knowledge_card", DEFAULT_SITE_CHAT_KNOWLEDGE_CARD)
    elif collection != COLLECTION_COMPETENZE:
        # Collezione dinamica: prompt di grounding generico, senza contesto
        # specifico del sito. Config opzionale: rag_chat_context_<slug>.
        key = SITE_CHAT_MODE_TO_PROMPT_KEY[audience]
        prompt = ai_service.config.get(key, _AUDIENCE_DEFAULT_PROMPT[audience])
        ctx = ai_service.config.get(f"rag_chat_context_{collection}", "")
        card = ""
    else:
        key = SITE_CHAT_MODE_TO_PROMPT_KEY[audience]
        prompt = ai_service.config.get(key, _AUDIENCE_DEFAULT_PROMPT[audience])
        ctx = _platform_facts() + "\n\n" + ai_service.config.get(
            "site_chat_platform_context", DEFAULT_SITE_CHAT_PLATFORM_CONTEXT)
        card = ai_service.config.get("site_chat_knowledge_card", DEFAULT_SITE_CHAT_KNOWLEDGE_CARD)
    preamble = "\n\n".join(p.strip() for p in (ctx, card) if p and p.strip())
    if preamble:
        prompt = f"{preamble}\n\n{prompt}"
    if collection == COLLECTION_COUNSELORBOT:
        reference = relevant_platform_guidance("") if platform_reference is None else platform_reference
        if reference:
            prompt = f"{prompt}\n\n{reference}"
    return prompt


def _top_k(ai_service: AIService) -> int:
    try:
        return max(1, min(int(ai_service.config.get("site_chat_top_k", DEFAULT_TOP_K)), 20))
    except (TypeError, ValueError):
        return DEFAULT_TOP_K


def _retrieval_params(ai_service: AIService):
    """Legge pesi categoria/pubblico, cap per sorgente e soglia dalla config DB."""
    cfg = ai_service.config

    def _parse(key, default):
        try:
            val = _json.loads(cfg.get(key) or "")
            return val if isinstance(val, dict) else default
        except (TypeError, ValueError):
            return default

    try:
        max_per_source = max(1, int(cfg.get("site_chat_max_per_source", 3)))
    except (TypeError, ValueError):
        max_per_source = 3
    try:
        min_score = float(cfg.get("site_chat_min_score", 0.2))
    except (TypeError, ValueError):
        min_score = 0.2
    return _parse("site_chat_category_weights", {}), _parse("site_chat_audience_weights", {}), max_per_source, min_score


@router.get("/site-chat/collections")
async def site_chat_collections(
    current_user: dict = Depends(_require_site_chat_user),
):
    """Collezioni RAG selezionabili nell'assistente (builtin + dinamiche)."""
    return list_collections()


@router.get("/site-chat/status")
async def site_chat_status(
    collection: str = Query(COLLECTION_COMPETENZE),
    current_user: dict = Depends(_require_site_chat_user),
    db: Session = Depends(get_db),
):
    """Stato dell'indice RAG della collezione (sola lettura). Carica da disco se
    questo worker non ha ancora l'indice in memoria (senza ricostruire)."""
    index = get_index(_normalize_collection(collection))
    if not index._loaded:
        index._load_from_disk()
    return index.stats()


@router.get("/site-chat/document")
async def site_chat_document(
    source: str = Query(...),
    collection: str = Query(COLLECTION_COMPETENZE),
    current_user: dict = Depends(_require_site_chat_user),
):
    """Anteprima di un documento citato (sola lettura), nella collezione indicata.

    Consente solo le sorgenti effettivamente indicizzate (no path arbitrari).
    Restituisce il PDF originale (application/pdf) o il markdown convertito (JSON).
    """
    coll = _normalize_collection(collection)
    index = get_index(coll)
    if not index._loaded:
        index._load_from_disk()
    valid_sources = {c["source"] for c in index.chunks}
    if source not in valid_sources:
        raise HTTPException(status_code=404, detail="Documento non disponibile")
    preview = get_document_preview(source, coll)
    if not preview:
        raise HTTPException(status_code=404, detail="Anteprima non disponibile per questo documento")
    if preview[0] == "pdf":
        return FileResponse(preview[1], media_type="application/pdf", filename=source.split("/")[-1])
    _, text, title = preview
    return {"type": "markdown", "source": source, "title": title, "content": text}


@router.post("/site-chat/reindex")
async def site_chat_reindex(
    collection: str = Query(COLLECTION_COMPETENZE),
    current_user: dict = Depends(auth.get_current_active_admin),
    db: Session = Depends(get_db),
):
    """Avvia il build atomico in background; BM25 resta disponibile (solo admin)."""
    ai_service = AIService(db)
    index = get_index(_normalize_collection(collection))
    estimate = await run_in_threadpool(index.estimate_reindex, ai_service)
    await run_in_threadpool(index.start_build, ai_service)
    return {"status": "building", "stats": index.stats(), "estimate": estimate}


@router.post("/site-chat/stream")
async def site_chat_stream(
    request: SiteChatRequest,
    current_user: dict = Depends(_require_site_chat_user),
    db: Session = Depends(get_db),
):
    """Risposta in streaming alla domanda sul sito, ancorata ai materiali.

    Eventi SSE: {"delta": "..."} per ogni pezzo, {"reasoning": "..."} per il
    thinking, infine {"done": true, "response": <full>, "session_id": ...,
    "sources": [...]}. Errori: {"error": "..."}.
    """
    require_tool(db, current_user, "assistant")
    session_id = request.session_id or str(uuid.uuid4())
    conversation_id = conversation_id_for(session_id, request.conversation_id)
    collection = _normalize_collection(request.collection)
    index = get_index(collection)
    personal_api.bind_counselor(db, request.counselor_id)
    ai_service = AIService(db, username=current_user.get("username"))
    platform_reference = (relevant_platform_guidance(request.message or "")
                          if collection == COLLECTION_COUNSELORBOT else None)
    system_prompt = _apply_language_directive(
        _resolve_site_prompt(ai_service, request.audience, collection, platform_reference), request.language, db=db
    )
    # Counselor AI: anteponi la persona al system prompt, se selezionato.
    c_persona, c_name = _resolve_counselor(db, request.counselor_id)
    persona_block = persona_context(c_persona, c_name) if c_persona else ""
    if c_persona:
        system_prompt = f"{persona_block}\n\n{system_prompt}"
    if _reasoning_disabled_for(ai_service):
        system_prompt = _apply_reasoning_directive(
            system_prompt, disabled=True,
            no_reasoning_directive=DEFAULT_NO_REASONING_DIRECTIVE,
        )
    system_prompt = _apply_response_length_directive(system_prompt, request.response_length,
                                                     partial_response=request.partial_response or "")
    system_prompt = apply_response_format(system_prompt, request.response_format)
    max_tokens = _response_length_max_tokens(request.response_length, request.max_tokens)
    top_k = _top_k(ai_service)
    question = (request.message or "").strip()
    student_context = (request.student_context or "").strip()[:6000]
    # Il portfolio dello studente viene recuperato lato server e aggiunto al
    # contesto, cosi' l'assistente lo conosce anche senza che il client lo passi.
    portfolio_context = _portfolio_context(db, current_user.get("username") or "")
    if portfolio_context:
        student_context = (f"{student_context}\n\n{portfolio_context}" if student_context else portfolio_context)[:7200]
    provider = ai_service.config.get("active_provider", "unknown")
    model = ai_service.config.get("model_name", "unknown")

    # Memoria conversazionale (continuità tra domande): stato + episodi pertinenti.
    # File-based, stesso store degli altri strumenti. Vuoto alla prima domanda.
    prior_memory = session_memory.get_relevant_context(
        session_id, query=question, include_scores=False
    )

    cat_weights, aud_weights, max_per_source, min_score = _retrieval_params(ai_service)
    usage_plan = prompt_usage.safe_plan("assistant", system_prompt, ai_service.config, step=collection,
                                        language=request.language or "it")
    # Retrieval and dispatch use the loaded config and independent short DB
    # operations. Release POST's BEGIN IMMEDIATE before embeddings/provider I/O.
    db.commit()
    db.close()

    def _log_and_persist(answer: str, sources: list[str], results: list[dict], usage: dict | None = None) -> str | None:
        """Logga l'interazione, aggiorna la memoria conversazionale e crea il
        candidato per il 'mi piace'. Ritorna response_id (per l'evento done)."""
        prompt_usage.observe(usage_plan, answer)
        actual_provider = getattr(ai_service, "last_provider", None) or provider
        actual_model = getattr(ai_service, "last_model", None) or model
        plan_getter = getattr(ai_service, "_plan", None)
        reasoning_plan = plan_getter() if callable(plan_getter) else None
        log_db = database.write_session()
        response_id = None
        try:
            cost_usd = _usage_cost_usd(usage, actual_provider, actual_model)
            log_entry = models.Log(
                session_id=session_id,
                conversation_id=conversation_id,
                action="site_chat",
                username=current_user.get("username") or None,
                email=current_user.get("email") or None,
                provider=actual_provider,
                model_name=actual_model,
                cost_usd=cost_usd,
                questionnaire_type=_SITE_QTYPE,
                phase=request.audience or None,
                details=pii.redact_details({
                    "conversation_id": conversation_id,
                    "audience": request.audience,
                    "question": question,
                    "answer": answer,
                    "sources": sources,
                    "provider": actual_provider,
                    "model": actual_model,
                    "model_attempts": getattr(ai_service, "last_attempts", []),
                    "n_results": len(results) if results else 0,
                    "usage": usage,
                    "response_length": request.response_length,
                    "effective_response_length": request.response_length,
                    "reasoning_disabled": (
                        _reasoning_suppressed_for(ai_service)
                        if reasoning_plan is None
                        else not bool(getattr(reasoning_plan, "enabled", False))
                    ),
                    "reasoning_plan": plan_details(reasoning_plan),
                    "reasoning_present": bool(getattr(ai_service, "last_thinking", None)),
                    "completion": getattr(ai_service, "last_completion", None),
                    "context_budget": getattr(ai_service, "last_context_report", None),
                    "cost_usd": cost_usd,
                    "credential_source": "personal" if getattr(ai_service, "personal_target", None) else "system",
                    "shared_owner": getattr(ai_service, "shared_owner", None),
                }, "question", "answer"),
            )
            log_db.add(log_entry)
            response_id = shared_response_memory.create_candidate(
                log_db, answer, _SITE_QTYPE, phase=request.audience, language=request.language or "it",
            )
            if response_id:
                log_entry.response_id = response_id
            log_db.commit()
        except Exception as e:
            logger.error("Site-chat log fallito: %s", e)
            log_db.rollback()
            response_id = None
        finally:
            log_db.close()
        # Memoria conversazionale (su disco, indipendente dal DB).
        try:
            session_memory.record_interaction(
                session_id,
                user_message=question,
                transcript_user=question,
                bot_response=answer,
                questionnaire_type=_SITE_QTYPE,
                phase=request.audience,
                language=request.language or "it",
            )
        except Exception as e:
            logger.error("Site-chat memoria fallita: %s", e)
        return response_id

    def event_gen():
        # Retrieval (embeddings/IO bloccanti) fuori dall'event loop.
        try:
            results = index.search(
                ai_service, question, top_k,
                request.audience, cat_weights, aud_weights, max_per_source, min_score,
            )
        except AIError as e:
            if not isinstance(e, EmbeddingUnavailable):  # già segnalato una volta da rag_index
                logger.error("Site-chat retrieval AIError: %s", e)
            with database.write_session() as err_db:
                log_error(err_db, session_id, str(e), action="chat_error", questionnaire_type=_SITE_QTYPE,
                          mode="site_chat", phase=request.audience, conversation_id=conversation_id)
            results = None
            retrieval_error = _retrieval_unavailable_message(request.language)
        else:
            retrieval_error = None
            results = _filter_single_instrument_results(question, results)

        if platform_reference is not None:
            # The live document is sufficient grounding for platform help even when
            # the embedding service is unavailable. Other collections retain their
            # existing failure behavior. Drop old indexed copies of this same file.
            results = [{"source": GUIDE_FILENAME, "title": "CounselorBot: funzionalità attuali",
                        "text": GUIDE_POINTER}] + [
                result for result in (results or []) if result["source"] != GUIDE_FILENAME
            ]
            retrieval_error = None

        # Errore di retrieval (es. modello embedding non disponibile)
        if retrieval_error is not None:
            yield f"data: {_json.dumps({'error': retrieval_error})}\n\n"
            return
        # Nessun materiale indicizzato (stato di errore infra): non persiste.
        if not results:
            if request.partial_response:
                yield f"data: {_json.dumps({'error': 'Continuation materials unavailable.'})}\n\n"
                return
            no_material = _no_material_message(request.language)
            yield f"data: {_json.dumps({'delta': no_material, 'display': no_material})}\n\n"
            yield f"data: {_json.dumps({'done': True, 'response': no_material, 'session_id': session_id, 'conversation_id': conversation_id, 'sources': []})}\n\n"
            return

        guide_chars = len(GUIDE_POINTER) if platform_reference is not None else 0

        def assemble(context, memory, student):
            memory_block = (
                f"PREVIOUS CONVERSATION (for continuity only, NOT a source):\n{memory}\n\n---\n\n"
                if memory else ""
            )
            student_context_block = (
                "PRIVATE STUDENT CONTEXT (from the authenticated student's profile; use it only to help "
                "the student reflect, do NOT present it as a document source):\n"
                f"{student}\n\n---\n\n"
                if student else ""
            )
            return continuation_message(
                f"{memory_block}"
                f"{student_context_block}"
                f"MATERIALS (extracted from website documents):\n\n{context}\n\n"
                f"---\n\nQUESTION:\n{question}",
                request.partial_response,
            )

        def lean_message(limits):
            # Local channel: the level's top sources, a shorter private context and memory.
            top = results[:limits["knowledge_top_n"]] if limits.get("knowledge_top_n") else results
            knowledge = limits.get("knowledge_tokens")
            lean, _ = build_context(top, max_chars=(knowledge * 3 if knowledge is not None else 10000) + guide_chars)
            profile, turns = limits.get("profile_tokens"), limits.get("history_turns")
            return assemble(lean, prior_memory if turns is None else prior_memory[:turns * 300],
                            student_context if profile is None else student_context[:profile * 3])

        context, sources = build_context(results, max_chars=10000 + guide_chars)
        full_message = assemble(context, prior_memory, student_context)
        ai_service.context_data = level_envelopes(
            ai_service.config, system_prompt, full_message,
            {key: (ai_service.config.get(key, default) or "").strip() for key, default in _LEAN_TEXTS.items()},
            message_for=lean_message, fragments={"persona": persona_block} if persona_block else None)
        visible_length = None if request.partial_response else request.response_length
        chunks: list[str] = [request.partial_response]
        usage_info = None
        previous_display = request.partial_response
        try:
            for item in _without_inline_thinking(
                    ai_service.stream_response(full_message, system_prompt, "site-chat", max_tokens=max_tokens)):
                if isinstance(item, dict) and item.get("type") == "usage":
                    usage_info = item.get("usage")
                    continue
                text = item.get("text") if isinstance(item, dict) else item
                if not text:
                    continue
                if isinstance(item, dict) and item.get("type") == "reasoning":
                    if not _reasoning_suppressed_for(ai_service):
                        yield f"data: {_json.dumps({'reasoning': text})}\n\n"
                    continue
                chunks.append(text)
                raw_answer = merge_continuation(chunks[0], "".join(chunks[1:]))
                display_response, truncated = _limit_visible_words(
                    control_markers.strip_for_display(_strip_fonte_tokens(raw_answer)), visible_length
                )
                event = {"display": display_response}
                if request.response_length is None:
                    event["delta"] = display_response[len(previous_display):] if display_response.startswith(previous_display) else ""
                previous_display = display_response
                yield f"data: {_json.dumps(event)}\n\n"
                if truncated:
                    break

            raw_answer = merge_continuation(chunks[0], "".join(chunks[1:]), final=True)
            answer = _strip_generic_acknowledgement(
                control_markers.strip_control_markers(_strip_fonte_tokens(strip_thinking(raw_answer))))
            answer = strip_thinking(answer)
            if not answer.strip():
                answer = reflective_empty_fallback(None, request.language)
            if request.partial_response and (not "".join(chunks[1:]).strip() or answer.strip() == request.partial_response.strip()):
                raise AIError("The provider returned no continuation.")
            answer, truncated = _limit_visible_words(answer, visible_length)
            if truncated:
                yield f"data: {_json.dumps({'done': True, 'incomplete': True, 'response': answer, 'session_id': session_id, 'conversation_id': conversation_id})}\n\n"
                return
            response_id = _log_and_persist(answer, sources, results, usage_info)
            yield f"data: {_json.dumps({'done': True, 'response': answer, 'session_id': session_id, 'conversation_id': conversation_id, 'sources': sources, 'response_id': response_id})}\n\n"
        except Exception as e:
            logger.error("Errore site-chat stream %s: %s", session_id, e)
            if isinstance(e, AIError):
                err_db = database.write_session()
                try:
                    log_error(err_db, session_id, str(e), action="chat_error",
                              questionnaire_type=_SITE_QTYPE, mode="site_chat", phase=request.audience,
                              conversation_id=conversation_id, generation_details=generation_details(ai_service))
                finally:
                    err_db.close()
            yield f"data: {_json.dumps({'error': str(e)})}\n\n"

    def stream_events():
        yield f"data: {_json.dumps({'session_id': session_id, 'conversation_id': conversation_id})}\n\n"
        yield from event_gen()

    return StreamingResponse(
        heartbeat(stream_events()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
