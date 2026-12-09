"""Tappe a scelta (F4, #1162): quali tappe di un percorso sono libere.

Nessuna migrazione: gli id vivono nel codice (D7a). Solo QSA e QSAr partono
libere (D9a); ogni altro strumento resta lineare. Una tappa «libera» legge il
proprio gruppo di fattori senza usare ciò che è emerso nelle altre, quindi lo
studente può sceglierne l'ordine. Le letture del profilo restano apertura fissa
(D5a) e la sintesi resta chiusura fissa.

Il progresso (fatte/mancanti) si ricava dai log della chat: una tappa è coperta
quando nella sessione c'è almeno un messaggio dello studente in quella fase,
esclusi gli approfondimenti. È la stessa evidenza che legge la sintesi, quindi
«coperta» e «usabile nella sintesi» coincidono.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from . import models

# Ordine di fabbrica delle tappe: serve per elencare coperte e mancanti.
OPENING_ORDER: dict[str, tuple[str, ...]] = {
    "QSA": ("intro", "cognitive", "affective"),
    "QSAR": ("qsar-intro", "qsar-cognitive", "qsar-affective"),
}
FREE_ORDER: dict[str, tuple[str, ...]] = {
    "QSA": (
        "sl-elaboration",
        "sl-selfcontrol",
        "sl-motivation",
        "sl-emotions",
        "sl-attribution",
        "sl-social",
    ),
    "QSAR": (
        "qsar-processing",
        "qsar-selfcontrol",
        "qsar-motivation",
        "qsar-emotions",
        "qsar-attributions",
    ),
}
CLOSING_ORDER: dict[str, tuple[str, ...]] = {
    "QSA": ("sl-synthesis", "sl-strategies"),
    "QSAR": ("qsar-synthesis", "qsar-strategies"),
}


def _norm(questionnaire_type: str | None) -> str:
    return (questionnaire_type or "").strip().upper()


def is_free_order(questionnaire_type: str | None) -> bool:
    return _norm(questionnaire_type) in FREE_ORDER


def free_stage_ids(questionnaire_type: str | None) -> frozenset[str]:
    """Gli id del blocco a scelta, o insieme vuoto per i percorsi lineari."""
    return frozenset(FREE_ORDER.get(_norm(questionnaire_type), ()))


def stage_kind(step) -> str:
    """«opening» | «free» | «closing» per un percorso libero, «linear» altrove.

    `step` è una riga GuidedStep (o qualunque oggetto con `id` e
    `questionnaire_type`). Un passo aggiunto a mano dall'admin non è in nessuno
    degli elenchi, quindi resta fisso (comportamento prudente, D7a).
    """
    qtype = _norm(getattr(step, "questionnaire_type", None))
    step_id = getattr(step, "id", None) or ""
    if qtype not in FREE_ORDER:
        return "linear"
    if step_id in OPENING_ORDER[qtype]:
        return "opening"
    if step_id in FREE_ORDER[qtype]:
        return "free"
    if step_id in CLOSING_ORDER[qtype]:
        return "closing"
    return "linear"


def stage_labels(db: Session | None, step_ids: list[str], language: str | None) -> list[str]:
    """Etichette nella lingua della risposta per gli id dati, nello stesso ordine.

    Gli id sono unici tra gli strumenti (chiave primaria), quindi non serve
    filtrare per questionnaire_type e non si perde il casing di QSAr.
    """
    if not db or not step_ids:
        return []
    from .guided_step_label_i18n import resolve_step_label

    rows = db.query(models.GuidedStep).filter(models.GuidedStep.id.in_(list(step_ids))).all()
    by_id = {row.id: row for row in rows}
    return [resolve_step_label(by_id[step_id], language or "it")
            for step_id in step_ids if step_id in by_id]


@dataclass(frozen=True)
class StageProgress:
    covered: list[str]
    missing: list[str]
    current: str | None


def stage_progress(
    db: Session | None,
    session_id: str | None,
    questionnaire_type: str | None,
    username: str | None,
) -> StageProgress:
    """Tappe fatte e mancanti di una sessione, lette dai log dello studente."""
    qtype = _norm(questionnaire_type)
    order = FREE_ORDER.get(qtype, ())
    if not db or not session_id or not order:
        return StageProgress([], [], None)

    query = db.query(models.Log.phase).filter(
        models.Log.session_id == session_id,
        models.Log.action == "chat_message",
        models.Log.details["exploration"].as_string().is_(None),
    )
    if username:
        query = query.filter(models.Log.username == username)
    else:
        query = query.filter(models.Log.username.is_(None))

    seen = [row[0] for row in query.order_by(models.Log.id).all() if row[0]]
    free = set(order)
    covered_set = free.intersection(seen)
    covered = [step_id for step_id in order if step_id in covered_set]
    missing = [step_id for step_id in order if step_id not in covered_set]
    return StageProgress(covered, missing, seen[-1] if seen else None)
