"""Client minimo per i modelli decisionali locali (Ollama System One).

`ask` manda domande strutturate (es. una Choice) a `<ollama>/v1/systemone` e
restituisce le risposte, oppure `None` su qualsiasi errore: chi chiama ripiega
sul comportamento di sempre, la chat non vede mai un'eccezione.
"""
from __future__ import annotations

import logging
import time

import httpx

logger = logging.getLogger(__name__)

CONFIG_DEFINITIONS = [
    ("decision_model", "tev1:4b-q4_K_M", "Modello decisionale Ollama (System One) usato per scegliere le strategie certificate sul canale locale. Stesso modello della lettura: uno solo in memoria."),
    ("decision_timeout_seconds", "2", "Timeout in secondi della chiamata al modello decisionale; scaduto, resta l'ordinamento di sempre."),
    ("decision_strategy_ranking", "false", "Se true, sul canale locale (Ollama, llama.cpp) le strategie certificate sono ordinate dal modello decisionale. Il canale grande resta invariato."),
    ("decision_message_reading", "false", "Se true, sul canale locale (Ollama, llama.cpp) il modello decisionale legge il messaggio dello studente e aggiunge al turno fino a 3 istruzioni brevi. Il canale grande resta invariato."),
    ("decision_reading_model", "tev1:4b-q4_K_M", "Modello decisionale Ollama (System One) usato per leggere il messaggio dello studente sul canale locale."),
    ("decision_keep_alive", "30m", "Permanenza in memoria del modello decisionale dopo ogni chiamata (keep_alive di Ollama, es. 30m, 1h, -1 = sempre)."),
    ("local_counselor_prewarm", "false", "Se true, all'apertura di uno strumento si carica in sottofondo anche il modello Ollama del counselor. Rischio: con counselor diversi su modelli grandi, i modelli si scacciano a vicenda dalla GPU."),
]
DEFAULT_MODEL = "tev1:4b-q4_K_M"
PREWARM_INTERVAL_SECONDS = 60


def enabled(config: dict) -> bool:
    return str(config.get("decision_strategy_ranking", "false")).strip().lower() == "true"


def _base(config: dict) -> str:
    return (config.get("ollama_ip") or "http://localhost:11434").rstrip("/")


def ask(config: dict, questions: dict, state: dict, model: str | None = None) -> dict | None:
    try:
        response = httpx.post(
            f"{_base(config)}/v1/systemone",
            json={"model": model or config.get("decision_model") or DEFAULT_MODEL, "state": state, "questions": questions,
                  "keep_alive": config.get("decision_keep_alive") or "30m"},
            timeout=float(config.get("decision_timeout_seconds") or 2),
        )
        response.raise_for_status()
        answers = response.json()["answers"]
        return answers if isinstance(answers, dict) else None
    except Exception as exc:  # noqa: BLE001 - ogni errore vale "nessuna decisione"
        logger.warning("Modello decisionale non disponibile: %s", exc)
        return None


# Lettura del messaggio (solo canale locale). Domande, soglie e istruzioni sono
# nella pagina di revisione docs/prompts/lettura-messaggio-locale.md.
READING_QUESTIONS = {
    "distress": {"type": "noul", "instructions": "Does the student in `student_message` say they feel bad, anxious, afraid, stupid, sad or overwhelmed?"},
    "refuses": {"type": "noul", "instructions": "Does `student_message` refuse to talk about the topic or ask to skip it?"},
    "meaning": {"type": "noul", "instructions": "Does `student_message` ask what a word, a factor, a score or a phrase used by the counselor means?"},
    "advice": {"type": "noul", "instructions": "Does `student_message` ask what to do in practice, or how to do something, to improve or solve a problem?"},
    "move_on": {"type": "noul", "instructions": "Does `student_message` ask to start, continue or move on to the next part?"},
    "gender": {"type": "choice", "instructions": "When the student in `student_message` refers to themselves with gendered Italian forms (e.g. 'stanca'/'stanco', 'confusa'/'confuso'), which gender do they use?",
               "criteria": {"f": "Feminine forms.", "m": "Masculine forms.", "u": "No gendered self-reference, or unclear."}},
}
READING_THRESHOLD = 0.5
GENDER_THRESHOLD = 0.8
MAX_READING_INSTRUCTIONS = 3
# Priorita': distress > refuses > meaning > advice > genere. move_on e' solo registrato.
READING_INSTRUCTIONS = {
    "distress": "The student says they feel bad: first acknowledge how they feel, in one sentence.",
    "refuses": "The student declines this topic: accept it without insisting, sum up in one sentence, then offer the next step or another topic.",
    "meaning": "The student asks what a term means: explain it in plain words with an everyday example, then ask if it is clear.",
    "advice": "The student asks for practical advice: acknowledge the request and give at most one hint; real advice comes in its dedicated step.",
    "gender_f": "The student uses feminine forms for themselves: use the feminine when addressing them.",
    "gender_m": "The student uses masculine forms for themselves: use the masculine when addressing them.",
    "gender_neutral": "Address the student with gender-neutral wording; never slash forms such as 'pronto/a'.",
}


