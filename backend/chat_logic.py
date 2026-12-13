"""Logica di chat e helper puri estratti da main.py.

Nessun endpoint qui: solo funzioni di supporto (risoluzione prompt,
sanitizzazione QSA/ZTPI, contesto recuperato, ecc.) e le costanti correlate.
Importato dai router in backend/routes/."""
import asyncio
import json
import logging
import re
import uuid
from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy import func

from . import database, experimental_directives, models, prompt_config, prompt_revisions, stage_layout
from . import recommendation_service as _recommendation_service
from .ai_service import AIService
from .anonymous_codes import code_for_identity
from .api_models import ChatRequest
from .certified_strategy_service import certified_strategy_memory
from .goal_draft import is_goal_instrument
from .guided_step_label_i18n import STEP_LABEL_I18N, resolve_step_label
from .i18n_fields import localized
from .idea_map import IDEA_INSTRUMENT, focused_branch, map_context_for
from .idea_reference import reference_context_for
from .idea_sources import context_for as idea_sources_context_for
from .memory_service import session_memory
from .obiettivo_layout import active_guided_steps
from .practice_notebooks import (
    is_plan_manager,
    practice_notebook_context,
    requested_practice_notebook,
    simulation_notice,
)
from .prompt_config import (
    DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS,
    DEFAULT_EVENTO_STUDIO_GUIDED_STEPS,
    DEFAULT_FUTURO_GUIDED_STEPS,
    DEFAULT_GUIDED_STEPS,
    DEFAULT_IDEA_GUIDED_STEPS,
    DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS,
    DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS,
    DEFAULT_QAP_GUIDED_STEPS,
    DEFAULT_RIASEC_GUIDED_STEPS,
    DEFAULT_QPCC_GUIDED_STEPS,
    DEFAULT_QPCS_GUIDED_STEPS,
    DEFAULT_QSAR_GUIDED_STEPS,
    DEFAULT_SAVICKAS_GUIDED_STEPS,
    DEFAULT_SYSTEM_PROMPT_GENERIC,
    FREE_CHAT_MODE,
    STRATEGIES_STEP_MODE,
    DEFAULT_ZTPI_GUIDED_STEPS,
    GUIDED_PHASE_ALIASES,
    GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS,
    MODE_TO_SYSTEM_PROMPT_KEY,
    SYSTEM_PROMPT_DEFAULTS,
    WELCOME_PHASE_IDS,
)
from .rag_index import (
    EmbeddingUnavailable,
    counselorbot_rag_index,
    questionari_rag_index,
    site_rag_index,
)
from .rag_index import build_context as rag_build_context
from .reasoning_profiles import is_mandatory_reasoning, supports_reasoning
from .skills import engine as skills_engine
from .skills import intents as skills_intents
from .strategy_memory import (
    APPROVED_STRATEGIES_CONFIG_KEY,
    shared_response_memory,
    strategy_memory,
)
from .student_context import LEARNER_PROFILE_LABELS
from .teacher_context import (
    class_context_for_practice,
    class_context_for_student,
    teacher_groups_context,
    teacher_notebook_context,
)

logger = logging.getLogger(__name__)

# Taccuino nel contesto, default per strumento: la docenza parla di se come
# insegnante, tutto il resto del discente. Il docente puo' cambiare a mano dal
# popover Opzioni (request.notebook_context), il default resta per tutti.
DEFAULT_NOTEBOOK_CONTEXT: dict[str, str] = {"OBIETTIVO_DOCENZA": "teacher"}


async def _memory_cleanup_loop(interval_seconds: int = 600):
    """Background task: pulisce sessioni scadute ogni 10 minuti."""
    while True:
        await asyncio.sleep(interval_seconds)
        removed = session_memory.cleanup_expired()
        if removed:
            logger.info(f"Memory cleanup: rimosse {removed} sessioni scadute")


def _get_int_config(db, key: str, default: int) -> int:
    """Legge una config intera dalla tabella configs (fallback a default)."""
    try:
        row = db.query(models.Config).filter(models.Config.key == key).first()
        if row and row.value not in (None, ""):
            return int(row.value)
    except (ValueError, TypeError):
        pass
    return default


def full_prompt_logging_enabled(db, default: bool = True) -> bool:
    """True se i log devono salvare il prompt finale completo + envelope messaggi.

    Controllato dalla config DB `log_full_prompt` (default attiva). Letto per-richiesta
    dalla sessione disponibile a ogni punto di log, quindi editabile live in admin
    senza wiring di startup/global (a differenza di `log_pii_redact`)."""
    try:
        row = db.query(models.Config).filter(models.Config.key == "log_full_prompt").first()
        if row and row.value not in (None, ""):
            return str(row.value).strip().lower() not in ("0", "false", "no", "off")
    except Exception:
        pass
    return default


def build_log_envelope(system_prompt_final: str, full_message: str, history) -> dict:
    """Envelope da persistere nei log: stessa forma del prompt-audit dry-run
    (`{system_prompt_final, full_message, history}`), così audit e produzione sono
    confrontabili. La redazione PII e' applicata a parte (`pii.redact_envelope`)."""
    return {
        "system_prompt_final": system_prompt_final,
        "full_message": full_message,
        "history": list(history or []),
    }


def conversation_id_for(session_id: Optional[str], requested: Optional[str] = None) -> str:
    """Stable id used to group all log rows for one chat conversation."""
    # ponytail: generate new UUID if requested is empty to keep conversation_id unique from session_id
    candidate = (requested or "").strip()
    return candidate or str(uuid.uuid4())


def log_error(db, session_id: str, error: str, *, identity: Optional[dict] = None,
              action: str = "chat_error", questionnaire_type: Optional[str] = None,
              mode: Optional[str] = None, phase: Optional[str] = None,
              conversation_id: Optional[str] = None, generation_details: Optional[dict] = None) -> None:
    """Scrive un record di log per un errore di chat. Best-effort: non propaga
    eccezioni (un fallimento di logging non deve peggiorare l'errore originale)."""
    try:
        ident = identity or {}
        resolved_conversation_id = conversation_id_for(session_id, conversation_id)
        db.add(models.Log(
            session_id=session_id,
            conversation_id=resolved_conversation_id,
            action=action,
            username=ident.get("username") or None,
            email=ident.get("email") or None,
            anonymous_research_code=code_for_identity(db, ident),
            questionnaire_type=questionnaire_type,
            mode=mode,
            phase=phase,
            details={**(generation_details or {}), "error": str(error)[:1000], "conversation_id": resolved_conversation_id},
        ))
        db.commit()
    except Exception as e:  # pragma: no cover - difensivo
        logger.warning(f"Scrittura log di errore fallita: {e}")
        try:
            db.rollback()
        except Exception:
            pass


async def _log_retention_loop(interval_seconds: int = 3600):
    """Background task: cancella i log più vecchi di `log_retention_days` (default 90).

    Rispetta GDPR (diritto alla limitazione di conservazione) in un contesto di
    counseling con studenti. Il job gira ogni ora; se la config è 0 o negativa,
    la retention è disattivata (nessuna cancellazione).
    """
    from sqlalchemy import text as sa_text

    from .database import write_session
    while True:
        await asyncio.sleep(interval_seconds)
        db = write_session()
        try:
            days = _get_int_config(db, "log_retention_days", 90)
            if days <= 0:
                continue
            stmt = sa_text(
                "DELETE FROM logs WHERE timestamp < now() - (:days || ' days')::interval"
            )
            result = db.execute(stmt, {"days": days})
            db.commit()
            deleted = getattr(result, "rowcount", 0) or 0
            if deleted:
                logger.info(f"Log retention: cancellati {deleted} record > {days}gg")
        except Exception as e:
            logger.warning(f"Log retention loop fallito: {e}")
            db.rollback()
        finally:
            db.close()


def _ensure_questionnaire_guided_steps(db, questionnaire_type: str) -> None:
    """Ensure default guided steps exist for the requested questionnaire."""
    defaults_by_type = {
        "QSA": DEFAULT_GUIDED_STEPS,
        "QSAr": DEFAULT_QSAR_GUIDED_STEPS,
        "ZTPI": DEFAULT_ZTPI_GUIDED_STEPS,
        "SAVICKAS": DEFAULT_SAVICKAS_GUIDED_STEPS,
        "QPCS": DEFAULT_QPCS_GUIDED_STEPS,
        "QPCC": DEFAULT_QPCC_GUIDED_STEPS,
        "QAP": DEFAULT_QAP_GUIDED_STEPS,
        "RIASEC": DEFAULT_RIASEC_GUIDED_STEPS,
        "IDEA": DEFAULT_IDEA_GUIDED_STEPS,
        "EVENTO_STUDIO": DEFAULT_EVENTO_STUDIO_GUIDED_STEPS,
        "EVENTO_PROFESSIONALE": DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS,
        "FUTURO": DEFAULT_FUTURO_GUIDED_STEPS,
        "OBIETTIVO_STUDIO": DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS,
        "OBIETTIVO_DOCENZA": DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS,
    }

    if questionnaire_type not in defaults_by_type:
        return

    defaults = defaults_by_type[questionnaire_type]

    existing_ids = {
        row.id
        for row in (
            db.query(models.GuidedStep.id)
            .filter(models.GuidedStep.questionnaire_type == questionnaire_type)
            .all()
        )
    }

    # Seed dei default solo su percorsi vuoti: se il questionario ha già step
    # (es. percorso dettagliato custom), NON mescolare i default compatti
    # (creava step duplicati con lo stesso sort_order in QAP/QPCS/QPCC).
    if existing_ids:
        return

    changed = False
    for step_def in defaults:
        if step_def["id"] in existing_ids:
            continue
        payload = dict(step_def)
        payload["questionnaire_type"] = questionnaire_type
        # Le traduzioni delle etichette sono seminate all'avvio; uno step creato
        # dopo, alla prima richiesta dello strumento, resterebbe solo in
        # italiano nelle altre cinque lingue.
        if not payload.get("label_i18n"):
            translations = STEP_LABEL_I18N.get(step_def["id"])
            if translations:
                payload["label_i18n"] = dict(translations)
        db.add(models.GuidedStep(**payload))
        prompt_revisions.record(
            db,
            prompt_revisions.SCOPE_GUIDED_STEP,
            payload["id"],
            payload.get("prompt", ""),
            prompt_revisions.ORIGIN_SEED,
            note="default di fabbrica",
        )
        changed = True

    if changed:
        db.commit()


def _clamp_max_tokens(value: Optional[int], default: Optional[int] = None) -> Optional[int]:
    if value is None:
        return default
    return max(128, min(int(value), 8192))


RESPONSE_LENGTH_PROFILES = {
    # La lunghezza e' un intervallo, non solo un tetto: senza un minimo il
    # modello tende a fermarsi alla prima frase utile. `target_words` guida la
    # stesura, `max_words` resta il limite hard applicato anche in streaming.
    "short": {"min_words": 35, "target_words": 65, "max_words": 80, "max_tokens": 1000},
    "medium": {"min_words": 110, "target_words": 190, "max_words": 260, "max_tokens": 2000},
    "long": {"min_words": 260, "target_words": 430, "max_words": 600, "max_tokens": 4000},
}
_VISIBLE_WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)


def _response_length_max_tokens(response_length: Optional[str], legacy_max_tokens: Optional[int]) -> Optional[int]:
    profile = RESPONSE_LENGTH_PROFILES.get(response_length or "")
    if profile:
        return profile["max_tokens"]
    return _clamp_max_tokens(legacy_max_tokens)


def _apply_response_length_directive(
    system_prompt: str, response_length: Optional[str], partial_response: str = "",
) -> str:
    profile = RESPONSE_LENGTH_PROFILES.get(response_length or "")
    if not profile:
        return system_prompt
    if partial_response:
        # La ripresa completa la stessa risposta: un nuovo mandato di risposta
        # completa porterebbe a ricominciare e a ripetere i blocchi privati.
        used = len(_VISIBLE_WORD_RE.findall(partial_response))
        return (
            f"{system_prompt}\n\n[RESPONSE LENGTH - CONTINUATION] This turn completes an interrupted "
            f"answer whose visible part already has {used} words. Write only the missing part: about "
            f"{max(profile['target_words'] - used, 0)} more words, at most {max(profile['max_words'] - used, 0)}; "
            "if the visible part is nearly complete, close it in one sentence. Do not write a new complete "
            "answer and do not mention this instruction. The limit applies only to the student-facing "
            "text, not to private blocks."
        )
    emphasis = {
        "short": "Compress to the essential: the direct answer, one or two supporting details, "
                 "and no preamble or repetition.",
        "medium": "Develop the answer with the essential context, one concrete example or "
                  "connection, and a clear close.",
        "long": "Develop the answer in depth with concrete details, examples and connections "
                "drawn from the conversation. Add substance, not filler or repetition.",
    }.get(response_length, "Prioritize the direct answer and essential context.")
    return (
        f"{system_prompt}\n\n[RESPONSE LENGTH - BINDING] Write a complete, self-contained visible answer "
        f"of about {profile['target_words']} words, within {profile['min_words']}-{profile['max_words']} words. "
        f"{emphasis} Conclude naturally and do not mention this instruction. The range applies only "
        "to the student-facing answer, not to private reasoning. If a task contract requires a "
        "verbatim text or a fixed structured block, honor that contract over the range."
    )


def _balance_bold_truncation(text: str) -> str:
    """Se il taglio ha lasciato un ``**`` aperto, lo rimuove e il testo dopo."""
    if not text or text.count('**') % 2 == 0:
        return text
    idx = text.rfind('**')
    if idx >= 0:
        text = text[:idx].rstrip()
    return text


def _limit_visible_words(text: str, response_length: Optional[str]) -> tuple[str, bool]:
    profile = RESPONSE_LENGTH_PROFILES.get(response_length or "")
    if not profile:
        return text, False

    matches = list(_VISIBLE_WORD_RE.finditer(text))
    max_words = profile["max_words"]
    if len(matches) <= max_words:
        return text, False

    cutoff = matches[max_words - 1].end()
    natural_floor = matches[max(int(max_words * 0.75) - 1, 0)].start()
    grace_words = min(len(matches), int(max_words * 1.15))
    grace_cutoff = matches[grace_words - 1].end()
    sentence_ends = [
        match.end()
        for match in re.finditer(r"[.!?](?=\s|$)", text[:grace_cutoff])
        if match.end() >= natural_floor
    ]
    if sentence_ends:
        return _balance_bold_truncation(text[:sentence_ends[-1]].rstrip()), True

    bounded = text[:cutoff].rstrip(" ,;:-")
    return _balance_bold_truncation(f"{bounded}…"), True


# Lingue supportate per la risposta dell'AI (codice -> nome inglese, nome nativo)
SUPPORTED_AI_LANGUAGES = {
    "it": ("Italian", "italiano"),
    "en": ("English", "English"),
    "es": ("Spanish", "español"),
    "fr": ("French", "français"),
    "de": ("German", "Deutsch"),
    "sv": ("Swedish", "svenska"),
}


def _get_language_mappings(db=None) -> dict:
    """Legge le mappature placeholder lingua dal DB se disponibili, altrimenti
    restituisce il dict hardcoded SUPPORTED_AI_LANGUAGES.
    Il valore salvato è un JSON con chiave=lang_code, valore=[nome_inglese, nome_nativo]."""
    if db is None:
        return dict(SUPPORTED_AI_LANGUAGES)
    row = db.query(models.Config).filter(models.Config.key == "placeholder_language_mappings").first()
    if not row or not (row.value or "").strip():
        return dict(SUPPORTED_AI_LANGUAGES)
    try:
        parsed = json.loads(row.value.strip())
        if isinstance(parsed, dict):
            return {k: tuple(v) for k, v in parsed.items()}
    except (ValueError, TypeError):
        pass
    return dict(SUPPORTED_AI_LANGUAGES)


_QSA_FACTOR_NAMES = {
    "it": {
        "C1": "Strategie elaborative", "C2": "Autoregolazione", "C3": "Disorientamento",
        "C4": "Disponibilità alla collaborazione", "C5": "Uso di organizzatori semantici",
        "C6": "Difficoltà di concentrazione", "C7": "Autointerrogazione",
        "A1": "Ansietà di base", "A2": "Volizione",
        "A3": "Attribuzione a cause controllabili", "A4": "Attribuzione a cause incontrollabili",
        "A5": "Mancanza di perseveranza", "A6": "Percezione di competenza",
        "A7": "Interferenze emotive",
    },
    "en": {
        "C1": "Elaborative strategies", "C2": "Self-regulation", "C3": "Disorientation",
        "C4": "Willingness to collaborate", "C5": "Use of semantic organisers",
        "C6": "Concentration difficulties", "C7": "Self-questioning",
        "A1": "Baseline anxiety", "A2": "Volition",
        "A3": "Attribution to controllable causes", "A4": "Attribution to uncontrollable causes",
        "A5": "Lack of perseverance", "A6": "Perceived competence",
        "A7": "Emotional interference",
    },
    "es": {
        "C1": "Estrategias elaborativas", "C2": "Autorregulación", "C3": "Desorientación",
        "C4": "Disposición a colaborar", "C5": "Uso de organizadores semánticos",
        "C6": "Dificultades de concentración", "C7": "Autointerrogación",
        "A1": "Ansiedad de base", "A2": "Volición",
        "A3": "Atribución a causas controlables", "A4": "Atribución a causas incontrolables",
        "A5": "Falta de perseverancia", "A6": "Percepción de competencia",
        "A7": "Interferencias emocionales",
    },
    "fr": {
        "C1": "Stratégies d'élaboration", "C2": "Autorégulation", "C3": "Désorientation",
        "C4": "Disposition à collaborer", "C5": "Usage d'organisateurs sémantiques",
        "C6": "Difficultés de concentration", "C7": "Auto-questionnement",
        "A1": "Anxiété de base", "A2": "Volition",
        "A3": "Attribution à des causes contrôlables", "A4": "Attribution à des causes incontrôlables",
        "A5": "Manque de persévérance", "A6": "Perception de compétence",
        "A7": "Interférences émotionnelles",
    },
    "de": {
        "C1": "Elaborationsstrategien", "C2": "Selbstregulation", "C3": "Desorientierung",
        "C4": "Kooperationsbereitschaft", "C5": "Verwendung semantischer Organisatoren",
        "C6": "Konzentrationsschwierigkeiten", "C7": "Selbstbefragung",
        "A1": "Grundangst", "A2": "Volition",
        "A3": "Attribution auf kontrollierbare Ursachen", "A4": "Attribution auf unkontrollierbare Ursachen",
        "A5": "Mangelnde Ausdauer", "A6": "Kompetenzwahrnehmung",
        "A7": "Emotionale Interferenzen",
    },
    "sv": {
        "C1": "Bearbetningsstrategier", "C2": "Självreglering", "C3": "Desorientering",
        "C4": "Samarbetsvilja", "C5": "Användning av semantiska organisatörer",
        "C6": "Koncentrationssvårigheter", "C7": "Självfrågande",
        "A1": "Grundångest", "A2": "Vilja",
        "A3": "Attribution till kontrollerbara orsaker", "A4": "Attribution till okontrollerbara orsaker",
        "A5": "Brist på uthållighet", "A6": "Upplevd kompetens",
        "A7": "Emotionella störningar",
    },
}

_QSAR_FACTOR_NAMES = {
    "it": {
        "C1r": "Strategie elaborative per comprendere e ricordare",
        "C2r": "Strategie autoregolative",
        "C3r": "Strategie grafiche e organizzatori semantici",
        "C4r": "Carenza nel controllo dell'attenzione",
        "A1r": "Ansietà e controllo delle emozioni",
        "A2r": "Volizione",
        "A3r": "Attribuzioni causali",
        "A4r": "Percezione di competenza",
    },
    "en": {
        "C1r": "Elaborative strategies for understanding and remembering",
        "C2r": "Self-regulated strategies",
        "C3r": "Graphic strategies and semantic organisers",
        "C4r": "Lack of attention control",
        "A1r": "Anxiety and emotional control",
        "A2r": "Volition",
        "A3r": "Causal attributions",
        "A4r": "Perceived competence",
    },
    "es": {
        "C1r": "Estrategias elaborativas para comprender y recordar",
        "C2r": "Estrategias autorregulativas",
        "C3r": "Estrategias gráficas y organizadores semánticos",
        "C4r": "Falta de control de la atención",
        "A1r": "Ansiedad y control de las emociones",
        "A2r": "Volición",
        "A3r": "Atribuciones causales",
        "A4r": "Percepción de competencia",
    },
    "fr": {
        "C1r": "Stratégies élaboratives pour comprendre et mémoriser",
        "C2r": "Stratégies autorégulées",
        "C3r": "Stratégies graphiques et organisateurs sémantiques",
        "C4r": "Manque de contrôle de l'attention",
        "A1r": "Anxiété et contrôle des émotions",
        "A2r": "Volition",
        "A3r": "Attributions causales",
        "A4r": "Perception de compétence",
    },
    "de": {
        "C1r": "Elaborative Strategien zum Verstehen und Erinnern",
        "C2r": "Selbstregulative Strategien",
        "C3r": "Grafische Strategien und semantische Organisatoren",
        "C4r": "Mangelnde Aufmerksamkeitssteuerung",
        "A1r": "Angst und Emotionskontrolle",
        "A2r": "Volition",
        "A3r": "Kausale Attributionen",
        "A4r": "Kompetenzwahrnehmung",
    },
    "sv": {
        "C1r": "Bearbetningsstrategier för förståelse och minne",
        "C2r": "Självreglerande strategier",
        "C3r": "Grafiska strategier och semantiska organisatörer",
        "C4r": "Bristande kontroll över uppmärksamheten",
        "A1r": "Ångest och kontroll av känslor",
        "A2r": "Vilja",
        "A3r": "Orsaksförklaringar",
        "A4r": "Upplevd kompetens",
    },
}


