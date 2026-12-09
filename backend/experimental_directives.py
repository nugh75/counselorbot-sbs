"""Istruzioni di prova per il counselor, ognuna con il suo interruttore.

Servono a misurare una modifica al prompt da sola (Ricerca → Modifiche): la config
`experimental_directives` elenca, separate da virgola, le chiavi accese. Vuota (il
default) non cambia nulla, quindi in produzione non ha effetto finché nessuno la accende.
Nell'istanza di test il runner delle chat simulate la accende solo per i blocchi
della variante «dopo» e la spegne alla fine del blocco: le chat gemelle differiscono
solo per quella istruzione.

I testi sono in inglese come il resto dei prompt; la lingua della risposta resta
quella decisa dalle direttive globali.
"""
from __future__ import annotations

CONFIG_KEY = "experimental_directives"

DIRECTIVES: dict[str, str] = {
    # Chat simulate 2026-12-06: «disagio ignorato» in 88 risposte, in tutti i modelli,
    # API comprese (es. «significa che sono stupida?» seguito da una spiegazione del fattore).
    "distress_first": (
        "DISTRESS FIRST. If the student's last message expresses worry, fear, shame, tiredness or a harsh "
        "judgement of themselves (for example \"am I stupid?\", \"I can't do it\", \"I always get it wrong\"), "
        "open your reply with one or two plain, warm sentences that respond to exactly that: name what they "
        "said and say clearly that a score describes a way of studying, not their worth. No praise, no "
        "minimising, no factor or score explanation before it. Then continue with the current step."
    ),
}

# Chiavi che accendono solo codice (nessun testo nel prompt): vuote = nessun effetto.
# `hold_no_question` è la pausa di F3; `no_follow_up` una domanda sola per tappa di
# F2, letta da `prompt_contract.turn_contract`; `stage_choice` il blocco `[STAGES]` di F5;
# `stage_coverage` il blocco `[STAGE COVERAGE]` della sintesi di F6.
SWITCHES: tuple[str, ...] = (
    "hold_no_question", "no_follow_up", "stage_choice", "stage_coverage",
)


def enabled(configs: dict | None) -> list[str]:
    """Known keys switched on in the config, in the order of DIRECTIVES then SWITCHES; unknown keys are ignored."""
    raw = str((configs or {}).get(CONFIG_KEY) or "")
    wanted = {part.strip() for part in raw.split(",") if part.strip()}
    return [key for key in (*DIRECTIVES, *SWITCHES) if key in wanted]


def is_enabled(configs: dict | None, key: str) -> bool:
    return key in enabled(configs)


def apply(system_prompt: str, keys: list[str]) -> str:
    texts = [DIRECTIVES[key] for key in keys if key in DIRECTIVES]
    if not texts:
        return system_prompt
    return system_prompt.rstrip() + "\n\n" + "\n\n".join(texts)
