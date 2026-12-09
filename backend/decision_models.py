"""Client minimo per i modelli decisionali locali (Ollama System One).

`ask` manda domande strutturate (es. una Choice) a `<ollama>/v1/systemone` e
restituisce le risposte, oppure `None` su qualsiasi errore: chi chiama ripiega
sul comportamento di sempre, la chat non vede mai un'eccezione.
"""
from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

CONFIG_DEFINITIONS = [
    ("decision_model", "d1", "Modello decisionale Ollama (System One) usato per scegliere le strategie certificate sul canale locale."),
    ("decision_timeout_seconds", "2", "Timeout in secondi della chiamata al modello decisionale; scaduto, resta l'ordinamento di sempre."),
    ("decision_strategy_ranking", "false", "Se true, sul canale locale (Ollama, llama.cpp) le strategie certificate sono ordinate dal modello decisionale. Il canale grande resta invariato."),
]


def enabled(config: dict) -> bool:
    return str(config.get("decision_strategy_ranking", "false")).strip().lower() == "true"


def ask(config: dict, questions: dict, state: dict) -> dict | None:
    base = (config.get("ollama_ip") or "http://localhost:11434").rstrip("/")
    try:
        response = httpx.post(
            f"{base}/v1/systemone",
            json={"model": config.get("decision_model") or "d1", "state": state, "questions": questions},
            timeout=float(config.get("decision_timeout_seconds") or 2),
        )
        response.raise_for_status()
        answers = response.json()["answers"]
        return answers if isinstance(answers, dict) else None
    except Exception as exc:  # noqa: BLE001 - ogni errore vale "nessuna decisione"
        logger.warning("Modello decisionale non disponibile: %s", exc)
        return None