_QSA_FACTOR_NAME_ALIASES = {
    "it": {
        "C4": ("disponibilità a collaborare",),
    },
}


# Fattori QSA invertiti: punteggio basso (1-3) = Forza, alto (7-9) = Area di crescita.
# Allineato a frontend questionnaires.ts -> QUESTIONNAIRES.QSA.invertedFactors.
_QSA_INVERTED_CODES = ("C3", "C6", "A1", "A4", "A5", "A7")
_QSAR_INVERTED_CODES = ("C4r", "A1r")


DEFAULT_THINKING_DIRECTIVE = (
    "[THINKING] If you reason before answering, put ALL of your reasoning inside "
    "ONE single block at the very beginning, wrapped exactly in <think> and "
    "</think> tags, and keep it concise (a few short lines). After </think>, write "
    "the student-facing answer directly: it must NOT contain your plan, your "
    "checklist, phrases like (in any language) 'Internal activation', 'I need to', 'I have the scores', nor "
    "any meta-commentary about what you are doing. Never start the visible answer "
    "with a preparatory checklist (in any language) such as 'I need to analyse', 'Identify the common "
    "thread', 'Structure the content' or 'Propose concrete actions'. Never expose "
    "reasoning outside the <think> block."
)

DEFAULT_NO_REASONING_DIRECTIVE = (
    "[NO REASONING] Do not produce a private reasoning block. Do not output "
    "<think>, <thinking> or <sto_pensando> tags. Do not write internal working "
    "notes addressed to yourself, such as a plan, a checklist or phrases that "
    "announce your own process ('I need to analyse', 'I identify', 'I have the "
    "scores', 'I will structure'), in any language. Start "
    "directly with the student-facing answer. You may explain to the student, in "
    "plain language, the steps and evidence that led to a conclusion; orientation "
    "requested by the task is part of that answer. If the task requires a private "
    "structured block, emit only the exact block requested by the task, outside "
    "the visible answer."
)

_DIRECTIVE_BLOCK_RE = re.compile(
    r"\[{marker}\].*?(?=\n\s*\n\[[A-Z][A-Z0-9 _-]*\]|\Z)",
    re.DOTALL,
)


def _remove_directive_block(system_prompt: str, marker: str) -> str:
    pattern = re.compile(_DIRECTIVE_BLOCK_RE.pattern.format(marker=re.escape(marker)), re.DOTALL)
    return pattern.sub("", system_prompt).rstrip()


def _apply_reasoning_directive(
    system_prompt: str,
    *,
    disabled: bool,
    thinking_directive: str = "",
    no_reasoning_directive: str = "",
) -> str:
    """Sostituisce la direttiva di reasoning invece di aggiungerla sempre.

    Con ``disabled=True`` il prompt non deve contenere nessun invito a produrre
    un blocco di pensiero: un ``[THINKING]`` residuo nel prompt di step o nella
    configurazione vanificherebbe il selettore «Nessuno». Con ``disabled=False``
    si ripristina la direttiva canonica (o quella personalizzata dal DB).
    """
    prompt = _remove_directive_block(system_prompt, "THINKING")
    prompt = _remove_directive_block(prompt, "NO REASONING")
    directive = (no_reasoning_directive if disabled else thinking_directive).strip()
    if not directive:
        return re.sub(r"\n{3,}", "\n\n", prompt)
    return re.sub(r"\n{3,}", "\n\n", f"{prompt.rstrip()}\n\n{directive}")



def _reasoning_suppressed_for(ai_service) -> bool:
    """True se gli eventi di reasoning vanno nascosti, anche su mock semplici."""
    value = getattr(ai_service, "reasoning_suppressed", None)
    if isinstance(value, bool):
        return value
    return bool(getattr(ai_service, "disable_thinking", False))


def _effective_model_name(ai_service, model: Optional[str] = None) -> Optional[str]:
    """Modello che risponderà davvero, considerando fonte personale e ChatGPT."""
    chatgpt_model = getattr(ai_service, "chatgpt_model", None)
    if chatgpt_model:
        return chatgpt_model
    personal_target = getattr(ai_service, "personal_target", None)
    if personal_target:
        return personal_target[1]
    return model or (getattr(ai_service, "config", {}) or {}).get("model_name")


def _reasoning_disabled_for(ai_service, model: Optional[str] = None,
                            provider: Optional[str] = None) -> bool:
    """True se il turno non deve produrre ragionamento visibile o privato.

    Oltre alla scelta esplicita «Nessuno» (o al preset), vale per i modelli che
    la piattaforma sa essere non-reasoning: chiedere loro un blocco `<think>`
    non avrebbe senso e alimenterebbe il pannello con un canale non richiesto.
    Un modello che impone reasoning non può essere spento: la direttiva «no
    reasoning» non viene applicata e il trasporto usa il livello minimo.
    """
    model_name = _effective_model_name(ai_service, model)
    effective_provider = provider
    if not effective_provider:
        personal = getattr(ai_service, "personal_target", None)
        effective_provider = personal[0] if personal else None
    if not effective_provider:
        effective_provider = (getattr(ai_service, "config", {}) or {}).get("active_provider")
    if getattr(ai_service, "disable_thinking", False):
        if isinstance(model_name, str) and model_name.strip() and is_mandatory_reasoning(model_name, effective_provider):
            return False
        return True
    if not isinstance(model_name, str) or not model_name.strip():
        # Configurazioni incomplete o mock: non forzare la direttiva «no
        # reasoning» su un modello che non sappiamo classificare.
        return False
    return not supports_reasoning(model_name, effective_provider)


def _apply_global_directives(system_prompt: str, language: Optional[str], db=None,
                            platform_full: bool = True, config_overrides=None,
                            reasoning_disabled: Optional[bool] = None) -> str:
    """Applica in un unico blocco le tre direttive globali: lingua, registro e
    thinking. Legge i testi dalle config del DB se presenti; altrimenti usa i
    default hardcoded."""
    if db is None:
        db_local = database.SessionLocal()
        try:
            return _apply_global_directives(
                system_prompt, language, db_local, platform_full=platform_full,
                config_overrides=config_overrides, reasoning_disabled=reasoning_disabled,
            )
        finally:
            db_local.close()

    def _read(key: str, fallback: str) -> str:
        if config_overrides is not None and key in config_overrides:
            return config_overrides[key].strip()
        row = db.query(models.Config).filter(models.Config.key == key).first()
        if row and (row.value or "").strip():
            return row.value.strip()
        return fallback

    conversation_quality_directive = _read("directive_conversation_quality", "")
    context_directive = _read("directive_context", "")
    lang_directive = _read("directive_language", "")
    register_directive = _read("directive_register", "")
    thinking_directive = _read("directive_thinking", "")
    affirmative_directive = _read("directive_affirmative", "")

    mappings = _get_language_mappings(db)

    # Fallback ai default hardcoded per chi non ha ancora salvato nulla
    if not lang_directive:
        if language and language in mappings:
            eng, native = mappings[language]
            lang_directive = (
                f"[LANGUAGE] You MUST write your student-facing response in {eng} ({native}), "
                f"regardless of the language of the instructions or scores above. "
                f"Translate any fixed phrases, headings and labels into {eng} as well. "
                f"Also produce your internal reasoning/thinking in {eng} ({native}). "
                f"Do NOT mix languages in the visible prose. Keep technical block names, JSON keys and identifiers unchanged."
            )
        else:
            lang_directive = ""
    else:
        # Replace placeholders with actual language names
        if language and language in mappings:
            eng, native = mappings[language]
            lang_directive = lang_directive.replace("{lang}", eng).replace("{lang_native}", native)

    if not register_directive:
        register_directive = (
            "[REGISTER] Always address the student informally, using the informal "
            "second-person form of the chosen language (Italian 'tu' not 'Lei', "
            "Spanish 'tú', German and Swedish 'du', French 'tu'). Keep this informal "
            "register consistent across the ENTIRE conversation, including follow-up "
            "answers and summaries. Never switch to the formal form."
        )

    if not thinking_directive:
        thinking_directive = DEFAULT_THINKING_DIRECTIVE

    if not context_directive:
        context_directive = prompt_config.DEFAULT_CONTEXT_DIRECTIVE

    if not conversation_quality_directive:
        conversation_quality_directive = (
            "[ORIENTATION] Begin with the specific observation, issue or decision that advances the "
            "conversation. Never open with ritual acknowledgements such as 'I understand', 'you are "
            "right', 'of course', or equivalents. Restate the student's words only to resolve "
            "ambiguity or verify a working hypothesis. Make the orienting move explicit: clarify the "
            "situation, a relevant criterion, realistic alternatives and consequences, or one concrete "
            "next action."
            ' Close on the substance, not on the student: do not praise, reassure or pass judgement on how the student is doing, and never end with an encouraging remark about their effort or progress; an invitation to start or continue a step is not such a remark. If the student voices distress, answer it directly instead of softening it: acknowledge and name it; this does not by itself allow practical advice where the step forbids it.'
        )

    from .prompt_contract import platform_context
    parts = [system_prompt]
    if conversation_quality_directive and "[ORIENTATION]" not in system_prompt and conversation_quality_directive.strip() not in system_prompt:
        parts.append("\n\n" + conversation_quality_directive)
    if context_directive and "[CONTEXT]" not in system_prompt and context_directive.strip() not in system_prompt:
        parts.append("\n\n" + context_directive)
    if lang_directive and "[LANGUAGE]" not in system_prompt and lang_directive.strip() not in system_prompt:
        parts.append("\n\n" + lang_directive)
    if register_directive and "[REGISTER]" not in system_prompt and register_directive.strip() not in system_prompt:
        parts.append("\n\n" + register_directive)
    if affirmative_directive and affirmative_directive.strip() not in system_prompt:
        parts.append("\n\n" + affirmative_directive)
    plat_ctx = platform_context(db, full=platform_full)
    # Match the block header only: intro prompts mention "[PLATFORM CAPABILITIES]"
    # mid-sentence to point at the block, which must still be appended.
    if plat_ctx and not re.search(r"^\[PLATFORM CAPABILITIES\]", system_prompt, re.MULTILINE):
        parts.append("\n\n" + plat_ctx)
    return _apply_reasoning_directive(
        "".join(parts),
        disabled=bool(reasoning_disabled),
        thinking_directive=thinking_directive,
        no_reasoning_directive=DEFAULT_NO_REASONING_DIRECTIVE,
    )


def _apply_language_directive(system_prompt: str, language: Optional[str], db=None) -> str:
    """Aggiunge in coda al system prompt l'istruzione di rispondere nella lingua scelta.
    Per ogni lingua supportata viene aggiunta la direttiva [LANGUAGE] che forza
    l'intera risposta in quella lingua, a prescindere dalla lingua delle istruzioni."""
    mappings = _get_language_mappings(db)
    if not language or language not in mappings:
        return system_prompt
    eng, native = mappings[language]
    return (
        f"{system_prompt}\n\n"
        f"[LANGUAGE] You MUST write your student-facing response in {eng} ({native}), "
        f"regardless of the language of the instructions or scores above. "
        f"Translate any fixed phrases, headings and labels into {eng} as well. "
        f"Also produce your internal reasoning/thinking in {eng} ({native}). "
        f"Do NOT mix languages in the visible prose. Keep technical block names, JSON keys and identifiers unchanged."
    )


def _apply_register_directive(system_prompt: str, language: Optional[str]) -> str:
    """Forza un registro informale e coerente (dare del 'tu') in tutta la chat,
    a prescindere da quale prompt di step/follow-up è attivo. Risolve la deriva
    tu→lei tra l'analisi (che dà del tu) e le domande di approfondimento o i
    riassunti (i cui prompt spesso non specificano il registro)."""
    return (
        f"{system_prompt}\n\n"
        "[REGISTER] Always address the student informally, using the informal "
        "second-person form of the chosen language (Italian 'tu' not 'Lei', "
        "Spanish 'tú', German and Swedish 'du', French 'tu'). Keep this informal "
        "register consistent across the ENTIRE conversation, including follow-up "
        "answers and summaries. Never switch to the formal form."
    )


def _apply_thinking_directive(system_prompt: str, language: Optional[str] = None) -> str:
    """Confina il ragionamento del modello in un unico blocco `<think>…</think>`.

    Il "pensiero" ha valore didattico (mostrare COME ragiona l'LLM) ma deve restare
    separato dalla risposta: il frontend lo rende in un riquadro «sto pensando».
    Per i modelli con thinking nativo (Ollama `think`) il blocco arriva sul canale
    dedicato; per i modelli che lo inlineano, i tag `<think>` consentono comunque a
    `split_thinking`/`ThinkStreamSplitter` di estrarlo e ripulire il testo visibile.
    Vale per qualunque modello, indipendentemente dal supporto nativo."""
    return f"{system_prompt}\n\n{DEFAULT_THINKING_DIRECTIVE}"


# --- Separazione del ragionamento dal testo visibile (canale «sto pensando») ---
# Blocchi di pensiero tollerati: <think>, <thinking>, <sto_pensando>, <reasoning> (case-insensitive).
_THINK_BLOCK_RE = re.compile(
    r"<\s*(think|thinking|sto_pensando|analysis|reasoning)\s*>(.*?)</\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_THINK_OPEN_RE = re.compile(
    r"<\s*(?:think|thinking|sto_pensando|analysis|reasoning)\s*>(.*)$",
    re.IGNORECASE | re.DOTALL,
)
# Una chiusura senza apertura. I blocchi accoppiati sono gia' stati tolti quando
# questa entra in gioco, e lo stream splitter non e' mai entrato in modalita'
# reasoning perche' nessun tag l'ha aperta: un `</think>` ancora presente qui e'
# orfano per costruzione, e cio' che lo precede era il ragionamento del modello.
_THINK_CLOSE_ORPHAN_RE = re.compile(
    r"\A(.*?)</\s*(?:think|thinking|sto_pensando|analysis|reasoning)\s*>",
    re.IGNORECASE | re.DOTALL,
)
# Delimitatori non XML: [THINK]…[/THINK] (Magistral), ◁think▷…◁/think▷ (Kimi).
# Vengono riscritti come <think> prima dell'estrazione.
_ALT_THINK_TAG_RE = re.compile(r"\[(/?)think\]|◁(/?)think▷", re.IGNORECASE)
_THINK_TAG_ANY_RE = re.compile(
    r"</?\s*(?:think|thinking|sto_pensando|analysis|reasoning)\b[^>]*>",
    re.IGNORECASE,
)

# Some models repeat their reasoning in Markdown after the native thinking
# channel. Require a leading reasoning heading AND a separate answer heading:
# ordinary prose mentioning these words must pass through unchanged.
_REASONING_HEADINGS = ("**ragione**", "**ragionamento**", "**reasoning**")
_ANSWER_HEADING_RE = re.compile(
    r"(?:^|\n)[ \t]*\*\*(?:risposta|answer|response)\*\*[ \t]*(?:\\\r?\n|\r?\n)?",
    re.IGNORECASE,
)


def _split_markdown_thinking(text: str, *, final: bool = True) -> tuple[Optional[str], str]:
    leading = text.lstrip()
    heading = next((h for h in _REASONING_HEADINGS if leading.lower().startswith(h)), None)
    if heading:
        body = leading[len(heading):]
        answer = _ANSWER_HEADING_RE.search(body)
        if answer and (final or body[answer.end() - 1] == "\n"):
            return body[:answer.start()].strip(" \t\r\n\\"), body[answer.end():].lstrip()
    return None, text


def split_thinking(text: str) -> tuple[Optional[str], str]:
    """Estrae i blocchi `<think>…</think>` (fallback per i modelli che inlineano il
    ragionamento nel contenuto invece di usare il canale nativo).

    Ritorna `(reasoning|None, visible)`: `reasoning` e' il testo dei blocchi
    concatenato, `visible` e' il testo ripulito. Gestisce anche un `<think>` aperto e
    non chiuso (output troncato): tutto cio' che segue l'apertura diventa reasoning."""
    if not text:
        return None, text or ""
    text = _ALT_THINK_TAG_RE.sub(lambda m: f"<{m.group(1) or m.group(2) or ''}think>", text)
    reasoning_parts: list[str] = []

    def _collect(match: re.Match) -> str:
        reasoning_parts.append((match.group(2) or "").strip())
        return ""

    visible = _THINK_BLOCK_RE.sub(_collect, text)
    open_match = _THINK_OPEN_RE.search(visible)
    if open_match:
        reasoning_parts.append((open_match.group(1) or "").strip())
        visible = visible[: open_match.start()]
    orphan = _THINK_CLOSE_ORPHAN_RE.match(visible)
    if orphan:
        reasoning_parts.append((orphan.group(1) or "").strip())
        visible = visible[orphan.end():]
    visible = re.sub(r"\n{3,}", "\n\n", visible).strip()
    markdown_reasoning, visible = _split_markdown_thinking(visible)
    if markdown_reasoning:
        reasoning_parts.append(markdown_reasoning)
    reasoning = "\n\n".join(part for part in reasoning_parts if part).strip() or None
    return reasoning, visible


def strip_thinking(text: str) -> str:
    """Rimuove qualsiasi tag <think>...</think>, <thinking>...</thinking>, <sto_pensando>...</sto_pensando>,
    inclusi blocchi aperti non chiusi o tag orfani residui."""
    if not text:
        return ""
    _, visible = split_thinking(text)
    visible = _THINK_TAG_ANY_RE.sub("", visible)
    return re.sub(r"\n{3,}", "\n\n", visible).strip()


