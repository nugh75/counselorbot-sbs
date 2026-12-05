"""Registry degli handler Python richiamabili da una skill.

Solo i nomi registrati qui sono accettati in `Skill.handler`: un nome
sconosciuto disattiva la skill invece di eseguire codice arbitrario.
Gli handler sono la meta' "codice" del modello ibrido: qui vivono il parsing
dei punteggi e le chiamate ai servizi di retrieval; le condizioni di
attivazione stanno invece in `conditions.py`, dichiarative.
"""
from __future__ import annotations

import logging
import re
from typing import Callable

from sqlalchemy import func

from .. import models, web_lookup
from ..certified_reading_service import certified_reading_memory
from ..certified_strategy_service import (
    certified_strategy_memory,
    factor_tokens,
    score_bands,
)
from ..orientation_referral_service import orientation_referral_memory
from ..reading_frame import frame as reading_frame
from ..reading_themes import themes_from_factors, themes_from_text
from ..referral_frame import frame as referral_frame
from ..referral_needs import needs_from_text
from ..referral_scope import institution_ids_for
from ..strategy_memory import APPROVED_STRATEGIES_CONFIG_KEY, strategy_memory
from .context import SkillContext, SkillOutput

logger = logging.getLogger(__name__)

_HANDLERS: dict[str, Callable[[SkillContext, dict], SkillOutput]] = {}


def handler(name: str):
    """Registra una funzione come handler invocabile da `Skill.handler`."""

    def decorator(fn: Callable[[SkillContext, dict], SkillOutput]):
        _HANDLERS[name] = fn
        return fn

    return decorator


def get_handler(name: str) -> Callable[[SkillContext, dict], SkillOutput] | None:
    return _HANDLERS.get(name)


def handler_names() -> list[str]:
    return sorted(_HANDLERS)


def compute_salient_factors(text: str) -> frozenset[str]:
    return frozenset(factor_tokens(text or ""))


def compute_score_bands(questionnaire_type: str, scores_context: str) -> dict[str, str]:
    return score_bands(questionnaire_type, scores_context)


# Compilazioni conservate per ogni strumento: l'ultima e la precedente, cosi'
# un confronto temporale (QSA di oggi vs QSA di prima) diventa possibile.
PROFILE_RESULTS_PER_INSTRUMENT = 2
# Tetto complessivo dei profili passati alla skill di confronto.
PROFILE_RESULTS_MAX = 8


def load_profile_results(
    db,
    session_id: str,
    username: str,
    language: str,
    questionnaire_type: str = "",
    per_instrument: int = PROFILE_RESULTS_PER_INSTRUMENT,
    limit: int = PROFILE_RESULTS_MAX,
    practice_notebook_id: int | None = None,
) -> tuple[dict, ...]:
    """Risultati con punteggi dello stesso utente: per ogni strumento l'ultima
    compilazione e le precedenti fino a `per_instrument`, cosi' il confronto puo'
    essere anche temporale. Lo strumento corrente viene per primo.

    In prova (`practice_notebook_id`, gia' verificato dal chiamante) il
    repertorio e' quello dello studente simulato, mai le compilazioni del
    docente."""
    if db is None:
        return ()
    owner = (username or "").strip()
    if practice_notebook_id is not None:
        rows = (
            db.query(models.TeacherPracticeResult)
            .filter(
                models.TeacherPracticeResult.notebook_id == practice_notebook_id,
                models.TeacherPracticeResult.owner_username == owner,
            )
            .order_by(models.TeacherPracticeResult.created_at.desc(), models.TeacherPracticeResult.id.desc())
            .all()
        )
        return _profile_entries(db, rows, language, questionnaire_type, per_instrument, limit, date_field="created_at")
    if not owner and session_id:
        current = db.query(models.QuestionnaireResult).filter(
            models.QuestionnaireResult.session_id == session_id
        ).first()
        owner = (current.username or "").strip() if current else ""
    if not owner:
        return ()

    rows = (
        db.query(models.QuestionnaireResult)
        .filter(func.lower(models.QuestionnaireResult.username) == owner.casefold())
        .order_by(models.QuestionnaireResult.submitted_at.desc(), models.QuestionnaireResult.id.desc())
        .all()
    )
    return _profile_entries(db, rows, language, questionnaire_type, per_instrument, limit)


