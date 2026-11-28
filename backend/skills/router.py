"""Selezione delle skill: regole prima, LLM solo sul residuo.

Le skill `always` e `support` passano sempre. Le `primary` sono comportamenti
alternativi: ne passa al massimo una, anche quando sono soltanto due, salvo nel
passo «Strategie e consigli», dove consigli e letture vanno insieme. Le vecchie
`optional` mantengono il comportamento a soglia per compatibilita'.
Qualunque problema (servizio assente, timeout, risposta non parsabile) degrada
sul fallback deterministico: prime K per sort_order.
"""
from __future__ import annotations

import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from .context import SkillContext
from .registry import SkillBinding

logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = (
    "Sei un selettore di strumenti. Ricevi un elenco di skill con identificatore "
    "e descrizione, piu' il messaggio di uno studente. Scegli SOLO le skill "
    "davvero pertinenti a quel messaggio. Rispondi esclusivamente con un array "
    "JSON di identificatori, senza testo attorno. Se nessuna e' pertinente, "
    "rispondi []."
)

_JSON_ARRAY_RE = re.compile(r"\[[^\]]*\]", re.DOTALL)


def select(candidates: list[SkillBinding], ctx: SkillContext) -> tuple[list[SkillBinding], list[dict]]:
    """Ritorna (skill selezionate, voci di trace del router)."""
    if not candidates:
        return [], []

    structural = [b for b in candidates if b.skill.routing in {"always", "support"}]
    primary = [b for b in candidates if b.skill.routing == "primary"]
    optional = [b for b in candidates if b.skill.routing not in {"always", "support", "primary"}]

    trace = []
    # Nel passo «Strategie e consigli» strategie e letture sono lo stesso
    # comportamento: passano entrambe, senza scegliere (#749).
    if ctx.intent == "strategies":
        selected_primary = primary
    else:
        selected_primary, primary_trace = _choose(primary, 1, ctx, "primary")
        if primary_trace:
            trace.append(primary_trace)

    from .engine import _config_int

    threshold = _config_int(ctx.db, "skills_router_threshold", 3)
    selected_optional, optional_trace = _choose(optional, threshold, ctx, "optional")
    if optional_trace:
        trace.append(optional_trace)
    return structural + selected_primary + selected_optional, trace


def _choose(group: list[SkillBinding], limit: int, ctx: SkillContext, label: str):
    """Sceglie senza chiamare il modello quando la scelta è già decisa.

    Un solo candidato è per forza quello giusto, e un gruppo che entra tutto nel
    limite non richiede una scelta. Solo oltre il limite il modello può cambiare
    l'esito: allora si chiama, e un guasto degrada sul fallback deterministico.
    Un limite a 0 non ammette opzionali: nessuna skill e nessuna chiamata.
    """
    if limit <= 0:
        return [], None
    if len(group) <= limit:
        return group, None
    fallback = sorted(group, key=lambda b: (b.sort_order, b.slug))[:limit]
    chosen = _llm_select(group, ctx, limit)
    if chosen is None:
        return fallback, {"router": "fallback", "group": label, "chosen": [b.slug for b in fallback]}
    return chosen, {"router": "llm", "group": label, "chosen": [b.slug for b in chosen]}


def _llm_select(optional: list[SkillBinding], ctx: SkillContext, limit: int) -> list[SkillBinding] | None:
    """`None` segnala al chiamante di usare il fallback deterministico."""
    if ctx.ai_service is None:
        return None

    from .engine import _config_int, _config_value

    catalogue = "\n".join(f"- {b.slug}: {(b.skill.description or b.skill.name or '').strip()}" for b in optional)
    user_message = (
        f"MESSAGGIO DELLO STUDENTE:\n{(ctx.message or '').strip()[:800]}\n\n"
        f"STEP CORRENTE: {ctx.step_id or 'nessuno'} ({ctx.step_mode or 'n/d'})\n\n"
        f"SKILL DISPONIBILI:\n{catalogue}\n\n"
        f"Scegli al massimo {limit} identificatori."
    )

    pool = None
    try:
        provider = ctx.ai_service.config.get("active_provider", "openai")
        model = _config_value(ctx.db, "skills_router_model", "") or ctx.ai_service.config.get("model_name", "")
        timeout_s = _config_int(ctx.db, "skills_router_timeout_s", 6)
        pool = ThreadPoolExecutor(max_workers=1)
        future = pool.submit(
            ctx.ai_service.call_model,
            provider=provider,
            model=model,
            user_message=user_message,
            system_prompt=ROUTER_SYSTEM_PROMPT,
            max_tokens=200,
        )
        try:
            reply = future.result(timeout=timeout_s)
        except FutureTimeout:
            logger.warning("Router skill: timeout dopo %ss, uso il fallback", timeout_s)
            future.cancel()
            pool.shutdown(wait=False, cancel_futures=True)
            pool = None
            return None
    except Exception as exc:
        logger.warning("Router skill non disponibile, uso il fallback: %s", exc)
        return None
    finally:
        if pool is not None:
            pool.shutdown(wait=True)

    slugs = _parse_slugs(reply)
    if slugs is None:
        logger.warning("Router skill: risposta non parsabile, uso il fallback")
        return None

    by_slug = {b.slug: b for b in optional}
    chosen = [by_slug[slug] for slug in slugs if slug in by_slug]
    return chosen[:limit]


def _parse_slugs(reply) -> list[str] | None:
    if not isinstance(reply, str):
        return None
    match = _JSON_ARRAY_RE.search(reply)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except (TypeError, ValueError):
        return None
    if not isinstance(data, list):
        return None
    return [str(item).strip() for item in data if str(item).strip()]