def reflective_empty_fallback(step_label: Optional[str] = None, language: Optional[str] = "it", is_entry: bool = False, *, hold_step: bool = False) -> str:
    """Restituisce una risposta di fallback gentile, contestualizzata e riflessiva
    quando il modello restituisce una risposta vuota o solo reasoning."""
    lang = (language or "it").strip().lower()
    if lang not in {"it", "en", "es", "fr", "de", "sv"}:
        lang = "it"
    if hold_step:
        return {
            "it": "Restiamo qui.",
            "en": "We can stay here.",
            "es": "Nos quedamos aquí.",
            "fr": "Nous restons ici.",
            "de": "Wir bleiben hier.",
            "sv": "Vi stannar här.",
        }[lang]

    raw_step = (step_label or "").strip()
    # Nel testo il passo si nomina senza numero d'ordine e senza il punto finale
    # di un'etichetta abbreviata («3. Elaborazione e Org.» dava «… Org..»).
    from .guided_step_label_i18n import strip_step_ordinal
    cleaned_step = strip_step_ordinal(raw_step).rstrip(" .:;") if raw_step else ""
    if cleaned_step:
        if is_entry:
            if "patto" in cleaned_step.lower() or raw_step.startswith("0."):
                intro_templates = {
                    "it": f"Benvenuto/a. Siamo al passaggio iniziale su {cleaned_step}. In questo percorso leggeremo ed esploreremo insieme i risultati del tuo profilo: possiamo partire?",
                    "en": f"Welcome. We are at the initial step on {cleaned_step}. In this session we will explore your profile results together: ready to start?",
                    "es": f"Bienvenido/a. Nos encontramos en el paso inicial sobre {cleaned_step}. En este recorrido exploraremos juntos los resultados de tu perfil: ¿podemos comenzar?",
                    "fr": f"Bienvenue. Nous en sommes à l'étape initiale sur {cleaned_step}. Dans ce parcours, nous explorerons ensemble les résultats de votre profil : pouvons-nous commencer ?",
                    "de": f"Willkommen. Wir sind beim einleitenden Schritt zu {cleaned_step}. In diesem Prozess schauen wir uns deine Profilergebnisse gemeinsam an: Wollen wir beginnen?",
                    "sv": f"Välkommen. Vi är vid det inledande steget om {cleaned_step}. I den här sessionen utforskar vi dina profilresultat tillsammans: kan vi börja?",
                }
                return intro_templates.get(lang, intro_templates["it"])

            entry_templates = {
                "it": f"Siamo al passaggio su {cleaned_step}. Possiamo iniziare osservando come vivi questo aspetto nella tua esperienza: c'è un punto o una situazione da cui vorresti partire?",
                "en": f"We are now focusing on {cleaned_step}. We can begin by looking at how this aspect appears in your experience: is there a specific situation you would like to start from?",
                "es": f"Nos encontramos en el paso sobre {cleaned_step}. Podemos empezar observando cómo experimentas este aspecto: ¿hay alguna situación desde la que te gustaría partir?",
                "fr": f"Nous en sommes à l'étape sur {cleaned_step}. Nous pouvons commencer par observer comment vous vivez cet aspect : y a-t-il une situation par laquelle vous aimeriez commencer ?",
                "de": f"Wir sind beim Schritt zu {cleaned_step}. Wir können uns ansehen, wie sich dieser Aspekt in deiner Erfahrung zeigt: Gibt es eine Situation, von der du ausgehen möchtest?",
                "sv": f"Vi befinner oss vid steget om {cleaned_step}. Vi kan börja med att titta på hur detta visar sig i din erfarenhet: finns det en situation du vill utgå ifrån?",
            }
            return entry_templates.get(lang, entry_templates["it"])

        templates = {
            "it": f"Prenditi un momento: siamo al passaggio su {cleaned_step}. Su quale aspetto vorresti soffermarti o da dove preferisci riprendere la riflessione?",
            "en": f"Take a moment: we are currently focusing on {cleaned_step}. Which aspect would you like to reflect on or where would you like to resume?",
            "es": f"Tómate un momento: nos encontramos en el paso sobre {cleaned_step}. ¿Sobre qué aspecto te gustaría reflexionar o por dónde prefieres retomar?",
            "fr": f"Prenez un moment : nous en sommes à l'étape sur {cleaned_step}. Sur quel aspect aimeriez-vous réfléchir ou par où préférez-vous reprendre ?",
            "de": f"Nimm dir einen Moment Zeit: Wir sind beim Schritt zu {cleaned_step}. Über welchen Aspekt möchtest du nachdenken oder wo möchtest du wieder ansetzen?",
            "sv": f"Ta en stund: vi befinner oss vid steget om {cleaned_step}. Vilken aspekt skulle du vilja reflektera kring eller var vill du återuppta tanken?",
        }
        return templates.get(lang, templates["it"])

    general_templates = {
        "it": "Prenditi un momento per riflettere. Quando vuoi, dimmi pure su quale aspetto vorresti soffermarti o da dove preferisci riprendere.",
        "en": "Take a moment to reflect. Whenever you're ready, tell me what you'd like to focus on or where you'd like to resume.",
        "es": "Tómate un momento para reflexionar. Quando quieras, cuéntame en qué aspecto te gustaría centrarte o por dónde prefieres retomar.",
        "fr": "Prenez un moment pour réfléchir. Quand vous le souhaitez, dites-moi sur quel point vous aimeriez vous concentrer ou par où reprendre.",
        "de": "Nimm dir einen Moment Zeit zum Nachdenken. Sag mir gerne, worauf du dich konzentrieren möchtest oder wo wir wieder ansetzen sollen.",
        "sv": "Ta en stund att reflektera. Berätta gärna när du vill vad du vill fokusera på eller var du vill återuppta samtalet.",
    }
    return general_templates.get(lang, general_templates["it"])


def is_empty_response_error(exc: Exception) -> bool:
    """Verifica se l'eccezione indica che il modello ha terminato senza contenuto o con risposta vuota."""
    msg = str(exc).lower()
    empty_phrases = (
        "senza contenuto",
        "risposta vuota",
        "nessun modello configurato ha completato la risposta",
        "no continuation",
        "senza contenuto visibile",
        "empty response",
    )
    return any(p in msg for p in empty_phrases)


class ThinkStreamSplitter:
    """Separa in streaming i blocchi `<think>…</think>` dal contenuto visibile.

    Robusto ai tag spezzati tra chunk: trattiene in coda solo i caratteri che
    potrebbero essere l'inizio di un tag. `feed(delta)` e `flush()` ritornano una
    lista di dict `{"type": "reasoning"|"content", "text": ...}`."""

    _OPEN = ("<think>", "<thinking>", "<sto_pensando>", "<analysis>", "<reasoning>", "[think]", "◁think▷")
    _CLOSE = ("</think>", "</thinking>", "</sto_pensando>", "</analysis>", "</reasoning>", "[/think]", "◁/think▷")

    def __init__(self) -> None:
        self._buf = ""
        self._in_think = False
        self._markdown_buf = ""
        self._markdown_done = False

    def _emit(self, text: str) -> Optional[dict]:
        if not text:
            return None
        return {"type": "reasoning" if self._in_think else "content", "text": text}

    def _partial_tail_len(self, tags: tuple[str, ...]) -> int:
        low = self._buf.lower()
        best = 0
        for tag in tags:
            limit = min(len(low), len(tag) - 1)
            for k in range(limit, 0, -1):
                if low[-k:] == tag[:k]:
                    best = max(best, k)
                    break
        return best

    def _feed_tags(self, delta: str) -> list[dict]:
        out: list[dict] = []
        self._buf += delta or ""
        while True:
            tags = self._CLOSE if self._in_think else self._OPEN
            low = self._buf.lower()
            idx, taglen = -1, 0
            for tag in tags:
                pos = low.find(tag)
                if pos != -1 and (idx == -1 or pos < idx):
                    idx, taglen = pos, len(tag)
            if idx == -1:
                break
            chunk = self._emit(self._buf[:idx])
            if chunk:
                out.append(chunk)
            self._buf = self._buf[idx + taglen:]
            self._in_think = not self._in_think
        tags = self._CLOSE if self._in_think else self._OPEN
        tail = self._partial_tail_len(tags)
        if tail < len(self._buf):
            safe = self._buf[: len(self._buf) - tail]
            chunk = self._emit(safe)
            if chunk:
                out.append(chunk)
            self._buf = self._buf[len(safe):]
        return out

    def _filter_markdown(self, items: list[dict]) -> list[dict]:
        out = []
        for item in items:
            if item["type"] != "content" or self._markdown_done:
                out.append(item)
                continue
            self._markdown_buf += item["text"]
            leading = self._markdown_buf.lstrip().lower()
            if any(h.startswith(leading) or leading.startswith(h) for h in _REASONING_HEADINGS):
                reasoning, visible = _split_markdown_thinking(self._markdown_buf, final=False)
                if reasoning is None:
                    # Do not flash a possible reasoning preamble into the chat.
                    continue
                out.append({"type": "reasoning", "text": reasoning})
            else:
                visible = self._markdown_buf
            if visible:
                out.append({"type": "content", "text": visible})
            self._markdown_buf = ""
            self._markdown_done = True
        return out

    def feed(self, delta: str) -> list[dict]:
        return self._filter_markdown(self._feed_tags(delta))

    def flush(self) -> list[dict]:
        chunk = self._emit(self._buf)
        self._buf = ""
        out = self._filter_markdown([chunk] if chunk else [])
        if self._markdown_buf:
            # Without a paired answer heading, preserve legitimate Markdown.
            reasoning, visible = _split_markdown_thinking(self._markdown_buf)
            if reasoning is not None:
                out.append({"type": "reasoning", "text": reasoning})
            if visible:
                out.append({"type": "content", "text": visible})
            self._markdown_buf = ""
        return out


# Etichetta del blocco punteggi di riferimento, per lingua dello studente.
_SCORES_REFERENCE_LABELS = {
    "it": "PROFILO DELLO STUDENTE (punteggi di riferimento, validi per tutta la sessione)",
    "en": "STUDENT PROFILE (reference scores, valid for the whole session)",
    "es": "PERFIL DEL ESTUDIANTE (puntuaciones de referencia, válidas durante toda la sesión)",
    "fr": "PROFIL DE L'ÉTUDIANT (scores de référence, valables pendant toute la session)",
    "de": "PROFIL DES STUDIERENDEN (Referenzwerte, für die gesamte Sitzung gültig)",
    "sv": "STUDENTENS PROFIL (referenspoäng, giltiga under hela sessionen)",
}


_FACTOR_SCOPE_PREFIX_LABELS = {
    "it": "Fattori trattati",
    "en": "Factors discussed",
    "es": "Factores tratados",
    "fr": "Facteurs traités",
    "de": "Behandelte Faktoren",
    "sv": "Behandlade faktorer",
}


def _apply_scores_reference(system_prompt: str, scores: str, language: Optional[str]) -> str:
    """Pinna i punteggi del profilo nel system prompt come riferimento permanente.

    Garantisce che il modello abbia SEMPRE i punteggi presenti, anche nei turni
    di follow-up discorsivo (dove il frontend non rimanda `scores_context`),
    senza però indurlo a ri-emettere l'intera tabella a ogni messaggio."""
    scores = (scores or "").strip()
    if not scores:
        return system_prompt
    label = _SCORES_REFERENCE_LABELS.get(language or "it", _SCORES_REFERENCE_LABELS["it"])
    return (
        f"{system_prompt}\n\n"
        f"[STUDENT PROFILE] {label}:\n{scores}\n"
        "Keep these scores in mind throughout the whole conversation and refer to "
        "them when relevant. Do NOT re-list the full table unless the student "
        "explicitly asks again for the complete overview."
    )


# Codici fattore (QSA/QSAr C1, A7, C1r; ZTPI T1-T5) e range tipo "C1-C7".
_FACTOR_CODE_RE = re.compile(r"\b([CA]\d{1,2}r?|T[1-5])\b", re.IGNORECASE)
_FACTOR_RANGE_RE = re.compile(r"\b([CA])(\d)\s*[-–]\s*[CA]?(\d)\b", re.IGNORECASE)


def _extract_factor_codes(text: str) -> set[str]:
    """Codici fattore citati in un testo, con espansione dei range (es. C1-C7)."""
    codes = {m.group(1).upper() for m in _FACTOR_CODE_RE.finditer(text)}
    for m in _FACTOR_RANGE_RE.finditer(text):
        letter, a, b = m.group(1).upper(), int(m.group(2)), int(m.group(3))
        for n in range(min(a, b), max(a, b) + 1):
            codes.add(f"{letter}{n}")
    return codes


def _phase_factor_codes(db, phase: Optional[str]) -> set[str]:
    """Codici fattore della sezione corrente, ricavati dal prompt dello step guidato.
    Espande i range (es. C1-C7). Set vuoto se sconosciuto → nessuno scoping (fallback)."""
    if not phase:
        return set()
    step = db.query(models.GuidedStep).filter(models.GuidedStep.id == phase).first()
    if not step or not step.prompt:
        return set()
    if step.questionnaire_type == 'QPCC':
        from .qpcc import CODES, STEP_CODES
        return set(STEP_CODES.get(phase, CODES))
    return _extract_factor_codes(step.prompt)


# Descrizioni del percorso essenziale per strumento: sostituiscono il contesto
# di navigazione quando la richiesta arriva con guided_path="essential".
_ESSENTIAL_PATH_DESCRIPTIONS = {
    "QSA": "Essential QSA path: choose a focus, give one example, agree or adapt one action, receive a summary. Three short stages, not a fixed number of replies; depth is optional and requires a choice.",
    "OBIETTIVO_STUDIO": "Essential learning-objective path in three short stages: focus on ONE precise thing with an early editable draft, complete only what the objective still lacks (observable verb, content, plausible proof), agree the first steps with one if-then plan and a proof; then the objective restated in its complete well-written form (who + observable verb + what + condition + criterion). A stage closes when its result is agreed or the person chooses to move on, not after a fixed number of replies; further discussion is optional.",
    "OBIETTIVO_DOCENZA": "Essential didactic-objective path in three short stages: focus on ONE precise result for the class with an early editable draft, complete only what the objective still lacks (audience, observable verb, content, plausible proof), align one or two activities and the assessment; then the objective in its complete ABCD form (audience + observable verb + what + lesson condition + criterion tied to the assessment). A stage closes when its result is agreed or the teacher chooses to move on, not after a fixed number of replies; further discussion is optional.",
}


def _free_order_stage_lines(steps, progress: "stage_layout.StageProgress", language: str) -> list[str]:
    """Blocco [STAGES] per una tappa libera: coperte, mancanti, poi la sintesi (F5).

    Le tappe si nominano con l'etichetta nella lingua della risposta, senza id:
    il modello non deve leggere ne' anticipare il contenuto delle tappe aperte.
    """
    by_id = {step.id: step for step in steps}

    def labels(step_ids: list[str]) -> str:
        names = [resolve_step_label(by_id[step_id], language or "it")
                 for step_id in step_ids if step_id in by_id]
        return ", ".join(names) if names else "none"

    synthesis = next((step for step in steps if stage_layout.stage_kind(step) == "closing"), None)
    after = resolve_step_label(synthesis, language or "it") if synthesis else "the synthesis"
    return [
        f"[STAGES] Free-order block. Covered: {labels(progress.covered)}. "
        f"Still open: {labels(progress.missing)}. After them: {after}.",
        "The student chooses the next stage in the interface. When this stage has given enough, "
        "give back in one or two sentences what emerged, then say in one sentence that the student "
        "can choose among the still-open stages, naming them without analysing their scores, and put "
        "[[AVANZA_STEP]] on its own last line. Do not propose a stage yourself and do not open one.",
        "Do not reveal or analyse the content or the scores of a stage before it starts.",
    ]


def _guided_path_context(db, questionnaire_type: str, current_step_id: str | None, language: str,
                         full: bool = False, progress: "stage_layout.StageProgress | None" = None) -> str:
    """Navigazione del percorso guidato.

    Di default solo la posizione (corrente, prossimo, quanti step) piu' le regole
    di avanzamento: l'elenco completo occupava 1.2k char a ogni turno per servire
    una domanda sul percorso che arriva raramente. `full=True` lo rimette, e lo
    chiede chi sa che quel turno parla del percorso (step di intro, fase fuori
    dagli step, domanda sulla piattaforma).

    Con `progress` valorizzato (chiave `stage_choice` accesa) e la tappa corrente
    nel blocco libero, «Next guided step» lascia il posto al blocco [STAGES]:
    lo studente sceglie la tappa successiva nell'interfaccia (F5).
    """
    qtype = (questionnaire_type or "").strip()
    if not qtype or qtype == IDEA_INSTRUMENT:
        return ""
    steps = (
        db.query(models.GuidedStep)
        .filter(models.GuidedStep.questionnaire_type == qtype)
        .order_by(models.GuidedStep.sort_order.asc(), models.GuidedStep.id.asc())
        .all()
    )
    steps = active_guided_steps(db, steps)
    if not steps:
        return ""

    current_index = next((i for i, step in enumerate(steps) if step.id == current_step_id), None)
    free_stage = (
        progress is not None
        and current_index is not None
        and stage_layout.stage_kind(steps[current_index]) == "free"
    )
    # Fuori dagli step configurati (domande di riflessione, conclusione) la
    # posizione non basta a orientarsi: li' l'elenco serve davvero.
    full = full or current_index is None
    next_step_id = (
        steps[current_index + 1].id
        if current_index is not None and not free_stage and current_index + 1 < len(steps)
        else None
    )
    lines = [
        "Guided path for this questionnaire. Use it only for navigation and orientation; "
        "do not analyse later-step content before the matching step starts.",
    ]
    if full:
        for step in steps:
            marker = ""
            if step.id == current_step_id:
                marker = " (current)"
            elif step.id == next_step_id:
                marker = " (next)"
            label = resolve_step_label(step, language or "it")
            lines.append(f"- sort_order {step.sort_order}: {label} [id: {step.id}]{marker}")

    if current_index is not None:
        current = steps[current_index]
        position = f"Step {current_index + 1} of {len(steps)}. " if not full else ""
        lines.append(f"{position}Current guided step: {resolve_step_label(current, language or 'it')} [id: {current.id}].")
        if free_stage:
            pass
        elif current_index + 1 < len(steps):
            next_step = steps[current_index + 1]
            lines.append(f"Next guided step: {resolve_step_label(next_step, language or 'it')} [id: {next_step.id}].")
        elif is_goal_instrument(qtype):
            lines.append("This is the last step: the path ends here with the final objective and the choice to save it.")
        else:
            lines.append("This is the last configured analysis step; after it the UI moves to reflection questions and conclusion.")
    else:
        lines.append("The current phase is outside the configured analysis steps, such as reflection questions or conclusion.")

    if free_stage:
        lines.extend(_free_order_stage_lines(steps, progress, language))
        return "\n".join(lines)

    lines.append(
        "If the student asks to continue, go to the next step, move forward, or says they are ready "
        "for the next step, reply with exactly [[AVANZA_STEP]] so the interface can advance "
        "without asking again. The next step opening supplies the visible orientation. "
        "Do not explain the marker. "
        "Emit no advance marker while awaiting a depth choice or continuing the chosen exploration, "
        "unless the student explicitly asks to move on: that request is their choice. "
        "Opening agreement and final-step rules still apply."
    )
    lines.append(
        "If the student asks what comes next, answer briefly with the next step label. "
        "Do not reveal or analyse later-step scores before that step starts."
    )
    return "\n".join(lines)


def _scope_scores_to_codes(scores: str, codes: set[str]) -> str:
    """Tiene l'header e solo le righe '- <codice> (...)' i cui codici sono nella sezione.
    `codes` vuoto → ritorna i punteggi intatti (fallback: profilo intero)."""
    if not scores or not codes:
        return scores
    out = []
    for line in scores.splitlines():
        m = re.match(r"\s*-\s*([CAVM]\d{1,2}r?|T[1-5])\b", line, re.IGNORECASE)
        if m:
            if m.group(1).upper() in codes:
                out.append(line)
        else:
            out.append(line)  # header e righe non-fattore restano
    return "\n".join(out)


_QSA_SCORE_RE = re.compile(r"\b([CA]\d{1,2}r?)\b[^\n\r0-9]{0,80}?([1-9])\s*/\s*9\b", re.IGNORECASE)


def _is_qsa(questionnaire_type: Optional[str]) -> bool:
    return (questionnaire_type or "").upper() == "QSA"


def _is_strategy_questionnaire(questionnaire_type: Optional[str]) -> bool:
    return (questionnaire_type or "").upper() in {"QSA", "QSAR"}


def is_guided_chat(questionnaire_type: Optional[str] = None, step_id: Optional[str] = None) -> bool:
    """True for structured questionnaire chats and guided paths."""
    q = (questionnaire_type or "").strip().upper()
    return bool(step_id or (q and q not in {"", "FREE", "GENERIC"}))


def _is_intro_step_mode(system_prompt_mode: Optional[str]) -> bool:
    """True for guided welcome/intro steps.

    Intro turns should stay lightweight: no score table, no factor directives,
    no RAG/strategy context. The counselor persona already supplies identity
    and style; the intro prompt only describes the current turn.
    """
    return (system_prompt_mode or "").strip().lower() == "intro"


def _should_include_step_analysis_context(system_prompt_mode: Optional[str]) -> bool:
    """Whether this guided step should receive analysis-only context."""
    return not _is_intro_step_mode(system_prompt_mode)


# ponytail: advice-gated modes listed once; add here if a new second-level mode appears
_ADVICE_PROMPT_MODES = {
    "generic", "qsar-generic", STRATEGIES_STEP_MODE,
    # Chat libera (#754): stesso catalogo della chat generica, ma una
    # strategia arriva solo se lo studente la chiede (chat_preparation).
    FREE_CHAT_MODE,
    # Sintesi dei percorsi senza passo «Strategie e consigli»: lo step chiede
    # un piano pratico, quindi deve poter attingere al catalogo certificato
    # invece di far improvvisare il modello.
    "savickas-summary", "obiettivo-summary",
}

# Passi dei percorsi a fattori che hanno il passo «Strategie e consigli» (#749):
# analizzano soltanto, anche quando lo studente chiede una strategia. La
# richiesta viene rimandata al passo che le da'.
_ANALYSIS_ONLY_MODES = {
    "factor", "factor-qa", "second-level",
    "qsar-factor", "qsar-factor-qa", "qsar-second-level",
    "ztpi-factor", "ztpi-btp",
    "qpcs-factor", "qpcs-analysis", "qpcs-summary",
    "qpcc-factor", "qpcc-interview", "qpcc-summary",
    "qap-factor", "qap-interview", "qap-summary",
}

# «Cosa non ha funzionato» dell'Evento significativo: i consigli spettano a «La
# prossima volta»; una richiesta esplicita viene rimandata a quel passo.
_NO_NEW_ADVICE_STEP_IDS = {"sl-synthesis", "qsar-synthesis", "questions", "evstudio-criticita", "evprof-criticita"}
QUESTIONS_STEP_ID = "questions"

# Candidati certificati per turno nel passo «Strategie e consigli» e nelle
# richieste esplicite della fase domande: nessun limite di una per risposta,
# solo un tetto al materiale recuperato (decisione 2.4).
STRATEGIES_CANDIDATE_LIMIT = 6

_ADVICE_DISTRIBUTION_DIRECTIVE = (
    "\n\n[ADVICE DISTRIBUTION] Offer practical strategies only for meaningful improvement "
    "targets in the current score profile, with no fixed number per reply: one concrete action "
    "for each factor that deserves work, treated together. Do not split one action into "
    "multiple habits, alternatives or extra tips. Further options arrive when the student asks."
)