def _profile_entries(db, rows, language, questionnaire_type, per_instrument, limit, date_field="submitted_at") -> tuple[dict, ...]:
    # `rows` e' gia' ordinato dal piu' recente: la posizione dentro lo strumento
    # e' quindi anche la sua eta' (0 = attuale, 1 = precedente).
    latest = []
    occurrences: dict[int, int] = {}
    per_type: dict[str, int] = {}
    for row in rows:
        qtype = str(row.questionnaire_type or "").strip()
        if not qtype or not isinstance(row.scores, dict) or not row.scores:
            continue
        key = qtype.upper()
        if key == 'QPCC':
            from ..qpcc import validate_scores
            try:
                validate_scores(row.scores)
            except ValueError:
                continue
        rank = per_type.get(key, 0)
        if rank >= max(1, per_instrument):
            continue
        per_type[key] = rank + 1
        occurrences[row.id] = rank
        latest.append(row)

    if not latest:
        return ()

    current = (questionnaire_type or "").strip().upper()
    latest.sort(key=lambda row: (
        0 if str(row.questionnaire_type or "").upper() == current else 1,
        occurrences[row.id],
    ))
    latest = latest[:max(1, limit)]

    factors = db.query(models.Factor).filter(
        models.Factor.instrument_code.in_([row.questionnaire_type for row in latest])
    ).all()
    labels = {}
    lang = (language or "it").lower()
    for factor in factors:
        label = getattr(factor, f"label_{lang}", None) or factor.label_it or factor.label_en or factor.code
        labels[(factor.instrument_code, factor.code)] = label

    from ..qpcc import names as qpcc_names
    labels.update({('QPCC', code): label for code, label in qpcc_names(lang).items()})
    return tuple({
        "questionnaire_type": row.questionnaire_type,
        # "current" = compilazione piu' recente di quello strumento, "previous"
        # (e oltre) = compilazioni anteriori dello stesso questionario.
        "occurrence": "current" if occurrences[row.id] == 0 else "previous",
        "occurrence_rank": occurrences[row.id],
        "submitted_at": getattr(row, date_field).date().isoformat() if getattr(row, date_field) else "",
        "scores": tuple(
            {
                "code": str(code),
                "label": labels.get((row.questionnaire_type, str(code)), str(code)),
                "value": value,
            }
            for code, value in row.scores.items()
            if isinstance(value, (int, float))
        ),
    } for row in latest)


def _allowed(entries: list[dict], allowed_ids) -> list[dict]:
    """Whitelist per step salvata dall'admin. `None` = nessuna whitelist."""
    if allowed_ids is None or not isinstance(allowed_ids, list):
        return entries
    allowed = {str(item).strip() for item in allowed_ids if str(item).strip()}
    return [entry for entry in entries if str(entry.get("id", "")).strip() in allowed]


def _match_meta(entries: list[dict]) -> dict[str, dict]:
    """Perche' ogni voce e' entrata, indicizzato per slug.

    Viaggia nel `meta` della skill fino alla sidebar: senza, il log delle
    raccomandazioni registra che cosa e' stato mostrato ma non su che base, e
    l'audit di domani non puo' ricostruirlo."""
    return {
        str(entry["id"]): {"matched_on": entry.get("matched_on") or []}
        for entry in entries
        if entry.get("id")
    }