def reading_enabled(config: dict) -> bool:
    return str(config.get("decision_message_reading", "false")).strip().lower() == "true"


def _noul(answer) -> float:
    value = answer.get("noul") if isinstance(answer, dict) else None
    return float(value) if isinstance(value, (int, float)) else 0.0


def reading_instructions(answers: dict, step_kind: str) -> list[str]:
    """Chiavi di READING_INSTRUCTIONS per priorita', al massimo 3."""
    keys = [key for key in ("distress", "refuses", "meaning") if _noul(answers.get(key)) >= READING_THRESHOLD]
    if step_kind != "advice" and _noul(answers.get("advice")) >= READING_THRESHOLD:
        keys.append("advice")
    gender = answers.get("gender")
    probabilities = (gender.get("probabilities") if isinstance(gender, dict) else None) or {}
    found = next((g for g in ("f", "m")
                  if isinstance(probabilities.get(g), (int, float)) and probabilities[g] >= GENDER_THRESHOLD), None)
    keys.append(f"gender_{found}" if found else "gender_neutral")
    return keys[:MAX_READING_INSTRUCTIONS]


def read_message(config: dict, counselor_last_message: str, student_message: str, step_kind: str) -> dict:
    """Una richiesta System One sul messaggio. Client None = nessuna istruzione, turno di sempre."""
    started = time.monotonic()
    answers = ask(
        config, READING_QUESTIONS,
        {"counselor_last_message": (counselor_last_message or "")[-600:], "student_message": student_message},
        model=config.get("decision_reading_model") or DEFAULT_MODEL,
    )
    keys = reading_instructions(answers, step_kind) if answers else []
    return {
        "reading": {key: value.get("probabilities") if key == "gender" else value.get("noul")
                    for key, value in (answers or {}).items() if isinstance(value, dict)},
        "instructions": keys,
        "text": "\n".join(READING_INSTRUCTIONS[key] for key in keys),
        "latency_ms": round((time.monotonic() - started) * 1000),
    }


# Pre-caricamento all'apertura di uno strumento: la prima lettura non paga il
# ricarico a freddo (~10 s). Memoria di processo, una richiesta al minuto per modello.
# ponytail: per processo (ogni worker uvicorn ha la sua), basta: il costo e' una chiamata a vuoto.
_last_prewarm: dict[str, float] = {}
PREWARM_STATE = {"student_message": "ok"}
PREWARM_QUESTIONS = {"warm": {"type": "noul", "instructions": "Is `student_message` a greeting?"}}


def _due(key: str) -> bool:
    now = time.monotonic()
    if now - _last_prewarm.get(key, float("-inf")) < PREWARM_INTERVAL_SECONDS:
        return False
    _last_prewarm[key] = now
    return True


def prewarm(config: dict, counselor_model: str | None = None, counselor_options: dict | None = None,
            counselor_keep_alive: str | None = None) -> None:
    """Carica in memoria i modelli locali dello strumento. Nessun dato dello studente.

    Va lanciata in sottofondo e solo sul canale locale: gli errori non arrivano mai
    alla pagina. `counselor_model` (Ollama) si carica solo con `local_counselor_prewarm`.
    """
    names = set()
    if enabled(config):
        names.add(config.get("decision_model") or DEFAULT_MODEL)
    if reading_enabled(config):
        names.add(config.get("decision_reading_model") or DEFAULT_MODEL)
    keep_alive = config.get("decision_keep_alive") or "30m"
    for name in sorted(names):
        if not _due(name):
            continue
        try:
            httpx.post(f"{_base(config)}/v1/systemone", timeout=60,
                       json={"model": name, "state": PREWARM_STATE, "questions": PREWARM_QUESTIONS, "keep_alive": keep_alive})
        except Exception as exc:  # noqa: BLE001 - il pre-caricamento non deve mai fallire
            logger.debug("Pre-caricamento modello decisionale %s fallito: %s", name, exc)
    counselor_on = str(config.get("local_counselor_prewarm", "false")).strip().lower() == "true"
    if counselor_model and counselor_on and _due(f"counselor:{counselor_model}"):
        try:
            # Senza prompt Ollama carica il modello e basta. Stesso num_ctx e
            # keep_alive della chat, altrimenti il primo turno lo ricaricherebbe.
            httpx.post(f"{_base(config)}/api/generate", timeout=300,
                       json={"model": counselor_model, "keep_alive": counselor_keep_alive or "5m",
                             "options": counselor_options or {}})
        except Exception as exc:  # noqa: BLE001
            logger.debug("Pre-caricamento counselor %s fallito: %s", counselor_model, exc)