_FOLLOW_UP_ADVICE_DIRECTIVE = (
    "\n\n[FOLLOW-UP ADVICE] Clarify or deepen only practical recommendations already "
    "discussed in this conversation. Do not introduce a new strategy, action, habit, "
    "alternative, or extra tip in this follow-up."
)


def _step_allows_practical_advice(step_mode: Optional[str], step_id: Optional[str] = None) -> bool:
    """Whether the current step is allowed to emit a practical plan.

    `factor`/`qsar-factor` are interpretive-only by design: the prompt SECTION
    already defers advice. `sl-*`, `generic` and the in-step follow-up (`*-qa`)
    produce the practical plan.
    """
    if (step_id or "").strip().lower() in _NO_NEW_ADVICE_STEP_IDS:
        return False
    mode = (step_mode or "").strip().lower()
    return mode in _ADVICE_PROMPT_MODES and mode not in _ANALYSIS_ONLY_MODES


def is_analysis_only_mode(step_mode: Optional[str]) -> bool:
    """Passo di un percorso con «Strategie e consigli»: rimanda le richieste."""
    return (step_mode or "").strip().lower() in _ANALYSIS_ONLY_MODES


def _apply_advice_distribution_directive(system_prompt: str) -> str:
    if "[ADVICE DISTRIBUTION]" in system_prompt:
        return system_prompt
    return system_prompt.rstrip() + _ADVICE_DISTRIBUTION_DIRECTIVE


def _apply_follow_up_advice_directive(system_prompt: str) -> str:
    if "[FOLLOW-UP ADVICE]" in system_prompt:
        return system_prompt
    return system_prompt.rstrip() + _FOLLOW_UP_ADVICE_DIRECTIVE


def apply_advice_retrieval_policy(
    component_flags: dict,
    step_mode: Optional[str],
    step_id: Optional[str] = None,
    advice_requested: bool = False,
) -> dict:
    """Disabilita le fonti operative quando lo step non deve introdurre consigli."""
    flags = dict(component_flags)
    if _default_certified_strategy_limit(step_mode, step_id, advice_requested) == 0:
        flags["approved_strategies"] = False
        flags["certified_strategies"] = False
    return flags


def _qsa_factor_names(language: Optional[str], questionnaire_type: str = "QSA") -> dict[str, str]:
    dictionary = _QSAR_FACTOR_NAMES if (questionnaire_type or "").upper() == "QSAR" else _QSA_FACTOR_NAMES
    return dictionary.get(language or "it", dictionary["it"])


def step_has_improvement_target(
    scores_context: str,
    questionnaire_type: str,
    language: Optional[str],
    allowed_codes: set[str],
) -> bool:
    if not _is_strategy_questionnaire(questionnaire_type):
        return True
    profile = _qsa_step_score_profile(scores_context, questionnaire_type, language, allowed_codes)
    return any(item["band"] == "growth" for item in profile)


def _qsa_factor_items(
    language: Optional[str],
    questionnaire_type: str = "QSA",
    allowed_codes: Optional[set[str]] = None,
) -> list[tuple[str, str]]:
    names = _qsa_factor_names(language, questionnaire_type)
    if not allowed_codes:
        return list(names.items())
    allowed = {code.upper() for code in allowed_codes}
    scoped = [(code, name) for code, name in names.items() if code.upper() in allowed]
    return scoped or list(names.items())


# Etichette di interpretazione QSA per lingua. Servono nel system prompt: il
# modello le copia testualmente nella colonna "Interpretazione" della tabella,
# quindi devono essere già nella lingua dello studente (altrimenti escono in
# inglese, es. "Area for growth", anche in una sessione italiana).
_QSA_ASSESSMENT_LABELS: dict[str, dict[str, str]] = {
    "en": {"growth": "Area for growth", "adequate": "Adequate", "strength": "Strength", "normal": "Normal"},
    "it": {"growth": "Area di crescita", "adequate": "Adeguato", "strength": "Forza", "normal": "Normale"},
    "es": {"growth": "Área de mejora", "adequate": "Adecuado", "strength": "Fortaleza", "normal": "Normal"},
    "fr": {"growth": "Axe de progression", "adequate": "Adéquat", "strength": "Force", "normal": "Normal"},
    "de": {"growth": "Wachstumsbereich", "adequate": "Angemessen", "strength": "Stärke", "normal": "Normal"},
    "sv": {"growth": "Utvecklingsområde", "adequate": "Tillräcklig", "strength": "Styrka", "normal": "Normal"},
}


def _qsa_assessment_labels(language: Optional[str]) -> dict[str, str]:
    return _QSA_ASSESSMENT_LABELS.get(language or "it", _QSA_ASSESSMENT_LABELS["it"])


def _qsa_band_for_score(code: str, score: int, questionnaire_type: str = "QSA") -> str:
    inverted_codes = _QSAR_INVERTED_CODES if (questionnaire_type or "").upper() == "QSAR" else _QSA_INVERTED_CODES
    if code.upper() in {item.upper() for item in inverted_codes}:
        if score <= 3:
            return "strength"
        if score <= 6:
            return "normal"
        return "growth"
    if score <= 3:
        return "growth"
    if score <= 6:
        return "adequate"
    return "strength"


def _qsa_step_score_profile(
    scores_context: str,
    questionnaire_type: str,
    language: Optional[str],
    allowed_codes: set[str],
) -> list[dict[str, str]]:
    if not scores_context or not allowed_codes or not _is_strategy_questionnaire(questionnaire_type):
        return []
    labels = _qsa_assessment_labels(language)
    names = _qsa_factor_names(language, questionnaire_type)
    rows = []
    for code, raw_score in _QSA_SCORE_RE.findall(scores_context):
        code_key = next((known for known in names if known.upper() == code.upper()), code.upper())
        if code_key.upper() not in {item.upper() for item in allowed_codes} or code_key not in names:
            continue
        score = int(raw_score)
        band = _qsa_band_for_score(code_key, score, questionnaire_type)
        rows.append({
            "code": code_key,
            "name": names[code_key],
            "score": str(score),
            "band": band,
            "label": labels[band],
        })
    rows.sort(key=lambda item: item["code"])
    return rows


def _localize_assessment_labels(text: str, language: Optional[str]) -> str:
    """Rete di sicurezza: se il modello scrive comunque 'Area for growth/improvement'
    in inglese (frase distintiva, non confondibile con prosa), la riporta nella
    lingua dello studente. 'Strength'/'Normal' NON vengono toccati per non
    corrompere il testo libero."""
    if not text or not language or language == "en":
        return text
    growth = _qsa_assessment_labels(language)["growth"]
    return re.sub(r"\bareas?\s+for\s+(?:growth|improvement)\b", growth, text, flags=re.IGNORECASE)