@handler("certified_strategies")
def certified_strategies(ctx: SkillContext, params: dict) -> SkillOutput:
    """Strategie certificate dal catalogo DB, gate sui fattori e sul profilo."""
    limit = int(params.get("limit", 2) or 0)
    if limit <= 0:
        return SkillOutput(applicable=False, reason="consigli disabilitati per questo turno")
    entries = certified_strategy_memory.retrieve(
        ctx.db,
        questionnaire_type=ctx.questionnaire_type,
        scores_context=ctx.scores_context,
        # Il catalogo certificato usa la query arricchita di step e punteggi.
        query=ctx.step_query or ctx.query,
        language=ctx.language or "it",
        limit=limit,
        ai_service=ctx.ai_service,
        excluded_ids=set(params.get("excluded_strategy_ids") or []),
        allowed_ids=(
            set(params["allowed_strategies"])
            if isinstance(params.get("allowed_strategies"), list)
            else None
        ),
        channel=ctx.handler_options.get("model_channel", "grande"),
        message=ctx.message,
    )
    entries = _allowed(entries, params.get("allowed_strategies"))
    text = certified_strategy_memory.render_context(entries, ctx.language or "it")
    if not entries:
        return SkillOutput(applicable=False, reason="nessuna strategia certificata pertinente")
    return SkillOutput(
        text=text,
        ids=[entry["id"] for entry in entries],
        meta=_match_meta(entries),
        slot="knowledge",
    )


@handler("approved_strategies")
def approved_strategies(ctx: SkillContext, params: dict) -> SkillOutput:
    """Knowledge base Markdown delle strategie approvate (file o config DB)."""
    row = (
        ctx.db.query(models.Config)
        .filter(models.Config.key == APPROVED_STRATEGIES_CONFIG_KEY)
        .first()
    )
    entries = strategy_memory.retrieve(
        questionnaire_type=ctx.questionnaire_type,
        phase=ctx.step_id or "",
        query=ctx.query,
        language=ctx.language or "it",
        ai_service=ctx.ai_service,
        markdown_text=row.value if row else None,
    )
    entries = _allowed(entries, params.get("allowed_strategies"))
    text = strategy_memory.render_context(entries)
    if not entries:
        return SkillOutput(applicable=False, reason="nessuna strategia approvata pertinente")
    return SkillOutput(text=text, ids=[entry["id"] for entry in entries])


@handler("profile_comparison")
def profile_comparison(ctx: SkillContext, params: dict) -> SkillOutput:
    """Dati strutturati per un confronto, senza inventare profili mancanti."""
    if not ctx.component_flags.get("knowledge", True):
        return SkillOutput(applicable=False, reason="dati profilo disabilitati per questo turno")
    profiles = list(ctx.profile_results or ())
    lines = ["[COMPARABLE_PROFILES]"]
    if len(profiles) < 2:
        lines.append(
            f"Profili strutturati disponibili: {len(profiles)}. "
            "Non eseguire un confronto fittizio: chiedi quale secondo risultato confrontare."
        )
    repeated = sorted({
        str(profile.get("questionnaire_type", "")).upper()
        for profile in profiles
        if profile.get("occurrence") == "previous"
    })
    if repeated:
        lines.append(
            "Confronto temporale disponibile per: "
            f"{', '.join(repeated)}. Per questi strumenti confronta la compilazione "
            "attuale con quella precedente dello stesso questionario."
        )
    for profile in profiles[:PROFILE_RESULTS_MAX]:
        date = f" ({profile.get('submitted_at')})" if profile.get("submitted_at") else ""
        occurrence = "precedente" if profile.get("occurrence") == "previous" else "attuale"
        lines.append(
            f"## {profile.get('questionnaire_type', 'Profilo')}{date} "
            f"— compilazione {occurrence}"
        )
        for score in profile.get("scores", ()):
            lines.append(f"- {score['code']} ({score['label']}): {score['value']}")
    return SkillOutput(text="\n".join(lines), slot="knowledge")


# Un titolo utile ha lettere e non e' un hash o un identificatore di chunk.
_HASHLIKE_TITLE = re.compile(r"^[0-9a-f]{6,}$")


def _identifiable_source(entry) -> bool:
    """Vero se la fonte ha titolo e documento realmente citabili."""
    title = str((entry or {}).get("title") or "").strip()
    source = str((entry or {}).get("source") or "").strip()
    if not title or not source:
        return False
    if sum(1 for char in title if char.isalpha()) < 4:
        return False
    return not _HASHLIKE_TITLE.match(title.casefold().replace(" ", ""))


def _config_true(db, key: str) -> bool:
    row = db.query(models.Config).filter(models.Config.key == key).first()
    return str(getattr(row, "value", "false")).strip().lower() in ("1", "true", "yes", "on")


def _certified_readings_block(ctx: SkillContext, params: dict) -> tuple[str, list[dict]]:
    """Voci del catalogo approvato pertinenti al turno.

    Ritorna (blocco di testo, voci renderizzate): gli slug delle voci servono
    alla sidebar persistente per registrare cosa e' stato mostrato.

    I temi nominati dallo studente contano doppio: aprono il gate e sono gli
    unici che sbloccano il materiale marcato sensibile."""
    if ctx.db is None:
        return "", []
    explicit = themes_from_text(ctx.message)
    implicit = themes_from_text(ctx.step_query or ctx.query) | themes_from_factors(ctx.salient_factors)
    allow_sensitive = _config_true(ctx.db, "readings_allow_sensitive")
    entries = certified_reading_memory.retrieve(
        ctx.db,
        themes=implicit,
        explicit_themes=explicit,
        factor_codes=ctx.salient_factors,
        questionnaire_type=ctx.questionnaire_type,
        language=ctx.language or "it",
        query=(ctx.message or ctx.step_query or ctx.query),
        limit=int(params.get("catalog_limit", 2) or 2),
        ai_service=ctx.ai_service,
        allow_sensitive=allow_sensitive,
        audience_band=ctx.audience_band,
        excluded_ids=params.get("excluded_reading_ids") or (),
    )
    language = ctx.language or "it"
    block = certified_reading_memory.render_context(entries, language)
    if block and ctx.audience_band is None and any(entry.get("audience") for entry in entries):
        # Senza fascia nota il filtro non ha potuto lavorare: la decisione passa
        # al turno, chiedendo allo studente a che punto degli studi si trova.
        block += "\n" + reading_frame(language)["ask_audience"]
    return block, entries


@handler("reading_sources")
def reading_sources(ctx: SkillContext, params: dict) -> SkillOutput:
    """Materiale citabile nel turno: il catalogo approvato di letture e film,
    piu' la whitelist dei documenti realmente recuperati. Il divieto di inventare
    riferimenti diventa cosi' un filtro, non solo una direttiva al modello."""
    limit = int(params.get("limit", 6) or 6)
    entries: list[tuple[str, str]] = []
    seen: set[str] = set()
    # Con le fonti disattivate per questo turno nessun riferimento e' citabile:
    # vale come assenza, non come licenza di citare a memoria.
    sources = ctx.knowledge_sources if ctx.component_flags.get("knowledge", True) else ()
    for item in sources or ():
        if not _identifiable_source(item):
            continue
        source = str(item.get("source")).strip()
        if source in seen:
            continue
        seen.add(source)
        entries.append((str(item.get("title")).strip(), source))
        if len(entries) >= limit:
            break

    catalog, catalog_entries = _certified_readings_block(ctx, params)
    # Slug delle voci di catalogo: identificatori del materiale raccomandato,
    # usati dalla sidebar persistente per la non-ripetizione.
    catalog_ids = [str(entry.get("id")) for entry in catalog_entries if entry.get("id")]

    if not entries:
        if catalog:
            # Nessun documento recuperato, ma il catalogo approvato ha qualcosa:
            # e' materiale citabile a pieno titolo, va nello slot dei dati.
            return SkillOutput(
                text=catalog,
                ids=catalog_ids,
                meta=_match_meta(catalog_entries),
                slot="knowledge",
            )
        # L'assenza e' una direttiva, non un dato: resta nello slot della skill
        # cosi' raggiunge il modello anche quando [KNOWLEDGE] non viene composto.
        return SkillOutput(text=reading_frame(ctx.language or "it")["no_sources"])

    lines = [
        "[READING_SOURCES]",
        reading_frame(ctx.language or "it")["sources_intro"],
    ]
    lines.extend(f"- {title} ({source})" for title, source in entries)
    text = "\n".join(lines)
    if catalog:
        text = f"{catalog}\n\n{text}"
    return SkillOutput(
        text=text,
        # Gli ids sono gli slug del catalogo certificato: le URL delle fonti
        # RAG restano nel testo e non servono come identificatori a valle.
        ids=catalog_ids,
        meta=_match_meta(catalog_entries),
        slot="knowledge",
    )