def _sanitize_qsa_inverted_wording(text: str, language: Optional[str], questionnaire_type: str = "QSA") -> str:
    """Corregge formulazioni formalmente vere ma pedagogicamente brutte sugli invertiti.

    Esempio: "la mancanza di perseveranza e' una forza" e' tecnicamente una
    lettura di A5 basso, ma suona male allo studente. Meglio esplicitare che e'
    il basso livello del problema a indicare una risorsa.
    """
    if not text or (language or "it") != "it" or not _is_qsa(questionnaire_type):
        return text
    cleaned = text
    cleaned = re.sub(
        r"\b(?:la\s+tua\s+)?mancanza\s+di\s+perseveranza\s+(?:è|e')\s+una\s+forza\b",
        "il basso livello di mancanza di perseveranza indica una buona tenuta",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\bA5\s*\(Mancanza di perseveranza\)\s+(?:è|e')\s+una\s+forza\b",
        "A5 (Mancanza di perseveranza) a basso punteggio indica una buona tenuta",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b(?:la\s+)?mancanza\s+di\s+perseveranza\s+(?:è|e')\s+bassa\b",
        "il basso livello di mancanza di perseveranza indica una buona tenuta",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def _annotate_qsa_factor_codes(
    text: str, language: Optional[str], progressive: bool = False, questionnaire_type: str = "QSA"
) -> str:
    """Impedisce di presentare codici QSA/QSAr privi del relativo nome."""
    if not text:
        return text
    annotated = text
    for code, name in _qsa_factor_names(language, questionnaire_type).items():
        # Canonicalizza anche un nome gia prodotto dal modello.
        annotated = re.sub(rf"\b{code}\b\s*\([^)]*\)", f"{code} ({name})", annotated)
        if progressive:
            # Durante lo stream la parentesi puo essere ancora incompleta:
            # mostriamo subito l'etichetta completa senza esporre una sigla sola.
            annotated = re.sub(rf"\b{code}\b\s*\([^)]*$", f"{code} ({name})", annotated)
        # Codice gia seguito dal proprio nome SENZA parentesi (es. "C1 Strategie
        # elaborative", "A6: Percezione di competenza"): avvolgilo una volta sola,
        # senza ripetere il nome (era la causa di "A6 (...) Percezione di competenza").
        annotated = re.sub(rf"\b{code}\b\s*[:\-–]?\s*{re.escape(name)}", f"{code} ({name})", annotated)
        # Caso in cui il modello stesso ha gia scritto "(name) name": collassa il doppione.
        annotated = re.sub(rf"\({re.escape(name)}\)\s*{re.escape(name)}\b", f"({name})", annotated)
        # Il nome accompagna la PRIMA occorrenza del codice, non tutte. Con la
        # regola letterale un messaggio arrivava a 42 nomi completi, lo stesso
        # codice fino a dodici volte: chi ha letto il nome una volta lo ha
        # imparato, e ripeterlo a ogni riga trasforma la risposta in un modulo.
        if not re.search(rf"\b{code}\b\s*\({re.escape(name)}\)", annotated):
            annotated = re.sub(rf"\b{code}\b(?!\s*\()", f"{code} ({name})", annotated, count=1)
        # Le ripetizioni scritte dal modello stesso si riducono al solo codice
        # dalla seconda occorrenza in poi.
        first = re.search(rf"\b{code}\b\s*\({re.escape(name)}\)", annotated)
        if first:
            annotated = annotated[:first.end()] + re.sub(
                rf"\b{code}\b\s*\({re.escape(name)}\)", code, annotated[first.end():]
            )
        # Se il modello usa solo il nome del fattore senza codice, marca almeno la
        # prima occorrenza. Questo preserva la copertura audit senza trasformare
        # ogni ripetizione del nome in testo pesante.
        if not re.search(rf"\b{code}\b", annotated):
            annotated = re.sub(
                rf"\b{re.escape(name)}\b",
                f"{code} ({name})",
                annotated,
                count=1,
                flags=re.IGNORECASE,
            )
        if not re.search(rf"\b{code}\b", annotated):
            for alias in _QSA_FACTOR_NAME_ALIASES.get(language or "it", {}).get(code, ()):
                updated = re.sub(
                    rf"\b{re.escape(alias)}\b",
                    f"{code} ({name})",
                    annotated,
                    count=1,
                    flags=re.IGNORECASE,
                )
                if updated != annotated:
                    annotated = updated
                    break
    annotated = _localize_assessment_labels(annotated, language)
    return _sanitize_qsa_inverted_wording(annotated, language, questionnaire_type)


def _render_qsa_factor_labels(
    text: str, language: Optional[str], questionnaire_type: str = "QSA"
) -> str:
    """Sostituisce le sigle con il nome del fattore in cio che lo studente legge.

    Il modello continua a scrivere codice e nome — e il prompt, l'audit e i
    check di copertura continuano a contare i codici — ma nella chat "C7" non
    dice niente a chi legge: l'etichetta si', e va usata sempre, non solo alla
    prima menzione.
    """
    return _render_factor_names(text, _qsa_factor_names(language, questionnaire_type))


def render_factor_names(text: str, names: dict[str, str]) -> str:
    """Sigle dei fattori -> nome, per qualunque strumento (QSA, QSAr, QPCS, QPCC, QAP).

    Copre le forme che i modelli scrivono davvero: «C1 (Nome)», «Nome (C1)»,
    «**Nome** (C1)», «(C1)», «C1» da sola. Alla fine collassa «Nome (Nome)»:
    nasceva quando il modello scriveva «Nome (C1)» e l'annotazione aggiungeva il
    nome dentro la parentesi (27% delle risposte nelle chat simulate, 2026-12-06).
    """
    if not text or not names:
        return text
    rendered = text
    # I codici piu' lunghi prima: «AD1» non deve diventare «A…D1».
    for code, name in sorted(names.items(), key=lambda item: -len(item[0])):
        if not name or name == code:
            continue
        c, n = re.escape(code), re.escape(name)
        rendered = re.sub(rf"\b{c}\b\s*\(\s*{n}\s*\)", name, rendered)
        rendered = re.sub(rf"\b{c}\b", name, rendered)
        # «Nome (Nome)», anche con il grassetto o il corsivo del modello attorno al primo.
        rendered = re.sub(rf"((?:\*\*|\*|_)?{n}(?:\*\*|\*|_)?)\s*\(\s*{n}\s*\)", r"\1", rendered, flags=re.IGNORECASE)
    return rendered


_render_factor_names = render_factor_names


def _ensure_required_qsa_factor_codes(
    text: str,
    questionnaire_type: str,
    language: Optional[str],
    required_codes: set[str],
) -> str:
    """Rende espliciti i codici dello step se il modello usa solo parafrasi.

    Non aggiunge interpretazioni o consigli: antepone solo una riga di scope quando
    manca il codice richiesto, così output e audit restano allineati.
    """
    if not text or not required_codes or not _is_strategy_questionnaire(questionnaire_type):
        return text
    names = _qsa_factor_names(language, questionnaire_type)
    missing = [
        code for code in sorted(required_codes)
        if code in names and not re.search(rf"\b{code}\b", text, re.IGNORECASE)
    ]
    if not missing:
        return text
    label = _FACTOR_SCOPE_PREFIX_LABELS.get(language or "it", _FACTOR_SCOPE_PREFIX_LABELS["it"])
    if text.lstrip().lower().startswith(label.lower()):
        return text
    factors = ", ".join(f"{code} ({names[code]})" for code in missing)
    return f"{label}: {factors}\n\n{text}"


def _apply_qsa_factor_directive(
    system_prompt: str,
    questionnaire_type: str,
    language: Optional[str],
    allowed_codes: Optional[set[str]] = None,
) -> str:
    if not _is_strategy_questionnaire(questionnaire_type):
        return system_prompt
    instrument = "QSAr" if (questionnaire_type or "").upper() == "QSAR" else "QSA"
    factor_items = _qsa_factor_items(language, questionnaire_type, allowed_codes)
    inverted_codes = _QSAR_INVERTED_CODES if instrument == "QSAr" else _QSA_INVERTED_CODES
    examples = ", ".join(f"{code} ({name})" for code, name in factor_items)
    # Label di interpretazione nella lingua dello studente: il modello le riusa
    # tali e quali nella tabella, quindi non devono restare in inglese.
    lbl = _qsa_assessment_labels(language)
    # Inversione pre-risolta per fattore: ogni riga porta gia le bande corrette,
    # cosi un modello piccolo non deve piu decidere se un codice e invertito (era
    # la causa di errori tipo A5=9 letto come "Forza"). Legge la riga e basta.
    direct_bands = f"1-3 = {lbl['growth']} · 4-6 = {lbl['adequate']} · 7-9 = {lbl['strength']}"
    inverted_bands = f"1-3 = {lbl['strength']} · 4-6 = {lbl['normal']} · 7-9 = {lbl['growth']}"
    rows = [
        f"- {code} ({name}): {inverted_bands if code.upper() in {item.upper() for item in inverted_codes} else direct_bands}"
        for code, name in factor_items
    ]
    interpretation_table = "\n".join(rows)
    base = (
        f"{system_prompt}\n\n"
        "[FACTOR LABELS] The FIRST time a reply mentions a "
        f"{instrument} factor, write its code with the full name, using the exact "
        "code and name from the reference below. After that, in the same reply, the "
        "code alone is enough: the reader has already met the name, and repeating it "
        "at every mention turns the answer into a form. "
        f"Code and name reference: {examples}.\n\n"
        "[INTERPRETATION TABLE] Scale 1-9. Assign each factor the label of its "
        "score band by reading ITS OWN row below; the labels are already in the "
        "student's language. The inversion is already resolved per factor: do NOT "
        "decide the inversion yourself, just read the row.\n"
        f"{interpretation_table}"
    )
    # ponytail: [CURRENT FACTOR SCOPE] emesso solo nel ramo generico
    # (allowed_codes vuoto), dove [CURRENT STEP FACTORS] non esiste. Quando
    # allowed_codes e' valorizzato, [CURRENT STEP FACTORS] e' l'unica fonte
    # autorevole di scope (P1.1: una sola dichiarazione di scope per turno).
    if not allowed_codes:
        scope_sentence = (
            "The mandatory reference above lists all possible "
            f"{instrument} factors only so you can name them correctly. In the current "
            "answer, discuss ONLY the factor codes present in the student's current "
            "message, score lines or guided-step prompt. Do not introduce other factors "
            "or relationships with other factors just because they appear in the "
            "reference list."
        )
        return f"{base}\n\n[CURRENT FACTOR SCOPE] {scope_sentence}"
    return base


def _requires_complete_factor_output(mode: Optional[str]) -> bool:
    return (mode or "").strip().lower() in {"factor", "qsar-factor"}


def _apply_current_step_factor_scope_directive(system_prompt: str, questionnaire_type: str, allowed_codes: set[str]) -> str:
    if not _is_strategy_questionnaire(questionnaire_type) or not allowed_codes or "[CURRENT STEP FACTORS]" in system_prompt:
        return system_prompt
    allowed = ", ".join(sorted(allowed_codes))
    directive = (
        f"{system_prompt}\n\n"
        f"[CURRENT STEP FACTORS] Allowed factor codes for this answer: {allowed}. "
        "Mention, analyse and use only the factors in this list, with the labels below; "
        "leave every QSA/QSAr factor outside the list unmentioned in this answer."
    )
    if len(allowed_codes) == 1:
        # Only a single-factor step needs the rule; elsewhere it reads as a condition that never applies.
        directive += (
            " If a second-level instruction asks for factor interplay, do not create "
            "interplay with other factors; explain the single factor and give any "
            "practical advice only from certified strategies for that same factor."
        )
    return directive


# ZTPI: bande operative del profilo bilanciato per fattore su scala 1-9
# (ideale_min, ideale_max, vicino_min, vicino_max) — stesse bande del prompt sezione.
_ZTPI_BANDS: dict[str, tuple[int, int, int, int]] = {
    "T1": (2, 4, 1, 5),
    "T2": (5, 7, 4, 8),
    "T3": (7, 8, 6, 9),
    "T4": (1, 3, 1, 4),
    "T5": (5, 7, 4, 8),
}
# Etichette di zona nella lingua dello studente (it, altrimenti en come i nomi fattore).
_ZTPI_ZONE_LABELS: dict[str, dict[str, str]] = {
    "it": {
        "in_line": "In linea con il profilo equilibrato",
        "close": "Vicino al profilo equilibrato",
        "growth": "Area di crescita",
    },
    "en": {
        "in_line": "In line with the balanced profile",
        "close": "Close to the balanced profile",
        "growth": "Area for growth",
    },
}
_ZTPI_SCORE_RE = re.compile(r"\b(T[1-5])\b[^\n\r0-9]{0,80}?([1-9])\s*/\s*9\b", re.IGNORECASE)


def _ztpi_zone_for_score(code: str, score: int) -> str:
    ideal_min, ideal_max, near_min, near_max = _ZTPI_BANDS[code]
    if ideal_min <= score <= ideal_max:
        return "in_line"
    if near_min <= score <= near_max:
        return "close"
    return "growth"


def _ztpi_side_for_score(code: str, score: int) -> str:
    """Da che parte della fascia ideale cade il punteggio.

    Lo step finale deve dire se un fattore sta sotto o sopra il profilo
    equilibrato: senza questo, i prompt dovevano portarsi dietro le bande
    numeriche per farlo ricalcolare al modello, che le riceveva insieme a una
    zona gia' risolta e poteva contraddirla."""
    ideal_min, ideal_max, _, _ = _ZTPI_BANDS[code]
    if score < ideal_min:
        return "below the balanced range"
    if score > ideal_max:
        return "above the balanced range"
    return "inside the balanced range"


def _apply_ztpi_step_profile_directive(
    system_prompt: str,
    language: Optional[str],
    scores_context: str,
    allowed_codes: set[str],
) -> str:
    """[CURRENT STEP SCORE PROFILE] per ZTPI: zona di appartenenza gia' risolta
    rispetto alle bande del profilo bilanciato, cosi' il modello non deve
    calcolarla (parita' con il QSA)."""
    if not scores_context or not allowed_codes:
        return system_prompt
    lang = _ztpi_lang(language)
    names = _ZTPI_FACTOR_NAMES[lang]
    labels = _ZTPI_ZONE_LABELS[lang]
    allowed = {code.upper() for code in allowed_codes}
    lines = []
    for code, raw_score in _ZTPI_SCORE_RE.findall(scores_context):
        code = code.upper()
        if code not in allowed or code not in names:
            continue
        zone = _ztpi_zone_for_score(code, int(raw_score))
        side = _ztpi_side_for_score(code, int(raw_score))
        lines.append(f"- {code} ({names[code]}): {raw_score}/9 = {labels[zone]} [internal: {side}]")
    if not lines:
        return system_prompt
    return (
        f"{system_prompt}\n\n"
        "[CURRENT STEP SCORE PROFILE]\n"
        + "\n".join(sorted(lines))
        + "\n"
        "The membership zone is already resolved above: state it explicitly in your "
        "answer using exactly that label, and report the score exactly as written — "
        "never change numbers or labels. The bracketed direction is internal: it says "
        "on which side of the balanced profile the score falls, so you never have to "
        "compute a band — do not repeat it, and never name ranges, targets or "
        "conversions to the student. Describe scores outside the ideal range as "
        "tendencies to work on, in a factual and non-dramatising tone: never suggest "
        "trauma, pathology or clinical conditions. Discuss ONLY the factors listed "
        "above; do not mention or explain other time perspectives in this step."
    )


# --- Strumenti di competenza (QPCS, QPCC, QAP) --------------------------------
# Questi tre percorsi non ricevevano nessun blocco punteggi risolto: le etichette
# di interpretazione le dettava il prompt, in inglese, e uscivano cosi' dentro
# risposte italiane. I nomi fattore in en/es/fr/de/sv stanno nel catalogo
# strumenti; l'italiano no (gli originali italiani vivono sul sito esterno),
# quindi la mappa italiana sta qui, accanto alle gemelle QSA e ZTPI.
_COMPETENCE_INSTRUMENTS = {"QPCS", "QPCC", "QAP"}

_COMPETENCE_IT_FACTOR_NAMES: dict[str, dict[str, str]] = {
    "QPCS": {
        "S1": "Gestione delle emozioni", "S2": "Competenza comunicativa",
        "S3": "Volontà e perseveranza", "S4": "Strategie e collaborazione",
        "S5": "Fiducia e progetto di vita",
    },
    "QAP": {
        "AD1": "Orientamento al futuro", "AD2": "Controllo e autonomia",
        "AD3": "Curiosità ed esplorazione", "AD4": "Fiducia e problem solving",
    },
}

# Etichette di banda proprie di questi strumenti: piu' morbide di quelle QSA
# ("Adeguato", "Forza"), che i loro prompt vietano esplicitamente da sempre.
_COMPETENCE_BAND_LABELS: dict[str, dict[str, str]] = {
    "it": {"growth": "Un fattore su cui lavorare", "adequate": "Buono", "strength": "Un tuo punto di forza"},
    "en": {"growth": "A factor to work on", "adequate": "Good", "strength": "Your strength"},
    "es": {"growth": "Un factor en el que trabajar", "adequate": "Bueno", "strength": "Tu punto fuerte"},
    "fr": {"growth": "Un facteur a travailler", "adequate": "Bon", "strength": "Ton point fort"},
    "de": {"growth": "Ein Bereich zum Weiterarbeiten", "adequate": "Gut", "strength": "Deine Starke"},
    "sv": {"growth": "En faktor att arbeta med", "adequate": "Bra", "strength": "Din styrka"},
}

_COMPETENCE_SCORE_RE = re.compile(
    r"\b(S[1-5]|K[1-5]|AD[1-4]|A[1-3]|V[1-2]|C[1-2]|M[1-3])\b[^\n\r0-9]{0,80}?([1-9])\s*/\s*9\b", re.IGNORECASE
)


def _is_competence_questionnaire(questionnaire_type: Optional[str]) -> bool:
    return (questionnaire_type or "").upper() in _COMPETENCE_INSTRUMENTS


def competence_factor_names(db, questionnaire_type: str, language: Optional[str]) -> dict[str, str]:
    """Nomi fattore dello strumento nella lingua della risposta.

    L'italiano viene dalla mappa qui sopra, le altre lingue dal catalogo. Un
    fattore senza etichetta nella lingua servita resta con il suo codice, come
    fa gia' `scoring_service._label_for`: meglio neutro che in lingua mista.
    """
    code = (questionnaire_type or "").upper()
    if code not in _COMPETENCE_INSTRUMENTS:
        return {}
    if code == 'QPCC':
        from .qpcc import names
        return names(language)
    italian = _COMPETENCE_IT_FACTOR_NAMES[code]
    if (language or "it").lower() == "it":
        return dict(italian)
    names = {}
    try:
        rows = (
            db.query(models.Factor)
            .filter(models.Factor.instrument_code == code)
            .order_by(models.Factor.sort_order)
            .all()
        )
    except Exception:
        return {}
    for factor in rows:
        label = localized(factor, "label", (language or "it").lower())
        names[factor.code.upper()] = label or factor.code
    return names or dict(italian)


def _competence_band_for_score(score: int) -> str:
    # Resource-scale bands; QPCC difficulty and neutral scales are handled by the caller.
    if score <= 3:
        return "growth"
    if score <= 6:
        return "adequate"
    return "strength"


def _apply_competence_step_profile_directive(
    system_prompt: str,
    questionnaire_type: str,
    language: Optional[str],
    scores_context: str,
    allowed_codes: set[str],
    factor_names: dict[str, str],
) -> str:
    if not scores_context or not factor_names:
        return system_prompt
    labels = _COMPETENCE_BAND_LABELS.get((language or "it").lower(), _COMPETENCE_BAND_LABELS["it"])
    allowed = {code.upper() for code in allowed_codes} if allowed_codes else set()
    lines = []
    for code, raw_score in _COMPETENCE_SCORE_RE.findall(scores_context):
        code = code.upper()
        if allowed and code not in allowed:
            continue
        name = factor_names.get(code)
        if not name:
            continue
        band = _competence_band_for_score(int(raw_score))
        if questionnaire_type.upper() == 'QPCC':
            from .qpcc import INVERTED
            if code in INVERTED:
                band = _competence_band_for_score(10 - int(raw_score))
            if code == 'M2':
                lines.append(f'- {code} ({name}): {raw_score}/9 = {name}')
                continue
        lines.append(f"- {code} ({name}): {raw_score}/9 = {labels[band]}")
    if not lines:
        return system_prompt
    return (
        f"{system_prompt}\n\n"
        "[CURRENT STEP SCORE PROFILE]\n"
        + "\n".join(lines)
        + "\n"
        "The interpretation label is already resolved above: use exactly that wording for "
        "each factor and report the score exactly as written, never translating or "
        "replacing either. Treat every score as the student's own self-assessment, a "
        "reference point for reflection and never a grade. When you group the factors at "
        "the end, use these same labels and skip a label that no factor received."
    )


def _apply_current_step_score_profile_directive(
    system_prompt: str,
    questionnaire_type: str,
    language: Optional[str],
    scores_context: str,
    allowed_codes: set[str],
    include_advice: bool,
    factor_names: dict[str, str] | None = None,
) -> str:
    if "[CURRENT STEP PROFILE]" in system_prompt:
        return system_prompt
    if (questionnaire_type or "").upper() == "ZTPI":
        return _apply_ztpi_step_profile_directive(system_prompt, language, scores_context, allowed_codes)
    if _is_competence_questionnaire(questionnaire_type):
        return _apply_competence_step_profile_directive(
            system_prompt, questionnaire_type, language, scores_context, allowed_codes, factor_names or {}
        )
    profile = _qsa_step_score_profile(scores_context, questionnaire_type, language, allowed_codes)
    if not profile:
        return system_prompt

    lines = []
    targets = []
    resources = []
    for item in profile:
        line = f"- {item['code']} ({item['name']}): {item['score']}/9 = {item['label']}"
        lines.append(line)
        if item["band"] == "growth":
            targets.append(f"{item['code']} ({item['name']})")
        elif item["band"] == "strength":
            resources.append(f"{item['code']} ({item['name']})")

    base = (
        f"{system_prompt}\n\n"
        "[CURRENT STEP SCORE PROFILE]\n"
        + "\n".join(lines)
        + "\n"
    )
    if not include_advice:
        # factor/qsar-factor steps: bande risolte bastano per la colonna
        # interpretativa; la coda consiglio contraddirebbe il SECTION "advice
        # deferred".
        return base
    target_text = ", ".join(targets) if targets else "none"
    resource_text = ", ".join(resources) if resources else "none"
    heading_rule = ""
    if (language or "it") == "it":
        heading_rule = (
            " Use the Italian heading exactly: 'Azione prioritaria'; never leave this "
            "heading in English."
        )
    # ponytail: nota plain-language invertiti solo se c'e' almeno un invertito
    # nello scope corrente; l'esempio 'lack of perseverance' (A5) solo se A5 e'
    # effettivamente in scope (P1.3: niente testo morto su step senza A5).
    inverted_codes = _QSAR_INVERTED_CODES if (questionnaire_type or "").upper() == "QSAR" else _QSA_INVERTED_CODES
    inverted_in_scope = {c.upper() for c in allowed_codes} & {c.upper() for c in inverted_codes}
    inverted_note = ""
    if inverted_in_scope:
        inverted_note = (
            " For inverted factors, phrase the meaning in plain language: if a low "
            "score is a strength, say that the low level of the difficulty indicates "
            "a resource"
        )
        if "A5" in inverted_in_scope:
            inverted_note += (
                "; do not write awkward phrases such as 'lack of perseverance is a "
                "strength'"
            )
        inverted_note += "."
    return (
        base
        + f"Primary improvement targets: {target_text}. Strength/resource factors: {resource_text}. "
        "Practical advice must focus primarily on improvement targets. Strength/resource factors "
        "may support the plan but must not be described as problems to fix."
        f"{inverted_note}"
        f"{heading_rule}"
    )


def _apply_certified_advice_directive(system_prompt: str, questionnaire_type: str) -> str:
    """Vincola i consigli pratici QSA al catalogo certificato iniettato nel knowledge.

    L'analisi interpretativa puo' usare punteggi e fonti, ma azioni pratiche,
    esercizi e piani devono restare tracciabili alle strategie certificate. Per ora
    il vincolo e' limitato al QSA: QSAr non ha ancora un catalogo certificato
    equivalente e non va degradato implicitamente.
    """
    if not _is_qsa(questionnaire_type) or "[CERTIFIED ADVICE]" in system_prompt:
        return system_prompt
    # La heading localizzata vive nella coda score-profile, gated a include_advice;
    # non ripeterla qui.
    return (
        f"{system_prompt}\n\n"
        "[CERTIFIED ADVICE] For QSA practical advice, exercises, action plans or "
        "study strategies:\n"
        "- use only the items listed under [CERTIFIED_STRATEGIES] in [KNOWLEDGE];\n"
        "- adapt wording to the student, but do not invent new actions outside that list;\n"
        "- use the certified items that fit the factors to improve, one concrete action for each factor, with no fixed number;\n"
        "- if no certified item fits a factor, you may draw the practical step from the approved support strategies in [KNOWLEDGE]; stay interpretive only if neither is available;\n"
        "- do not mention these source rules to the student."
    )


def _strip_orphan_reasoning(text: str) -> str:
    """Toglie il ragionamento che un modello ha chiuso senza mai averlo aperto.

    `ornith:9b` e `nemotron-cascade-2` hanno emesso solo il `</think>`: lo stream
    splitter non ha mai visto un'apertura, quindi il ragionamento e' arrivato allo
    studente come risposta (log 11668 e 12465). Il testo visibile viene ricalcolato
    da zero sull'intero accumulato a ogni chunk, e l'evento SSE porta sempre
    `display` intero, che il client sostituisce: applicarlo qui accorcia la
    risposta nell'istante in cui il tag arriva, senza trattenere nulla prima.
    """
    if not text:
        return text
    orphan = _THINK_CLOSE_ORPHAN_RE.match(text)
    return text[orphan.end():].lstrip() if orphan else text


_TRAILING_FENCE_RE = re.compile(r"\n?[ \t]*```(?:json)?[ \t]*\r?\n?(.*?)```[`\s]*$", re.DOTALL | re.IGNORECASE)
_TRAILING_LINE_RE = re.compile(r"(?:^|\n)[ \t]*(?:-{3,}|\*{3,}|_{1,3}|\[{1,2}[A-Za-z_]+\]{1,2})[ \t]*$")
_TRAILING_OPEN_FENCE_RE = re.compile(r"(?:^|\n)[ \t]*`{1,3}(?:json)?[ \t]*$", re.IGNORECASE)
# Chiavi dei dati privati del turno (note, letture, strategie): mai testo per lo studente.
_PRIVATE_JSON_KEYS = {"recommendations", "reading", "strategy", "notes", "requests", "discussed", "answer"}


def _private_trailing_json(raw: str) -> bool:
    try:
        data = json.loads(raw)
    except ValueError:
        return False
    return isinstance(data, dict) and bool(_PRIVATE_JSON_KEYS & set(data))


def strip_trailing_debris(text: str) -> str:
    """Toglie dal fondo della risposta cio' che lo studente non deve leggere: un blocco
    JSON di dati privati in una forma che i lettori dei blocchi non riconoscono, un recinto
    ``` rimasto aperto o vuoto, righe di soli separatori (---, ***, _) e marcatori come
    [AVANZA_STEP] o [recommendations] scritti male. Agisce solo sulla coda: il JSON o il
    codice nel mezzo della risposta resta com'e'."""
    if not text:
        return text
    previous = None
    while text != previous:
        previous = text
        text = text.rstrip()
        fence = _TRAILING_FENCE_RE.search(text)
        if fence and (not fence.group(1).strip() or _private_trailing_json(fence.group(1).strip())):
            text = text[:fence.start()]
            continue
        opened = _TRAILING_OPEN_FENCE_RE.search(text)
        if opened and opened.start() > 0 and text.count("```") % 2 == 1:  # recinto aperto e mai chiuso
            text = text[:opened.start()]
            continue
        line = _TRAILING_LINE_RE.search(text)
        if line and line.start() > 0:
            text = text[:line.start()]
            continue
        text = _strip_trailing_bare_json(text)
    return text.rstrip()


def _strip_trailing_bare_json(text: str) -> str:
    """Un oggetto JSON di dati privati senza recinto in fondo (o come intera risposta)."""
    whole = text.strip()
    if whole.startswith("{{") and whole.endswith("}}"):  # una nota privata tra doppie graffe, da sola
        try:
            data = json.loads(whole[1:-1])
        except ValueError:
            data = None
        if isinstance(data, dict) and ({"kind", "text"} <= set(data) or _PRIVATE_JSON_KEYS & set(data)):
            return ""
    for match in re.finditer(r"(?:^|\n)[ \t]*\{", text):
        start = text.index("{", match.start())
        try:
            data, end = json.JSONDecoder().raw_decode(text, start)
        except ValueError:
            continue
        if not text[end:].strip() and isinstance(data, dict) and _PRIVATE_JSON_KEYS & set(data):
            return text[:match.start()]
    return text


def _student_visible_response(
    text: str,
    questionnaire_type: str,
    language: Optional[str],
    sanitize_ztpi: bool,
    required_codes: Optional[set[str]] = None,
    factor_names: Optional[dict[str, str]] = None,
) -> str:
    """Testo che lo studente legge. `factor_names`: nomi dei fattori di QPCS/QPCC/QAP
    (da `competence_factor_names`), per non lasciare sigle come «S1» o «AD3»."""
    from .chat_markdown import normalize_chat_markdown
    text = normalize_chat_markdown(strip_thinking(text))
    text = strip_trailing_debris(text)
    text = _strip_generic_acknowledgement(text)
    if sanitize_ztpi:
        return _sanitize_ztpi_user_text(text, language)
    if _is_strategy_questionnaire(questionnaire_type):
        text = _annotate_qsa_factor_codes(text, language, progressive=True, questionnaire_type=questionnaire_type)
        # La riga di scope parla ancora per codici: va scritta prima che il
        # render li sostituisca, o resterebbe l'unica sigla della risposta.
        if required_codes:
            text = _ensure_required_qsa_factor_codes(text, questionnaire_type, language, required_codes)
        return _render_qsa_factor_labels(text, language, questionnaire_type)
    if factor_names and (questionnaire_type or "").upper() in _COMPETENCE_INSTRUMENTS:
        return render_factor_names(text, factor_names)
    return text


_GENERIC_ACKNOWLEDGEMENT_RE = re.compile(
    r"^\s*(?:"
    r"capisco|comprendo|hai(?:\s+perfettamente)?\s+ragione|ha(?:\s+perfettamente)?\s+ragione|"
    r"certo|certamente|"
    r"i\s+understand|you(?:'re|\s+are)\s+(?:absolutely\s+)?right|of\s+course|"
    r"entiendo|comprendo|tienes\s+raz[oó]n|por\s+supuesto|"
    r"je\s+comprends|vous\s+avez\s+raison|tu\s+as\s+raison|bien\s+s[uû]r|"
    r"ich\s+verstehe|sie\s+haben\s+recht|du\s+hast\s+recht|nat[uü]rlich|"
    r"jag\s+f[oö]rst[aå]r|du\s+har\s+r[aä]tt|sj[aä]lvklart"
    r")\s*(?:[.!:;]+|,\s*)\s*",
    flags=re.IGNORECASE | re.UNICODE,
)


def _strip_generic_acknowledgement(text: str) -> str:
    """Rimuove solo formule rituali isolate in apertura, non assensi sostanziali."""
    if not text:
        return text
    cleaned = _GENERIC_ACKNOWLEDGEMENT_RE.sub("", text, count=1).lstrip()
    if cleaned == text.lstrip() or not cleaned:
        return text
    return cleaned[0].upper() + cleaned[1:]


_GUIDED_NO_GREETING_SUFFIX = " Do NOT start with greetings. Go straight to the analysis."

# Modalità discorsive: domande di approfondimento dello studente dentro uno step.
# Devono usare il prompt mode-based anche se `phase` punta a uno step di analisi.
_CONVERSATIONAL_MODES = {"factor-qa", "qsar-factor-qa"}


def _is_conversational_mode(mode: Optional[str]) -> bool:
    return (mode or "").strip().lower() in _CONVERSATIONAL_MODES


def _conversational_retrieval_tail(session_id: str, max_chars: int = 500) -> str:
    """Coda dell'ultimo turno assistant, da accodare alla query di retrieval nei
    follow-up: la domanda dello studente ("puoi approfondire?") spesso non ha
    contenuto, il tema vero della discussione sta nell'ultima risposta."""
    if not session_id:
        return ""
    for turn in reversed(session_memory.get_transcript(session_id)):
        if turn.get("role") == "assistant" and (turn.get("content") or "").strip():
            return turn["content"].strip()[-max_chars:]
    return ""

# Nomi estesi dei fattori ZTPI per lingua (codice -> nome leggibile).
_ZTPI_FACTOR_NAMES = {
    "it": {
        "T1": "Passato Negativo",
        "T2": "Passato Positivo",
        "T3": "Presente Edonistico",
        "T4": "Presente Fatalistico",
        "T5": "Futuro",
    },
    "en": {
        "T1": "Past Negative",
        "T2": "Past Positive",
        "T3": "Present Hedonistic",
        "T4": "Present Fatalistic",
        "T5": "Future",
    },
}
# Frase estesa che sostituisce le sigle del profilo bilanciato (PTB/BTP), per lingua.
_ZTPI_BALANCED_PHRASE = {
    "it": "profilo temporale equilibrato",
    "en": "balanced time perspective",
}
# Retro-compatibilità: alias usato altrove se serve la mappa italiana.
_ZTPI_FACTOR_NAME_BY_CODE = _ZTPI_FACTOR_NAMES["it"]


def _ztpi_lang(language: Optional[str]) -> str:
    """ZTPI sanitization usa l'italiano solo per 'it'; ogni altra lingua (default
    inglese dopo la traduzione dei prompt) usa la variante inglese."""
    return "it" if (language or "").lower().startswith("it") else "en"


def _sanitize_ztpi_user_text(text: str, language: Optional[str] = None) -> str:
    """Rende il testo ZTPI privo di sigle tecniche (ZTPI, PTB/BTP, DBTP, T1-T5),
    espandendole nei nomi leggibili della lingua di output selezionata."""
    if not text:
        return text

    lang = _ztpi_lang(language)
    names = _ZTPI_FACTOR_NAMES[lang]
    balanced = _ZTPI_BALANCED_PHRASE[lang]
    cleaned = text

    # Prima elimina forme duplicate tipo "T3 (Presente Edonistico)".
    for code, name in names.items():
        cleaned = re.sub(
            rf"\b{code}\s*\(\s*{re.escape(name)}\s*\)",
            name,
            cleaned,
            flags=re.IGNORECASE,
        )

    # Sostituisce i codici fattore con il nome completo.
    for code, name in names.items():
        cleaned = re.sub(rf"\b{code}\b", name, cleaned)

    # Sostituisce sigle tecniche residue con formulazioni estese.
    if lang == "it":
        cleaned = re.sub(
            r"\bZimbardo Time Perspective Inventory\s*\(\s*ZTPI\s*\)",
            "prospettiva temporale di Zimbardo", cleaned, flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"\bProfilo Temporale Bilanciato\s*\(\s*(?:PTB|BTP)\s*\)",
            balanced, cleaned, flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\bprofilo temporale bilanciato\b", balanced, cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b(?:PTB|BTP)\b", balanced, cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\bDBTP-r?\b", "distanza dal profilo temporale equilibrato", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\bZTPI\b", "prospettiva temporale", cleaned, flags=re.IGNORECASE)
    else:
        cleaned = re.sub(
            r"\bZimbardo Time Perspective Inventory\s*\(\s*ZTPI\s*\)",
            "Zimbardo's time perspective", cleaned, flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"\bBalanced Time Perspective\s*\(\s*(?:BTP|PTB)\s*\)",
            balanced, cleaned, flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\b(?:BTP|PTB)\b", balanced, cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\bDBTP-r?\b", "distance from the balanced time perspective", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\bZTPI\b", "time perspective", cleaned, flags=re.IGNORECASE)

    # Normalizza eventuali ripetizioni create dalle sostituzioni.
    for name in names.values():
        cleaned = re.sub(
            rf"{re.escape(name)}\s*\(\s*{re.escape(name)}\s*\)",
            name,
            cleaned,
            flags=re.IGNORECASE,
        )

    cleaned = re.sub(rf"({re.escape(balanced)})\s*\([^)]*\)", r"\1", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(rf"\(\s*{re.escape(balanced)}\s*\)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([,.;:])", r"\1", cleaned)
    return cleaned.strip()


def _sanitize_ztpi_step_label(label: str, language: Optional[str] = None) -> str:
    """Pulisce le etichette step ZTPI rimuovendo prefissi con codici tecnici.
    Le etichette nel DB sono in italiano: default 'it'."""
    if not label:
        return label
    lang = _ztpi_lang(language) if language else "it"
    cleaned = re.sub(r"\bT[1-5]\b\s*-\s*", "", label)
    if lang == "it":
        cleaned = re.sub(r"\bprofilo temporale bilanciato\b", "Profilo Temporale Equilibrato", cleaned, flags=re.IGNORECASE)
        cleaned = _sanitize_ztpi_user_text(cleaned, "it")
        cleaned = re.sub(r"\bprofilo temporale equilibrato\b", "Profilo Temporale Equilibrato", cleaned, flags=re.IGNORECASE)
    else:
        cleaned = _sanitize_ztpi_user_text(cleaned, lang)
    return cleaned


def _should_sanitize_ztpi_text(mode: Optional[str], phase: Optional[str]) -> bool:
    if mode in {"ztpi-factor", "ztpi-btp"}:
        return True
    if phase and phase.startswith("ztpi-"):
        return True
    return False


def _system_prompt_key(mode: Optional[str], phase: Optional[str], step=None) -> str:
    """Chiave del prompt di sistema per (mode, fase); `step` e' lo step con id `phase`, se esiste.

    Unica fonte della risoluzione: la usano la chat e l'admin (/admin/guided-steps).
    """
    phase = GUIDED_PHASE_ALIASES.get(phase, phase)
    if phase in GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS:
        return GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS[phase]["key"]
    if step is not None and mode not in _CONVERSATIONAL_MODES:
        if step.system_prompt_mode and step.system_prompt_mode.startswith("prompt_"):
            return step.system_prompt_mode
        return MODE_TO_SYSTEM_PROMPT_KEY.get(step.system_prompt_mode, "prompt_generic")
    if mode and mode.startswith("prompt_"):
        return mode
    return MODE_TO_SYSTEM_PROMPT_KEY.get(mode, "prompt_generic")


def guided_step_system_prompt_key(step) -> str:
    """Chiave del prompt di sistema usata all'ingresso nello step (phase = id, mode = mode dello step)."""
    return _system_prompt_key(step.system_prompt_mode, step.id, step)


# Mode che la chat guidata invia per una domanda libera dello studente dentro uno
# step di analisi (GuidedChatInterface.resolveInteractiveMode): QSA e QSAr non
# rigenerano l'analisi e passano al prompt discorsivo; gli altri tengono il mode dello step.
FOLLOW_UP_MODE_BY_STEP_MODE = {
    "factor": "factor-qa",
    "second-level": "factor-qa",
    "qsar-factor": "qsar-factor-qa",
    "qsar-second-level": "qsar-factor-qa",
}


def guided_step_follow_up_mode(step) -> str:
    """Mode dei turni liberi dello studente nello step (stesso step, nessuna istruzione)."""
    return FOLLOW_UP_MODE_BY_STEP_MODE.get(step.system_prompt_mode, step.system_prompt_mode)


def _resolve_system_prompt(ai_service: AIService, mode: str, phase: Optional[str], db):
    """Resolve system prompt key/value with guided-phase override support."""
    # Questions phase has its own system prompt
    phase = GUIDED_PHASE_ALIASES.get(phase, phase)
    if phase in GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS:
        guided_system = GUIDED_PHASE_SYSTEM_PROMPT_DEFINITIONS[phase]
        guided_key = _system_prompt_key(mode, phase)
        return guided_key, ai_service.config.get(
            guided_key,
            guided_system.get("default", ai_service.config.get("prompt_generic", DEFAULT_SYSTEM_PROMPT_GENERIC)),
        )

    # Follow-up Q&A durante uno step: prompt discorsivo, NON ri-genera l'analisi.
    # Va onorato anche quando `phase` punta a uno step di analisi, altrimenti il
    # ramo sottostante userebbe il prompt di analisi (tabella + tutti i fattori).
    if mode in _CONVERSATIONAL_MODES:
        prompt_key = _system_prompt_key(mode, phase)
        base_prompt = ai_service.config.get(
            prompt_key, SYSTEM_PROMPT_DEFAULTS.get(prompt_key, DEFAULT_SYSTEM_PROMPT_GENERIC)
        )
        if _GUIDED_NO_GREETING_SUFFIX.strip() not in base_prompt:
            base_prompt = base_prompt + _GUIDED_NO_GREETING_SUFFIX
        return prompt_key, base_prompt

    # For guided analysis steps, look up system_prompt_mode from the step
    if phase:
        step = db.query(models.GuidedStep).filter(models.GuidedStep.id == phase).first()
        if step:
            prompt_key = _system_prompt_key(mode, phase, step)
            base_prompt = ai_service.config.get(
                prompt_key,
                SYSTEM_PROMPT_DEFAULTS.get(prompt_key, DEFAULT_SYSTEM_PROMPT_GENERIC),
            )
            # Append anti-greeting instruction if not already present (handles existing DB values)
            if _GUIDED_NO_GREETING_SUFFIX.strip() not in base_prompt:
                base_prompt = base_prompt + _GUIDED_NO_GREETING_SUFFIX
            return prompt_key, base_prompt

    # Fallback: mode-based system prompt
    prompt_key = _system_prompt_key(mode, phase)
    return prompt_key, ai_service.config.get(
        prompt_key,
        SYSTEM_PROMPT_DEFAULTS.get(prompt_key, DEFAULT_SYSTEM_PROMPT_GENERIC),
    )


_STEP_INSTRUCTIONS_PREFIX_RE = re.compile(
    r"^CURRENT STEP INTERNAL INSTRUCTIONS\b.*?\n\nSTUDENT ANSWER:\s*",
    re.DOTALL | re.IGNORECASE,
)


def extract_clean_student_message(message: str | None, memory_message: str | None = None) -> str:
    """Estrae la risposta pulita dello studente, isolandola dalle istruzioni interne."""
    if memory_message and memory_message.strip():
        return memory_message.strip()
    msg = (message or "").strip()
    if not msg:
        return ""
    cleaned = _STEP_INSTRUCTIONS_PREFIX_RE.sub("", msg).strip()
    return cleaned


def format_step_continuation_prompt(step_prompt: str | None) -> str:
    """Formatta il mandato dello step per i turni di follow-up / prosecuzione.

    Preserva tema e vincoli dello step anche con storico ridotto, evitando che il
    modello rigeneri l'analisi o l'introduzione iniziale.
    """
    clean_prompt = (step_prompt or "").strip()
    if not clean_prompt:
        return ""
    return (
        "[CURRENT STEP MANDATE - CONTINUATION]\n"
        "The conversation is continuing on the current guided step. "
        "Maintain the theme, questions, and constraints of this step. "
        "Do not regenerate or restart the initial profile analysis, tables, or step introduction. "
        "Address the student's message while respecting these step instructions:\n"
        f"{clean_prompt}"
    )


def _resolve_user_message_for_chat(ai_service: AIService, request: ChatRequest, db):
    """Resolve the effective user message, optionally loading a guided-step prompt from DB."""
    if request.use_phase_prompt:
        if request.message and request.message.strip():
            return request.message, f"guided_step:{request.phase}"

        if not request.phase:
            raise HTTPException(status_code=400, detail="phase is required when use_phase_prompt=true")

        # Load prompt from guided_steps table
        step = db.query(models.GuidedStep).filter(models.GuidedStep.id == request.phase).first()
        if not step:
            raise HTTPException(status_code=400, detail=f"Unsupported guided phase: {request.phase}")

        return step.prompt, f"guided_step:{step.id}"

    clean_message = extract_clean_student_message(request.message, getattr(request, "memory_message", None))
    phase_key = f"guided_step:{request.phase}" if request.phase else None
    return clean_message, phase_key


def _update_markdown_memory_background(
    session_id: str, effective_message: str, response_content: str,
    step_label: str, is_first_step: bool, previous_summary: str = "",
    phase: str = "", scores_context: str = "", questionnaire_type: str = "",
    language: str = "", completed_step: bool = False,
    transcript_user: str | None = None, exploration_id: str | None = None,
):
    """Compat legacy: aggiorna la memoria Markdown senza chiamare il modello."""
    try:
        session_memory.record_interaction(
            session_id,
            user_message=effective_message,
            transcript_user=transcript_user,
            bot_response=response_content,
            phase=phase,
            step_label=step_label,
            scores_context=scores_context,
            questionnaire_type=questionnaire_type,
            language=language,
            completed_step=completed_step,
            exploration_id=exploration_id,
        )
        logger.info(f"Session {session_id}: memoria Markdown aggiornata")
    except Exception as e:
        logger.error(f"Errore aggiornamento memoria Markdown per session {session_id}: {e}")


MAX_LEARNER_PROFILE_CHARS = 900




def _learner_profile_context(db, username: str) -> str:
    """Sezione 'modello del discente' dall'ultima revisione del profilo auto-dichiarato.

    Va trattata come percezione soggettiva da confrontare con i punteggi,
    mai come verità che li sovrascrive."""
    if not username:
        return ""
    revision = (
        db.query(models.LearnerProfileRevision)
        .filter(models.LearnerProfileRevision.username == username)
        .order_by(models.LearnerProfileRevision.created_at.desc(), models.LearnerProfileRevision.id.desc())
        .first()
    )
    if revision is None or not revision.data:
        return ""
    lines = [
        "## Taccuino dello studente (auto-descrizione)",
        "Auto-descrizione dello studente: usala per contestualizzare e, quando utile, "
        "confronta la sua percezione con i punteggi. Non sovrascrive i dati dei questionari.",
    ]
    for key, label in LEARNER_PROFILE_LABELS.items():
        value = str(revision.data.get(key) or "").strip()
        if value:
            lines.append(f"- {label}: {value}")
    if len(lines) <= 2:
        return ""
    if revision.created_at:
        lines.append(f"- Ultimo aggiornamento: {revision.created_at.date().isoformat()}")
    return "\n".join(lines)[:MAX_LEARNER_PROFILE_CHARS]


MAX_PORTFOLIO_CHARS = 1200


def _portfolio_context(db, username: str) -> str:
    """Sezione 'portfolio' = lavori/elaborati caricati dallo studente.

    Solo metadati testuali (titolo, categoria, data, descrizione); le immagini
    non entrano nel contesto. Usala per contestualizzare, non sono punteggi."""
    if not username:
        return ""
    items = (
        db.query(models.PortfolioItem)
        .filter(models.PortfolioItem.username == username)
        .order_by(models.PortfolioItem.created_at.desc(), models.PortfolioItem.id.desc())
        .limit(20)
        .all()
    )
    if not items:
        return ""
    lines = [
        "## Portfolio dello studente",
        "Lavori ed elaborati caricati dallo studente: usali per contestualizzare la conversazione.",
    ]
    for item in items:
        head = item.title or "Senza titolo"
        meta = []
        if item.category:
            meta.append(item.category)
        if item.item_date:
            meta.append(item.item_date)
        suffix = f" ({', '.join(meta)})" if meta else ""
        line = f"- {head}{suffix}"
        desc = str(item.description or "").strip()
        if desc:
            line += f": {desc}"
        lines.append(line)
    return "\n".join(lines)[:MAX_PORTFOLIO_CHARS]


def _filter_allowed_strategy_entries(entries: List[dict], allowed_strategy_ids) -> List[dict]:
    """Apply the admin step whitelist when it exists.

    `None` means no explicit whitelist was saved yet, so all eligible strategies
    remain allowed. An empty list is a real whitelist and blocks every strategy.
    """
    if allowed_strategy_ids is None or not isinstance(allowed_strategy_ids, list):
        return entries
    allowed = {str(item).strip() for item in allowed_strategy_ids if str(item).strip()}
    return [entry for entry in entries if str(entry.get("id", "")).strip() in allowed]


# Famiglie di strumenti per il filtro del retrieval. QSA e QSAr condividono
# teoria e fattori: stessa famiglia. I token sono cercati in titolo+percorso+testo.
_INSTRUMENT_FAMILIES: dict[str, re.Pattern] = {
    "QSA": re.compile(r"\bQSA-?r?\b", re.IGNORECASE),
    "ZTPI": re.compile(r"\bZTPI\b|\bZimbardo\b", re.IGNORECASE),
    "QPCS": re.compile(r"\bQPCS\b", re.IGNORECASE),
    "QPCC": re.compile(r"\bQPCC\b", re.IGNORECASE),
    "QAP": re.compile(r"\bQAP\b", re.IGNORECASE),
    "SAVICKAS": re.compile(r"\bSavickas\b", re.IGNORECASE),
}


def _instrument_family(questionnaire_type: Optional[str]) -> str:
    q = (questionnaire_type or "").upper()
    if q in {"QSA", "QSAR"}:
        return "QSA"
    return q if q in _INSTRUMENT_FAMILIES else ""


def _filter_rag_results_by_instrument(results: list, questionnaire_type: Optional[str]) -> list:
    """Scarta i chunk RAG che appartengono a un altro strumento: nominano una o
    piu' famiglie diverse da quella corrente e mai quella corrente. I chunk senza
    riferimenti a strumenti (testo generale sulle competenze) passano sempre."""
    family = _instrument_family(questionnaire_type)
    if not family or not results:
        return results
    kept = []
    for r in results:
        haystack = f"{r.get('title', '')} {r.get('source', '')} {r.get('text', '')}"
        mentioned = {name for name, pattern in _INSTRUMENT_FAMILIES.items() if pattern.search(haystack)}
        if mentioned and family not in mentioned:
            continue
        kept.append(r)
    return kept


def _retrieved_context(
    db,
    session_id: str,
    request: ChatRequest,
    questionnaire_type: str,
    query: str,
    ai_service=None,
    certified_strategy_limit: int | None = None,
    component_flags: dict | None = None,
    excluded_certified_strategy_ids: set[str] | None = None,
    username: str = "",
    practice_notebook_id: int | None = None,
    vector_query: str | None = None,
    skills_probe: dict | None = None,
) -> tuple[str, List[str], List[str], dict[str, list[str]], List[str], dict[str, dict]]:
    """Fonti KNOWLEDGE per l'envelope: RAG (competenzestrategiche, counselorbot, questionari)
    + strategie approvate + certificate per-fattore + risposte votate.

    `vector_query` (senza punteggi) sostituisce `query` per un provider di
    embedding esterno; BM25 e strategie usano `query` solo in locale.

    I dati studente (profilo dichiarato, punteggi, stato sessione, goals/
    episodi) NON vivono più qui: sono assemblati in `build_context_envelope`
    nei blocchi [STUDENT] e [PROFILE] del system prompt.

    `skills_probe` serve all'anteprima admin delle skill: in ingresso puo'
    portare `include_skill_id` o `include_skill` (una skill da provare anche in
    bozza o non salvata) e
    `simulate_engine`, in uscita riceve intent, trace e testo reso per skill."""
    if component_flags is None:
        component_flags = PROMPT_COMPONENT_DEFAULTS
    # Idea non ha un questionario dietro: la guida di competenzestrategiche.it
    # e il catalogo delle strategie non c'entrano con un'idea da mettere a
    # fuoco, e occuperebbero il contesto che serve alla mappa.
    knowledge_enabled = (
        bool(component_flags.get("knowledge", True))
        and questionnaire_type != IDEA_INSTRUMENT
    )

    # L'anteprima admin simula il motore anche dove e' spento, per provarlo
    # prima di accenderlo; lo stato reale lo riporta lei stessa.
    engine_on = skills_engine.enabled(db, questionnaire_type) or bool((skills_probe or {}).get("simulate_engine"))
    skills_blocks: dict[str, list[str]] = {}
    # Sidebar persistente: le raccomandazioni gia' mostrate non si ripetono.
    shown_reading_ids: set[str] = set()
    shown_strategy_ids: set[str] = set()
    if engine_on and session_id:
        try:
            shown_reading_ids = _recommendation_service.slugs_shown(
                db, session_id=session_id, username=username,
                recommendation_type="reading",
            )
            shown_strategy_ids = _recommendation_service.slugs_shown(
                db, session_id=session_id, username=username,
                recommendation_type="strategy",
            )
        except Exception:
            shown_reading_ids = set()
            shown_strategy_ids = set()
    if shown_strategy_ids:
        excluded_certified_strategy_ids = {
            *(excluded_certified_strategy_ids or set()),
            *shown_strategy_ids,
        }

    step = db.query(models.GuidedStep).filter(models.GuidedStep.id == request.phase).first() if request.phase else None
    phase_codes = _phase_factor_codes(db, request.phase)
    certified_scores_context = _scope_scores_to_codes(request.scores_context or "", phase_codes) if phase_codes else (request.scores_context or "")
    certified_phase_query = " ".join(
        part.strip()
        for part in (
            step.label if step else "",
            step.prompt if step else "",
            request.message or "",
            certified_scores_context,
        )
        if part and part.strip()
    )
    step_mode = step.system_prompt_mode if step else request.mode
    certified_limit = _coerce_certified_strategy_limit(
        certified_strategy_limit,
        _default_certified_strategy_limit(step_mode),
    )
    if not knowledge_enabled:
        certified_limit = 0

    # RAG: eseguito prima delle skill, cosi' una skill di lettura puo' citare
    # soltanto le fonti realmente recuperate in questo turno.
    rag_sources: list[dict] = []

    def _collect_sources(results) -> None:
        for item in results or []:
            rag_sources.append({
                "title": str(item.get("title") or "").strip(),
                "source": str(item.get("source") or "").strip(),
            })

    is_guided = is_guided_chat(questionnaire_type, request.phase)

    # RAG: Guide Competenzestrategiche.it (disattivato nelle chat guidate)
    graph_context = ""
    if knowledge_enabled and not is_guided and bool(component_flags.get("rag_competenzestrategiche", True)):
        try:
            if query:
                rag_results = _filter_rag_results_by_instrument(
                    site_rag_index.search(
                        ai_service, query,
                        top_k=6, audience="studente",
                        max_per_source=2, min_score=0.25,
                        vector_query=vector_query,
                    ),
                    questionnaire_type,
                )
                _collect_sources(rag_results)
                if rag_results:
                    graph_context = rag_build_context(rag_results, max_chars=3500)[0]
        except EmbeddingUnavailable:
            graph_context = ""  # già segnalato una volta per cooldown da rag_index
        except Exception as e:
            logger.warning(f"RAG competenzestrategiche non disponibile: {e}")
            graph_context = ""

    # RAG: Documenti CounselorBot (docs-counselorbot, disattivato nelle chat guidate)
    counselorbot_context = ""
    if knowledge_enabled and not is_guided and bool(component_flags.get("rag_counselorbot", False)):
        try:
            if query:
                cb_results = _filter_rag_results_by_instrument(
                    counselorbot_rag_index.search(
                        ai_service, query,
                        top_k=3, audience="studente",
                        max_per_source=2, min_score=0.25,
                        vector_query=vector_query,
                    ),
                    questionnaire_type,
                )
                _collect_sources(cb_results)
                if cb_results:
                    counselorbot_context = rag_build_context(cb_results, max_chars=3500)[0]
        except EmbeddingUnavailable:
            counselorbot_context = ""  # già segnalato una volta per cooldown da rag_index
        except Exception as e:
            logger.warning(f"RAG counselorbot non disponibile: {e}")
            counselorbot_context = ""

    # RAG: Materiali Questionari e strumenti (disattivato nelle chat guidate)
    questionari_context = ""
    if knowledge_enabled and not is_guided and bool(component_flags.get("rag_questionari", False)):
        try:
            if query:
                q_results = _filter_rag_results_by_instrument(
                    questionari_rag_index.search(
                        ai_service, query,
                        top_k=4, audience="studente",
                        max_per_source=2, min_score=0.25,
                        vector_query=vector_query,
                    ),
                    questionnaire_type,
                )
                _collect_sources(q_results)
                if q_results:
                    questionari_context = rag_build_context(q_results, max_chars=3500)[0]
        except EmbeddingUnavailable:
            questionari_context = ""  # già segnalato una volta per cooldown da rag_index
        except Exception as e:
            logger.warning(f"RAG questionari non disponibile: {e}")
            questionari_context = ""

    if engine_on:
        ctx = skills_engine.build_context(
            db,
            ai_service,
            questionnaire_type=questionnaire_type,
            step_id=request.phase,
            step_mode=step_mode,
            language=request.language or "it",
            # `query` e' quella generica usata oggi da strategy_memory;
            # `step_query` quella arricchita usata dal catalogo certificato.
            query=query,
            step_query=certified_phase_query,
            message=request.message or "",
            scores_context=certified_scores_context,
            component_flags=dict(component_flags),
            handler_options={
                "certified_strategy_limit": certified_limit,
                "allowed_strategies": component_flags.get("allowed_strategies"),
                "excluded_strategy_ids": sorted(excluded_certified_strategy_ids or set()),
                "excluded_reading_ids": sorted(shown_reading_ids),
            },
            intent=student_intent(request, step_mode),
            session_id=session_id,
            username=username,
            practice_notebook_id=practice_notebook_id,
            knowledge_sources=rag_sources,
        )
        skills_result = skills_engine.run_skills(
            ctx,
            include_skill_id=(skills_probe or {}).get("include_skill_id"),
            include_skill=(skills_probe or {}).get("include_skill"),
        )
        if skills_probe is not None:
            skills_probe.update(
                intent=ctx.intent, trace=skills_result.trace,
                ids=skills_result.ids, rendered=skills_result.rendered,
            )
        skills_blocks = skills_result.blocks
        knowledge_blocks = skills_result.blocks.get("knowledge", [])
        recommendation_meta = {
            **skills_result.meta.get("certified-advice", {}),
            **skills_result.meta.get("reading-guide", {}),
        }
        strategy_ids = skills_result.ids.get("approved-strategies", [])
        certified_ids = skills_result.ids.get("certified-advice", [])
        # Slug delle letture/film mostrate nel turno: servono alla sidebar
        # persistente, non al prompt. La chiave e' lo slug della skill, non
        # il nome dell'handler (reading_sources).
        reading_ids = skills_result.ids.get("reading-guide", [])
    else:
        strategies = []
        if bool(component_flags.get("approved_strategies", True)):
            strategies_config = db.query(models.Config).filter(models.Config.key == APPROVED_STRATEGIES_CONFIG_KEY).first()
            approved_strategies_markdown = strategies_config.value if strategies_config else None
            strategies = strategy_memory.retrieve(
                questionnaire_type=questionnaire_type,
                phase=request.phase or "",
                query=query,
                language=request.language or "it",
                ai_service=ai_service,
                markdown_text=approved_strategies_markdown,
            )
            strategies = _filter_allowed_strategy_entries(strategies, component_flags.get("allowed_strategies"))
        strategy_context = strategy_memory.render_context(strategies)
        reading_ids = []
        recommendation_meta = {}
        certified = []
        if bool(component_flags.get("certified_strategies", True)) and certified_limit > 0:
            certified = certified_strategy_memory.retrieve(
                db,
                questionnaire_type=questionnaire_type,
                scores_context=certified_scores_context,
                query=certified_phase_query,
                language=request.language or "it",
                limit=certified_limit,
                ai_service=ai_service,
                excluded_ids=excluded_certified_strategy_ids,
                allowed_ids=(
                    set(component_flags["allowed_strategies"])
                    if isinstance(component_flags.get("allowed_strategies"), list)
                    else None
                ),
            )
            certified = _filter_allowed_strategy_entries(certified, component_flags.get("allowed_strategies"))
        certified_context = certified_strategy_memory.render_context(certified, request.language or "it")
        knowledge_blocks = [strategy_context, certified_context]
        strategy_ids = [strategy["id"] for strategy in strategies]
        certified_ids = [strategy["id"] for strategy in certified]

    learned_responses = []
    if knowledge_enabled and bool(component_flags.get("shared_responses", True)):
        learned_responses = shared_response_memory.retrieve(
            db,
            questionnaire_type=questionnaire_type,
            phase=request.phase or "",
            query=query,
            language=request.language or "it",
        )
    learned_context = shared_response_memory.render_context(learned_responses)

    sections = [
        section
        for section in (
            graph_context,
            counselorbot_context,
            questionari_context,
            *(knowledge_blocks if knowledge_enabled else []),
            learned_context,
        )
        if section
    ]
    return (
        "\n\n".join(sections), strategy_ids, certified_ids, skills_blocks,
        reading_ids, recommendation_meta,
    )


PROMPT_COMPONENT_DEFAULTS = {
    "system_prompt": True,
    "step_prompt": True,
    "cognitive_factors": True,
    "affective_factors": True,
    "other_scores": True,
    "knowledge": True,
    "history": True,
    "counselor": True,
    "metadata": True,
    "profile": True,
    "student_booklet": True,
    "rag_counselorbot": False,
    "rag_competenzestrategiche": True,
    "rag_questionari": False,
    "approved_strategies": True,
    "certified_strategies": True,
    "shared_responses": True,
}


def prompt_component_config_key(questionnaire_type: str, step_id: str) -> str:
    q = re.sub(r"[^A-Za-z0-9_-]+", "-", (questionnaire_type or "GENERIC").strip().upper())
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", (step_id or "generic").strip())
    return f"prompt_components_{q}_{s}"


def prompt_meta_config_key(questionnaire_type: str, step_id: str | None = None) -> str:
    q = re.sub(r"[^A-Za-z0-9_-]+", "-", (questionnaire_type or "GENERIC").strip().upper())
    base = f"prompt_meta_{q}"
    if step_id:
        s = re.sub(r"[^A-Za-z0-9_-]+", "-", step_id.strip())
        return f"{base}_{s}"
    return base


def get_prompt_component_flags(db, questionnaire_type: str, step_id: str | None, *, advice_requested=False) -> dict:
    flags = dict(PROMPT_COMPONENT_DEFAULTS)
    flags["allowed_strategies"] = None
    if is_guided_chat(questionnaire_type, step_id):
        flags["rag_competenzestrategiche"] = False
        flags["rag_counselorbot"] = False
        flags["rag_questionari"] = False
    try:
        step = db.query(models.GuidedStep).filter(models.GuidedStep.id == step_id).first() if step_id else None
        if step and (_is_intro_step_mode(step.system_prompt_mode) or step.id in WELCOME_PHASE_IDS):
            flags.update({
                "cognitive_factors": False,
                "affective_factors": False,
                "other_scores": False,
                "knowledge": False,
                "rag_counselorbot": False,
                "rag_competenzestrategiche": False,
                "rag_questionari": False,
                "approved_strategies": False,
                "certified_strategies": False,
                "shared_responses": False,
            })
        if (questionnaire_type or "").upper() == "QSA":
            flags.update(prompt_config.qsa_component_defaults(step_id, advice_requested=advice_requested))
        key = prompt_component_config_key(questionnaire_type, step_id or "generic")
        row = db.query(models.Config).filter(models.Config.key == key).first()
        if row and row.value:
            saved = json.loads(row.value)
            if isinstance(saved, dict):
                if "scores" in saved:
                    flags["cognitive_factors"] = bool(saved["scores"])
                    flags["affective_factors"] = bool(saved["scores"])
                    flags["other_scores"] = bool(saved["scores"])
                for name in PROMPT_COMPONENT_DEFAULTS:
                    if name in saved:
                        flags[name] = bool(saved[name])
                if "allowed_strategies" in saved:
                    val = saved.get("allowed_strategies")
                    if isinstance(val, list):
                        flags["allowed_strategies"] = [str(x) for x in val]
    except Exception:
        pass
    return flags


def _default_certified_strategy_limit(
    step_mode: str | None,
    step_id: str | None = None,
    advice_requested: bool = False,
) -> int:
    mode = (step_mode or "").strip().lower()
    step = (step_id or "").strip().lower()
    if mode == STRATEGIES_STEP_MODE:
        return STRATEGIES_CANDIDATE_LIMIT
    if mode in _ANALYSIS_ONLY_MODES:
        # I passi sui fattori analizzano: la strategia arriva nel passo
        # «Strategie e consigli», anche se lo studente la chiede prima.
        return 0
    if step == QUESTIONS_STEP_ID:
        # Fase domande: nessuna proposta di iniziativa, ma una richiesta
        # esplicita ha risposta (C03).
        return STRATEGIES_CANDIDATE_LIMIT if advice_requested else 0
    if step in _NO_NEW_ADVICE_STEP_IDS:
        # Veto per step: la sintesi ricapitola, non introduce consigli nuovi,
        # nemmeno su richiesta esplicita.
        return 0
    if advice_requested:
        # Follow-up in cui lo studente chiede esplicitamente un consiglio: una
        # sola strategia certificata, cosi' la risposta resta tracciabile al
        # catalogo invece di essere improvvisata.
        return 1
    if mode in _CONVERSATIONAL_MODES:
        return 0
    return 1 if mode in _ADVICE_PROMPT_MODES else 0


def is_advice_follow_up(request) -> bool:
    """Turno di follow-up dentro uno step in cui lo studente chiede un consiglio.

    Un follow-up e' un messaggio libero dello studente su uno step gia' avviato:
    `phase` valorizzata, nessun prompt di step da eseguire e testo reale. La
    richiesta di consiglio la riconosce il classificatore delle skill."""
    if not str(getattr(request, "phase", "") or "").strip():
        return False
    return student_intent(request) == "advice"


def student_intent(request, step_mode: Optional[str] = None) -> str:
    """Intento del turno letto solo sul messaggio dello studente (C01).

    Il frontend e Telegram reinviano le istruzioni del passo insieme alla
    risposta: classificarle faceva leggere "reading or strategy" come una
    richiesta. Un turno tecnico (apertura del passo, messaggio interno) e'
    `guided`. Nel passo «Strategie e consigli» strategie e letture valgono
    sempre, salvo un'intenzione piu' specifica (confronto, chiarimento...)."""
    if getattr(request, "use_phase_prompt", False) or getattr(request, "internal_message", False):
        intent = "guided"
    else:
        clean = extract_clean_student_message(
            getattr(request, "message", None), getattr(request, "memory_message", None)
        )
        intent = skills_intents.classify(clean) if clean else ""
    if (step_mode or "").strip().lower() == STRATEGIES_STEP_MODE and intent in {"", "guided", "advice", "reading"}:
        return "strategies"
    return intent


def _coerce_certified_strategy_limit(value, default: int) -> int:
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(max(1, default), limit))


def get_prompt_component_options(
    db,
    questionnaire_type: str,
    step_id: str | None,
    step_mode: str | None = None,
    advice_requested: bool = False,
) -> dict:
    default_limit = _default_certified_strategy_limit(step_mode, step_id, advice_requested)
    options = {
        "certified_strategy_limit": default_limit,
        "allowed_strategies": None,
    }
    try:
        key = prompt_component_config_key(questionnaire_type, step_id or "generic")
        row = db.query(models.Config).filter(models.Config.key == key).first()
        if row and row.value:
            saved = json.loads(row.value)
            if isinstance(saved, dict):
                if "certified_strategy_limit" in saved:
                    options["certified_strategy_limit"] = _coerce_certified_strategy_limit(
                        saved.get("certified_strategy_limit"),
                        options["certified_strategy_limit"],
                    )
                if "allowed_strategies" in saved:
                    val = saved.get("allowed_strategies")
                    if isinstance(val, list):
                        options["allowed_strategies"] = [str(x) for x in val]
    except Exception:
        pass
    if default_limit == 0:
        options["certified_strategy_limit"] = 0
    return options


def previous_certified_strategy_ids(db, conversation_id: str | None) -> set[str]:
    """Strategie gia' recuperate nei turni completati della conversazione."""
    if not conversation_id:
        return set()
    rows = (
        db.query(models.Log.details)
        .filter(
            models.Log.conversation_id == conversation_id,
            models.Log.action == "chat_message",
        )
        .all()
    )
    seen: set[str] = set()
    for (details,) in rows:
        if not isinstance(details, dict):
            continue
        seen.update(
            str(item).strip()
            for item in (details.get("certified_strategy_ids") or [])
            if str(item).strip()
        )
    return seen


def _component_enabled(flags: dict[str, bool] | None, name: str) -> bool:
    if not flags:
        return True
    return bool(flags.get(name, True))


MAX_READING_CONTEXT_CHARS = 1800
# Blocchi `knowledge` delle skill che portano materiale verificato (catalogo
# letture, fonti pubbliche, referenti dell'istituto): le loro direttive dicono
# al modello di citare solo questo, quindi non devono mai restare fuori.
SKILL_SOURCE_MARKERS = ("[CERTIFIED_READINGS]", "[WEB_SOURCES]", "[REFERRALS]")
_SCORE_COMPONENT_RE = re.compile(r"\b([A-Z]{1,3}\d{1,2}r?)\b", re.IGNORECASE)


def filter_scores_by_components(scores_context: str, questionnaire_type: str, flags: dict[str, bool] | None) -> str:
    text = scores_context or ""
    if not text:
        return ""
    if not _is_strategy_questionnaire(questionnaire_type):
        return text if _component_enabled(flags, "other_scores") else ""
    allowed: tuple[str, ...] = tuple(
        prefix
        for enabled, prefix in (
            (_component_enabled(flags, "cognitive_factors"), "C"),
            (_component_enabled(flags, "affective_factors"), "A"),
        )
        if enabled
    )
    if not allowed:
        return ""
    lines: list[str] = []
    for line in text.splitlines():
        codes = [code.upper() for code in _SCORE_COMPONENT_RE.findall(line)]
        if not codes:
            if not lines:
                lines.append(line)
            continue
        if any(code.startswith(allowed) for code in codes):
            lines.append(line)
    return "\n".join(lines).strip()


def _scores_enabled(flags: dict[str, bool] | None, questionnaire_type: str) -> bool:
    if _is_strategy_questionnaire(questionnaire_type):
        return _component_enabled(flags, "cognitive_factors") or _component_enabled(flags, "affective_factors")
    return _component_enabled(flags, "other_scores")


def _instrument_meta_system_prompt(db, questionnaire_type: str, step_id: str | None = None, config_overrides=None) -> str:
    if not questionnaire_type:
        return ""
    def read(key):
        if config_overrides is not None and key in config_overrides:
            return str(config_overrides[key] or "").strip()
        row = db.query(models.Config).filter(models.Config.key == key).first()
        return str(row.value or "").strip() if row else ""
    try:
        if step_id:
            value = read(prompt_meta_config_key(questionnaire_type, step_id))
            if value:
                return value
        return read(prompt_meta_config_key(questionnaire_type))
    except Exception:
        return ""


def _reading_context(db, username: str, questionnaire_type: str, session_id: str) -> str:
    """«La mia lettura» di questo strumento: quella della sessione, altrimenti l'ultima dello stesso tipo."""
    if not username or not questionnaire_type:
        return ""
    row = db.query(models.ResultReading).filter(
        models.ResultReading.username == username,
        models.ResultReading.questionnaire_type == questionnaire_type,
    ).order_by(
        (models.ResultReading.session_id == session_id).desc(),
        models.ResultReading.updated_at.desc(),
        models.ResultReading.id.desc(),
    ).first()
    if row is None:
        return ""
    goals = db.query(models.PersonalGoal.title, models.PersonalGoal.status).join(
        models.GoalResourceLink, models.GoalResourceLink.goal_id == models.PersonalGoal.id,
    ).filter(
        models.PersonalGoal.username == username,
        models.GoalResourceLink.kind == "reading",
        models.GoalResourceLink.target_id == row.session_id,
        models.GoalResourceLink.role == "origin",
    ).order_by(models.PersonalGoal.id).limit(5).all()
    lines = ["## La mia lettura dello strumento"]
    for label, value in (("Punti di forza", ", ".join(row.strengths or [])),
                         ("Da far crescere", ", ".join(row.growth_areas or [])),
                         ("Cosa mi dice di me", (row.note or "").strip())):
        if value:
            lines.append(f"{label}: {value}")
    if goals:
        lines.append("Obiettivi nati da questa lettura: " + "; ".join(f"{title[:120]} ({status})" for title, status in goals))
    return "\n".join(lines)[:MAX_READING_CONTEXT_CHARS] if len(lines) > 1 else ""


def _idea_turns_used(db, session_id: str) -> int:
    """Scambi gia' fatti in questa sessione di Idea.

    Si contano i turni registrati, non le revisioni della mappa: un turno che
    non ha prodotto una patch e' comunque tempo speso, ed e' proprio quello che
    la durata deve tenere in conto.
    """
    try:
        return int(
            db.query(func.count(models.Log.id))
            .filter(
                models.Log.session_id == session_id,
                models.Log.questionnaire_type == IDEA_INSTRUMENT,
                models.Log.action == "chat_message",
            )
            .scalar()
            or 0
        )
    except Exception as exc:  # pragma: no cover - il passo non deve fermare la chat
        logger.debug("Conteggio turni Idea non riuscito: %s", exc)
        return 0


# Who speaks: step instructions can be written in the student's voice ("welcome me"),
# and weaker models otherwise continue them as the student.
ROLE_BLOCK = (
    "[ROLE] You are the counsellor ({{counselor_name}}). Every user message comes from the student "
    "(in a practice simulation, from a teacher playing the student). Instructions written as "
    "\"me\" or \"my\" are the student's requests to you. Always answer in your own voice as the "
    "counsellor: never write the student's lines, never speak as the student, never sign with "
    "the student's name."
)
# Sent when a turn carries no student text (e.g. the welcome), so the model answers
# instead of continuing the prompt.
OPENING_TURN = "(The student has just opened this step and is waiting for your message.)"
# Short step-entry signal (#60): the full step mandate stays once in the system
# prompt; the user turn only says the new step is the one to open. QPCS and IDEA
# used to repeat the whole mandate in the user turn as well.
STEP_TRANSITION_SIGNAL = (
    "[STEP TRANSITION] The student has moved on to the current guided step. "
    "Open that step now and follow its mandate in the system prompt. "
    "Do not answer, continue, or reopen the previous step's question."
)


def instruction_parts(request, system_prompt, step_instruction, persona, meta, component_flags):
    """Canonical editable instruction prefix, also used for context variants."""
    parts = []
    if step_instruction and _component_enabled(component_flags, "step_prompt"):
        parts.append(step_instruction)
    if persona and _component_enabled(component_flags, "counselor"):
        parts.append(persona.strip())
    if system_prompt and _component_enabled(component_flags, "system_prompt"):
        parts.append(system_prompt)
    if meta:
        parts.append("[META SYSTEM PROMPT]\n" + meta)
    return parts


def build_context_envelope(
    db,
    ai_service,
    request: ChatRequest,
    session_id: str,
    identity: dict,
    *,
    c_persona: str,
    counselor_name: Optional[str] = None,
    system_prompt: str,
    step_label: str,
    step_id: str | None = None,
    questionnaire_type: str,
    effective_message: str,
    step_instruction: str = "",
    model_scores_context: str,
    message_scores_context: str,
    knowledge_context: str,
    include_history: bool = True,
    include_session_memory: bool = True,
    include_profile: bool = True,
    include_scores_reference: bool = True,
    create_anonymous_code: bool = True,
    component_flags: dict[str, bool] | None = None,
    components: dict | None = None,
    skills_blocks: dict[str, list[str]] | None = None,
    config_overrides: dict[str, str] | None = None,
) -> tuple[str, str, list]:
    """Assembla l'envelope canonico della chat counselor (Fase 5):
    SYSTEM = [PERSONA] [SECTION] [STUDENT] [PROFILE] [KNOWLEDGE]
    MESSAGES = history (verbatim, Fase 3) + user corrente (scores scope-ati + msg).

    Unifica /chat e /chat/stream in un unico builder d'ordine fisso, valido per
    tutti e 7 gli strumenti. Risolve la sovrapposizione episodes/history/summary:
    la continuity è nella history, KNOWLEDGE è nel system, niente più prepend
    "CONTEXT OF PREVIOUS CONVERSATIONS" sul messaggio utente.

    Ritorna (system_prompt_final, full_message, history)."""
    from .prompt_contract import persona_context
    language = request.language or "it"
    c_persona = persona_context(c_persona, counselor_name)

    resolved_step_prompt = step_instruction
    if not resolved_step_prompt and getattr(request, "use_phase_prompt", False):
        resolved_step_prompt = effective_message

    # --- [SECTION] (già risolto e direttivato dal router) ---
    if not _component_enabled(component_flags, "system_prompt"):
        system_prompt = ""
    if not _component_enabled(component_flags, "step_prompt"):
        resolved_step_prompt = ""
    if not _scores_enabled(component_flags, questionnaire_type):
        message_scores_context = ""
        include_scores_reference = False
    if questionnaire_type == IDEA_INSTRUMENT:
        # Idea non ha punteggi. Una riga di contesto che li annuncia diventa un
        # nodo della mappa: il modello l'ha gia' presa per l'idea della persona.
        # Il filtro sta anche qui e non solo nel client perche' la mappa non deve
        # dipendere da chi manda il turno.
        message_scores_context = ""
        model_scores_context = ""
        include_scores_reference = False
    if not _component_enabled(component_flags, "knowledge"):
        knowledge_context = ""
    if not _component_enabled(component_flags, "profile"):
        include_profile = False
    if components is not None:
        components["system_prompt"] = system_prompt
        components["step_prompt"] = resolved_step_prompt
        components["knowledge"] = knowledge_context

    meta_system_prompt = _instrument_meta_system_prompt(db, questionnaire_type, step_id, config_overrides)
    parts_system = instruction_parts(request, system_prompt, resolved_step_prompt, c_persona, meta_system_prompt, component_flags)
    if components is not None:
        components["meta_system_prompt"] = meta_system_prompt
        components["instruction_prefix"] = "\n\n".join(parts_system).replace("{{counselor_name}}", counselor_name or "the counsellor")
    # Right after the editable instruction prefix (which must stay the start of the prompt).
    if not any(ROLE_BLOCK in p for p in parts_system):
        parts_system.append(ROLE_BLOCK)

    # Slot [SECTION] delle skill: predisposto, nessuna skill lo usa nel pilota.
    for block in (skills_blocks or {}).get("section", []):
        parts_system.append("[SECTION]\n" + block)

    # --- [STUDENT] dati studente da identity + stato sessione distillato ---
    student_lines: list[str] = []
    anon_code = None
    if create_anonymous_code:
        anon_code = code_for_identity(db, identity or {})
    else:
        username = ((identity or {}).get("username") or "").strip().lower()
        if username:
            existing_code = (
                db.query(models.AnonymousResearchCode.code)
                .filter(models.AnonymousResearchCode.username == username)
                .first()
            )
            anon_code = existing_code[0] if existing_code else None
    if anon_code:
        student_lines.append(f"- Codice ricerca anonimo: {anon_code}")
    if language:
        student_lines.append(f"- Lingua: {language}")
    if questionnaire_type:
        student_lines.append(f"- Questionario: {questionnaire_type}")
    if step_label:
        student_lines.append(f"- Step corrente: {step_label}")
    state = session_memory.get_student_state(session_id, touch=create_anonymous_code) if include_session_memory else {}
    if state:
        completed = state.get("completed_steps") or []
        if completed:
            student_lines.append(f"- Step completati: {', '.join(completed)}")
        goals = state.get("goals") or []
        if goals:
            student_lines.append(f"- Obiettivi dichiarati: {'; '.join(goals)}")
        prefs = state.get("preferences") or []
        if prefs:
            student_lines.append(f"- Preferenze: {'; '.join(prefs)}")
        notes = str(state.get("external_notes") or "").strip()
        if notes:
            student_lines.append(f"- Note condivise: {notes}")
    student_block = "\n".join(student_lines)
    if components is not None:
        components["metadata"] = student_block if _component_enabled(component_flags, "metadata") else ""
    if student_block and _component_enabled(component_flags, "metadata"):
        if not any("[STUDENT]" in p for p in parts_system):
            parts_system.append("[STUDENT]\n" + student_block)

    current_step = (
        db.query(models.GuidedStep).filter(models.GuidedStep.id == (step_id or request.phase)).first()
        if (step_id or request.phase) else None
    )
    if getattr(request, "mode", None) == FREE_CHAT_MODE and current_step is None:
        # Chat libera (#754): nessun percorso, quindi niente posizione ne' regole di avanzamento.
        guided_path = ""
    elif getattr(request, "guided_path", "complete") == "essential" and questionnaire_type in _ESSENTIAL_PATH_DESCRIPTIONS:
        from .qsa_essential import navigation_context
        guided_path = _ESSENTIAL_PATH_DESCRIPTIONS[questionnaire_type] + "\n" + navigation_context(request.phase)
    else:
        stage_progress = None
        if current_step is not None and stage_layout.stage_kind(current_step) == "free":
            stage_configs = {**(getattr(ai_service, "config", None) or {}), **(config_overrides or {})}
            if experimental_directives.is_enabled(stage_configs, "stage_choice"):
                stage_progress = stage_layout.stage_progress(
                    db, session_id, questionnaire_type, (identity or {}).get("username") or "",
                )
        guided_path = _guided_path_context(
            db, questionnaire_type, step_id or request.phase, language,
            full=_is_intro_step_mode(current_step.system_prompt_mode) if current_step else False,
            progress=stage_progress,
        )
    if components is not None:
        components["guided_path"] = guided_path if _component_enabled(component_flags, "metadata") else ""
    if guided_path and _component_enabled(component_flags, "metadata"):
        if not any("[GUIDED PATH]" in p for p in parts_system):
            parts_system.append("[GUIDED PATH]\n" + guided_path)

    # --- [PROFILE] modello discente (auto-dichiarato) + PUNTEGGI (riferimento) ---
    username_for_context = identity.get("username", "") if identity else ""
    from .goals import goals_context, practice_goals_context
    # Quale taccuino entra nel contesto: la scelta del docente (notebook_context
    # nella richiesta) vale solo se ha davvero il ruolo docente, riverificato
    # qui a ogni turno con lo stesso guard dell'API del taccuino (
    # get_current_plan_manager: admin, ricercatori, docenti): un cambio di
    # ruolo esce dal contesto senza rifare nulla. Per tutti gli altri vale il
    # default per strumento.
    requested_notebook = getattr(request, "notebook_context", None)
    user_is_plan_manager = is_plan_manager(identity)
    # Taccuino di prova: solo se del richiedente e attivo. Una richiesta di
    # prova non risolvibile (archiviato, eliminato, altrui) svuota il profilo
    # come "none": al posto della simulazione non entra mai un taccuino reale.
    practice_notebook = requested_practice_notebook(
        db, identity, requested_notebook, getattr(request, "practice_notebook_id", None),
    )
    if user_is_plan_manager and requested_notebook in ("teacher", "student", "none"):
        notebook_mode = requested_notebook
    elif user_is_plan_manager and requested_notebook == "practice":
        notebook_mode = "practice" if practice_notebook is not None else "none"
    else:
        inst = db.query(models.Instrument).filter(models.Instrument.code == questionnaire_type).first() if questionnaire_type else None
        if inst and inst.target_audience == "teacher":
            notebook_mode = "teacher"
        else:
            notebook_mode = DEFAULT_NOTEBOOK_CONTEXT.get(questionnaire_type, "student")
    is_docenza_chat = questionnaire_type == "OBIETTIVO_DOCENZA"
    is_teacher_notebook = notebook_mode == "teacher"
    is_practice_notebook = notebook_mode == "practice"
    if is_teacher_notebook:
        # Contesto docente: niente taccuino/portfolio/obiettivi dello studente
        # (che per il docente sono di un'altra persona, se esistono). Al loro
        # posto taccuino del docente e classi scelte per la conversazione.
        goal_context = ""
        profile_context = ""
        portfolio_context = ""
        class_context = ""
    elif notebook_mode in ("none", "practice"):
        # Profilo svuotato di proposito: il resto dell'envelope (history,
        # knowledge, skills...) non cambia. In prova il posto del taccuino lo
        # prende lo studente simulato, piu' sotto, con le sue classi alle
        # stesse condizioni di uno studente vero (condivisione attiva, mai Idea).
        goal_context = ""
        profile_context = ""
        portfolio_context = ""
        class_context = (
            class_context_for_practice(db, practice_notebook.owner_username, practice_notebook.group_ids)
            if notebook_mode == "practice" and include_profile and questionnaire_type != IDEA_INSTRUMENT
            else ""
        )
    else:
        goal_context = goals_context(db, username_for_context) if include_profile else ""
        profile_context = _learner_profile_context(db, username_for_context) if include_profile else ""
        portfolio_context = _portfolio_context(db, username_for_context) if include_profile else ""
        # Contesto classe: testo approvato dal docente, condiviso solo dove
        # lui l'ha attivato. Fuori da Idea, che costruisce il proprio contesto,
        # e da ogni turno che non usa il taccuino dello studente.
        class_context = (
            class_context_for_student(db, username_for_context)
            if include_profile and questionnaire_type != IDEA_INSTRUMENT
            else ""
        )
    # Punteggi: nel turno di analisi arrivano nel messaggio utente, nei follow-up
    # si recuperano da quelli persistiti e si scope-ano alla sezione corrente.
    persisted_scores = (
        ""
        if model_scores_context or not include_session_memory or not include_scores_reference
        else session_memory.get_scores(session_id, touch=create_anonymous_code)
    )
    if persisted_scores:
        scoped_scores = _scope_scores_to_codes(persisted_scores, _phase_factor_codes(db, request.phase))
        if scoped_scores:
            system_prompt_scores = _apply_scores_reference("", scoped_scores, language)
        else:
            system_prompt_scores = ""
    else:
        system_prompt_scores = ""
    profile_block = "\n\n".join(s for s in (profile_context, portfolio_context, goal_context, system_prompt_scores) if s)
    if is_teacher_notebook:
        # Sostituzione del blocco discente con quello docente, al posto giusto
        # dell'envelope: stesso slot [PROFILE], punteggi e portfolio restano
        # fuori di proposito. Le classi restano legate alla chat docenza:
        # group_ids e' riverificato a ogni turno, una condivisione revocata
        # esce dal contesto senza rifare la selezione. Con il componente
        # "profile" spento non entrano ne' il taccuino ne' le classi.
        profile_block = "\n\n".join(
            s for s in (
                teacher_notebook_context(db, username_for_context),
                teacher_groups_context(db, username_for_context, getattr(request, "group_ids", None)) if is_docenza_chat else "",
            ) if s
        ) if include_profile else ""
    if is_practice_notebook:
        # Studente simulato: il suo taccuino al posto di quello reale, i
        # punteggi della sessione restano (sono quelli che il docente usa
        # per la prova). Niente portfolio, obiettivi o classi del docente; gli
        # obiettivi del catalogo destinati a questo studente di prova si' (#905).
        profile_block = "\n\n".join(
            s for s in (
                practice_notebook_context(practice_notebook) if include_profile else "",
                practice_goals_context(db, practice_notebook) if include_profile else "",
                system_prompt_scores,
            ) if s
        )
    simulation_block = simulation_notice(language) if is_practice_notebook else ""
    if components is not None:
        components["simulation"] = simulation_block
        components["profile"] = profile_block
        components["cognitive_factors"] = filter_scores_by_components(message_scores_context, questionnaire_type, {"cognitive_factors": True, "affective_factors": False})
        components["affective_factors"] = filter_scores_by_components(message_scores_context, questionnaire_type, {"cognitive_factors": False, "affective_factors": True})
        components["other_scores"] = "" if _is_strategy_questionnaire(questionnaire_type) else message_scores_context
    # Avviso di simulazione: blocco a se', prima del profilo, fuori dalle
    # riduzioni dei livelli di contesto che accorciano [PROFILE].
    if simulation_block and not any("[SIMULATION]" in p for p in parts_system):
        parts_system.append("[SIMULATION]\n" + simulation_block)
    # startswith: the [SIMULATION] notice names [PROFILE] in its text.
    if profile_block and not any(p.startswith("[PROFILE]") for p in parts_system):
        parts_system.append("[PROFILE]\n" + profile_block)
    if class_context and not any("[CONTESTO CLASSE]" in p for p in parts_system):
        parts_system.append("[CONTESTO CLASSE]\n" + class_context)

    reading_context = _reading_context(db, username_for_context, questionnaire_type, session_id) if _component_enabled(component_flags, "student_booklet") and not is_docenza_chat and not is_practice_notebook else ""
    if components is not None:
        components["student_booklet"] = reading_context
    if reading_context and not any("[READING]" in p for p in parts_system):
        parts_system.append("[READING]\n" + reading_context)

    # --- [IDEA REFERENCE] documento privato scelto per questa sessione ---
    # Precede la mappa: [IDEA MAP] resta l'ultimo blocco operativo prima delle
    # direttive della skill e quindi continua a guidare la singola mossa.
    if questionnaire_type == IDEA_INSTRUMENT:
        idea_reference_block = reference_context_for(
            db, username_for_context, session_id,
        )
        if components is not None:
            components["idea_reference"] = idea_reference_block
        if idea_reference_block and not any("[IDEA REFERENCE]" in p for p in parts_system):
            parts_system.append("[IDEA REFERENCE]\n" + idea_reference_block)

    # --- [IDEA SOURCES] le fonti che la persona ha tenuto per questo ramo ---
    # Dopo il riferimento e prima della mappa: sono materiale, non la mossa da
    # fare. Solo quelle del ramo a fuoco, altrimenti il lavoro di un ramo si
    # porta dietro le letture di un altro.
    if questionnaire_type == IDEA_INSTRUMENT:
        idea_sources_block = idea_sources_context_for(
            db, username_for_context, session_id,
            focused_branch(db, username_for_context, session_id),
        )
        if components is not None:
            components["idea_sources"] = idea_sources_block
        if idea_sources_block and not any("[IDEA SOURCES]" in p for p in parts_system):
            parts_system.append("[IDEA SOURCES]\n" + idea_sources_block)

    # --- [IDEA MAP] la mappa che la sessione sta costruendo ---
    # Sta in fondo, vicino alle istruzioni della skill: e' la cosa su cui il
    # modello deve agire in questo turno, non uno sfondo.
    if questionnaire_type == IDEA_INSTRUMENT:
        idea_map_block = map_context_for(
            db, username_for_context, session_id,
            message=request.message or "", lang=language,
            turns_used=_idea_turns_used(db, session_id),
            budget=getattr(request, "idea_budget", None),
        )
        if components is not None:
            components["idea_map"] = idea_map_block
        if idea_map_block and not any("[IDEA MAP]" in p for p in parts_system):
            parts_system.append("[IDEA MAP]\n" + idea_map_block)

    # --- [KNOWLEDGE] grafo + strategie + certificate + votate (da _retrieved_context) ---
    if knowledge_context and not any("[KNOWLEDGE]" in p for p in parts_system):
        parts_system.append("[KNOWLEDGE]\n" + knowledge_context)

    # Una richiesta esplicita di letture, un dato puntuale o un referente puo'
    # usare il materiale verificato delle skill anche dove [KNOWLEDGE] resta
    # vuoto: gli step che tengono spento il RAG generale e Idea, che lo esclude
    # in `_retrieved_context` per lasciare il contesto alla mappa. Il filtro sul
    # marcatore impedisce a qualunque altro blocco knowledge di attraversare
    # il confine configurato dall'admin.
    if not _component_enabled(component_flags, "knowledge") or questionnaire_type == IDEA_INSTRUMENT:
        source_blocks = [
            block
            for block in (skills_blocks or {}).get("knowledge", [])
            if block.lstrip().startswith(SKILL_SOURCE_MARKERS)
        ]
        if source_blocks and not any("[KNOWLEDGE]" in p for p in parts_system):
            parts_system.append("[KNOWLEDGE]\n" + "\n\n".join(source_blocks))

    # Slot di coda delle skill: direttive che devono chiudere il system prompt.
    for block in (skills_blocks or {}).get("directive_tail", []):
        if block and not any(block.strip() in p for p in parts_system):
            parts_system.append(block)

    system_prompt_final = "\n\n".join(parts_system)
    if components is not None:
        components["counselor"] = (c_persona or "") if _component_enabled(component_flags, "counselor") else ""
    # Placeholder nome counselor: risolto dal campo counselors.name, usato sia nella
    # persona sia negli intro di sezione. Fallback neutro quando nessun counselor e'
    # selezionato, cosi' il letterale {{counselor_name}} non raggiunge mai il modello.
    system_prompt_final = system_prompt_final.replace(
        "{{counselor_name}}", (counselor_name or "the counsellor")
    )

    # --- MESSAGES: history verbatim + user corrente (scores scope-ati + msg) ---
    history = session_memory.get_transcript(session_id, touch=create_anonymous_code) if include_history and include_session_memory and _component_enabled(component_flags, "history") else []
    from .guided_explorations import branch_history
    exploration_id = getattr(getattr(request, "exploration", None), "id", None)
    if exploration_id and include_history and include_session_memory and _component_enabled(component_flags, "history"):
        history = session_memory.get_exploration_transcript(session_id, exploration_id, touch=create_anonymous_code)
    else:
        history = branch_history(history)
    clean_user_message = extract_clean_student_message(effective_message, getattr(request, "memory_message", None))
    if getattr(request, "use_phase_prompt", False):
        # QPCS è un dialogo riflessivo: all'ingresso di uno step il prompt di fase
        # finisce nel system e il turno utente sarebbe solo i punteggi. Così il
        # modello resta agganciato alla domanda aperta dell'area precedente nella
        # history (deriva/lag di uno step). Per le modalità QPCS mettiamo la
        # direttiva dello step ANCHE nel turno utente (segnale attuale, in coda),
        # così il modello passa in modo netto alla nuova area.
        # Idea (mode `idea-focus`) ha lo stesso lag, anzi peggiore: non avendo
        # punteggi il turno utente resterebbe vuoto, e il modello risponde alla
        # domanda ancora aperta dello step precedente mentre il turno porta già
        # l'etichetta del nuovo.
        if (getattr(request, "mode", "") or "").startswith(("qpcs-", "idea-")) and effective_message:
            signal_mode = str(
                (getattr(ai_service, "config", {}) or {}).get("step_transition_signal", "short")
            ).strip().lower()
            # The mandate can only be dropped from the user turn when the
            # assembled system prompt really carries it. Checking the user
            # message would only prove the duplication, not that the mandate
            # survives in the system prompt (step_prompt component enabled).
            mandate_in_system = bool(resolved_step_prompt) and resolved_step_prompt in system_prompt_final
            if signal_mode != "full" and mandate_in_system:
                full_message = (
                    f"{message_scores_context}\n\n{STEP_TRANSITION_SIGNAL}".strip()
                    if message_scores_context
                    else STEP_TRANSITION_SIGNAL
                )
            else:
                full_message = (
                    f"{message_scores_context}\n\n{effective_message}".strip()
                    if message_scores_context
                    else effective_message
                )
        else:
            full_message = message_scores_context
    else:
        if message_scores_context and clean_user_message:
            full_message = f"{message_scores_context}\n\nDOMANDA DELLO STUDENTE:\n{clean_user_message}"
        elif message_scores_context:
            full_message = message_scores_context
        else:
            full_message = clean_user_message
    if not (full_message or "").strip():
        full_message = OPENING_TURN
    if components is not None:
        components["history"] = history

    return system_prompt_final, full_message, history


def strip_markdown(text: str) -> str:
    """Remove markdown formatting for cleaner TTS"""
    text = re.sub(r'#{1,6}\s*', '', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'---+', '', text)
    text = re.sub(r'^[\-\*]\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# Le virgolette non chiudono una frase: un punto interrogativo al loro interno
# non deve diventare il confine dell'ultima frase. Gli apostrofi non contano.
_QUOTE_CLOSERS = {'"': '"', '\u201c': '\u201d', '\u00ab': '\u00bb', '`': '`'}
_SENTENCE_CLOSERS = '"\u201d\u00bb`)]}*_'


def _sentence_starts(text: str) -> list[int]:
    """Indici in cui inizia una frase, ignorando i terminatori dentro le virgolette.

    Una riga vuota separa due frasi anche senza punto (sintesi a paragrafi);
    un semplice a capo no, per non spezzare una frase mandata a capo.
    """
    starts = [0]
    open_quote: list[str] = []
    i = 0
    while i < len(text):
        char = text[i]
        if open_quote:
            if char == open_quote[-1]:
                open_quote.pop()
        elif char in _QUOTE_CLOSERS:
            open_quote.append(_QUOTE_CLOSERS[char])
        elif char == '\n':
            k = i
            while k < len(text) and text[k] in ' \t\r\n':
                k += 1
            if text[i:k].count('\n') >= 2:
                if k < len(text):
                    starts.append(k)
                i = k
                continue
        elif char in '.!?':
            j = i + 1
            while j < len(text) and text[j] in _SENTENCE_CLOSERS:
                j += 1
            if j >= len(text) or text[j].isspace():
                k = j
                while k < len(text) and text[k].isspace():
                    k += 1
                if k < len(text):
                    starts.append(k)
                i = k
                continue
        i += 1
    return starts


def strip_closing_question(text: str) -> str:
    """Toglie l'ultima frase solo se e' interrogativa; mai l'unica frase.

    Usata sui turni di trattenuta (sintesi/pausa) dietro `hold_no_question`:
    un punto interrogativo dentro una citazione o a meta' testo resta intatto.
    """
    if not text:
        return text
    core = text.rstrip()
    while core and core[-1] in _SENTENCE_CLOSERS:
        core = core[:-1].rstrip()
    if not core.endswith('?'):
        return text
    starts = _sentence_starts(text)
    if len(starts) < 2:
        return text
    head = text[:starts[-1]].rstrip()
    return head or text