# Rete dentro un turno di chat: un budget stretto e dichiarato. Il contatore vive
# nel processo, quindi si azzera al riavvio: e' un tetto di cortesia verso le
# fonti, non un controllo di sicurezza.
WEB_LOOKUP_MAX_PER_SESSION = 5
_web_lookup_calls: dict[str, int] = {}


@handler("web_lookup_sources")
def web_lookup_sources(ctx: SkillContext, params: dict) -> SkillOutput:
    """Estratti da fonti pubbliche affidabili per una domanda fattuale.

    Porta informazione, non raccomandazioni: le opere consigliabili restano
    quelle del catalogo certificato. Spenta per default (`web_lookup_enabled`),
    esce solo con l'entita' cercata, mai col messaggio grezzo dello studente.
    """
    if ctx.db is None:
        return SkillOutput(applicable=False, reason="nessun database")
    if not _config_true(ctx.db, "web_lookup_enabled"):
        return SkillOutput(applicable=False, reason="web_lookup_enabled spenta")

    query = web_lookup.scrub_query(ctx.message)
    if len(query) < 3:
        return SkillOutput(applicable=False, reason="nessuna entita' da cercare")

    session = ctx.session_id or "anon"
    if _web_lookup_calls.get(session, 0) >= WEB_LOOKUP_MAX_PER_SESSION:
        return SkillOutput(applicable=False, reason="budget di consultazioni esaurito per la sessione")
    if len(_web_lookup_calls) > 5000:
        _web_lookup_calls.clear()
    _web_lookup_calls[session] = _web_lookup_calls.get(session, 0) + 1

    sources = params.get("sources") or list(web_lookup.SOURCES)
    results = web_lookup.cached_lookup(
        ctx.db, query,
        sources=[str(s) for s in sources],
        lang=ctx.language or "it",
        limit=int(params.get("limit", 1) or 1),
    )
    if not results:
        return SkillOutput(
            text=(
                "Nessuna fonte affidabile ha una voce per questa domanda: dillo "
                "in una riga, non rispondere a memoria e non citare titoli o link."
            ),
        )
    return SkillOutput(
        text=web_lookup.render_block(results),
        ids=[item.url for item in results],
        slot="knowledge",
    )


@handler("orientation_referrals")
def orientation_referrals(ctx: SkillContext, params: dict) -> SkillOutput:
    """Figure ed eventi di orientamento del proprio istituto.

    Il modello riceve righe certificate, mai la scuola dello studente: il nome
    dell'istituto e' quasi-identificante e resta fuori dal prompt. Quando lo
    studente non nomina un bisogno specifico il filtro si spegne — l'intent ha
    gia' fatto da gate — ma una riga senza bisogni non entra comunque.
    """
    if ctx.db is None:
        return SkillOutput(applicable=False, reason="nessun database")

    needs = needs_from_text(ctx.message or ctx.query)
    institution_ids = institution_ids_for(ctx.db, ctx.session_username or "")
    language = ctx.language or "it"

    referrals = orientation_referral_memory.retrieve_referrals(
        ctx.db,
        needs=needs,
        institution_ids=institution_ids,
        audience_band=ctx.audience_band,
        questionnaire_type=ctx.questionnaire_type,
        language=language,
        limit=int(params.get("limit_referrals", 2) or 0),
    )
    events = orientation_referral_memory.retrieve_events(
        ctx.db,
        needs=needs,
        institution_ids=institution_ids,
        audience_band=ctx.audience_band,
        language=language,
        limit=int(params.get("limit_events", 2) or 0),
    )
    if not referrals and not events:
        # L'assenza e' una direttiva, non un dato: resta nello slot della skill
        # cosi' raggiunge il modello anche senza blocco [KNOWLEDGE].
        return SkillOutput(text=referral_frame(language)["empty"])

    return SkillOutput(
        text=orientation_referral_memory.render_context(referrals, events, language),
        ids=[entry["id"] for entry in (*referrals, *events)],
        slot="knowledge",
    )
