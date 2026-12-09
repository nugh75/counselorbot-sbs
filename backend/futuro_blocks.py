"""Blocchi privati del percorso «Pensare al futuro».

Due passi chiedono al modello un blocco JSON che la persona non vede mai: le
card dei punti di forza (step 3) e i tre scenari (step 5). Il client li riceve
come dati da mostrare e modificare; qui vive il contratto: come si chiedono,
come si leggono, come si tolgono dal testo. Il blocco dell'obiettivo dello step
6 resta in `goal_draft.py`, che riusa il contratto degli Obiettivi.

Regole:
  - il blocco non raggiunge la studentessa o lo studente, ne' in streaming ne'
    nel transcript;
  - blocco assente o illeggibile non propone niente: l'interfaccia resta vuota;
  - un valore fuori contratto si scarta, non si indovina;
  - nessuna scrittura: le card e gli scenari sono proposte, la scelta e' della
    persona.
"""
from __future__ import annotations

import json
import logging
import re

logger = logging.getLogger(__name__)

FUTURO_INSTRUMENT = "FUTURO"

CARD_KINDS = ("real", "near", "opposite", "distractor")
MAX_CARDS = 8
MAX_CARD_TEXT = 300
MAX_CARD_NOTE = 400
MAX_SCENARIOS = 3
MAX_SCENARIO_TITLE = 120
MAX_SCENARIO_STORY = 900
MAX_SCENARIO_STEPS = 5
MAX_STEP_TEXT = 240

_CARDS_BLOCK_RE = re.compile(r"```futuro_cards[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
_CARDS_OPEN_RE = re.compile(r"```futuro_cards\b[^\n]*(?:\n|$)", re.IGNORECASE)
_SCENARIO_NAME = r"futuro_scenari(?:os)?"
_SCENARIO_FENCE = r"```" + _SCENARIO_NAME
_SCENARIO_TAG = r"<" + _SCENARIO_NAME + r"[ \t]*(?:>|\r?\n|$)"
_SCENARIOS_BLOCKS = (
    re.compile(_SCENARIO_FENCE + r"[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE),
    re.compile(_SCENARIO_TAG + r"(.*?)</" + _SCENARIO_NAME + r"[ \t]*>", re.DOTALL | re.IGNORECASE),
)
_SCENARIOS_OPEN = (
    re.compile(_SCENARIO_FENCE + r"\b[^\n]*(?:\n|$)", re.IGNORECASE),
    re.compile(_SCENARIO_TAG, re.IGNORECASE),
)
_PARTIAL_FENCE_RE = re.compile(r"(?:^|\n)`{1,3}([A-Za-z_]*)[ \t]*$")
_PARTIAL_TAG_RE = re.compile(r"(?:^|\n)<([A-Za-z_]*)[ \t]*$")

_CARDS_DIRECTIVE = (
    "[FUTURO STRENGTH CARDS] Before the closing marker, append one private block "
    "that the person never sees. It proposes strength cards they can recognise, "
    "change or dismiss; the client shows them.\n"
    "```futuro_cards\n"
    '{"cards": [{"text": "", "kind": "real", "note": ""}]}\n'
    "```\n"
    "Rules: 4 to 8 short cards. text = one strength in a few words, at most 120 characters, "
    "written in the person's own language. kind = real (clearly supported by what they said or "
    "by their questionnaire data), near (an adjacent strength that might fit), opposite (a "
    "plausible contrast) or distractor (deliberately off). note = one sentence, at most 200 "
    "characters, saying on what basis you propose it, in tentative and non-judging words. Use "
    "only data actually available in this conversation. Never turn the cards into a profile, "
    "a score or a diagnosis, and never mention the block to the person."
)

_SCENARIOS_DIRECTIVE = (
    "[FUTURO FUTURE SCENARIOS] The interface displays the three scenarios inside cards. "
    "In the visible reply write one short sentence and one question about choosing or editing a card. "
    "Put all scenario titles, stories and steps in the single private block only, with the exact fence below. "
    "Do not repeat scenario content in the visible reply.\n"
    "```futuro_scenarios\n"
    '{\n  "scenarios": [\n    {"title": "", "story": "", "steps": ["", ""]}\n  ]\n}\n'
    "```\n"
    "Supply exactly three different options based on what the person said. Use a short title, "
    "one sentence for the story (at most 220 characters), and exactly two short steps (up to 100 characters each). "
    "One option is close to what they described, one is adjacent and one offers a respectful alternative. "
    "Use the language of the conversation. These are editable options. Never mention the block syntax."
)

_DIRECTIVES = {
    "futuro-riconosco": _CARDS_DIRECTIVE,
    "futuro-scenari": _SCENARIOS_DIRECTIVE,
}


def is_futuro(questionnaire_type: str | None) -> bool:
    return (questionnaire_type or "").upper() == FUTURO_INSTRUMENT


def directive(phase: str | None) -> str:
    return _DIRECTIVES.get(phase or "", "")


def strip_for_display(text: str) -> str:
    """Nasconde i blocchi completi, aperti o ancora in streaming."""
    if not text:
        return text
    cleaned = _CARDS_BLOCK_RE.sub("", text)
    for pattern in _SCENARIOS_BLOCKS:
        cleaned = pattern.sub("", cleaned)
    for pattern in (_CARDS_OPEN_RE, *_SCENARIOS_OPEN):
        match = pattern.search(cleaned)
        if match:
            cleaned = cleaned[: match.start()]
    partial = _PARTIAL_FENCE_RE.search(cleaned)
    if partial and any(name.startswith(partial.group(1).lower()) for name in ("futuro_cards", "futuro_scenarios")):
        cleaned = cleaned[: partial.start()]
    partial_tag = _PARTIAL_TAG_RE.search(cleaned)
    if partial_tag and "futuro_scenarios".startswith(partial_tag.group(1).lower()):
        cleaned = cleaned[: partial_tag.start()]
    return cleaned.rstrip() if cleaned != text else text


def extract(text: str) -> tuple[str, dict]:
    """Ritorna (testo senza blocchi, {"cards": [...], "scenarios": [...]})."""
    if not text:
        return "", {"cards": [], "scenarios": []}
    cards_payloads = [match.group(1) for match in _CARDS_BLOCK_RE.finditer(text)]
    scenarios_payloads = [match.group(1) for pattern in _SCENARIOS_BLOCKS for match in pattern.finditer(text)]
    cleaned = _CARDS_BLOCK_RE.sub("", text)
    for pattern in _SCENARIOS_BLOCKS:
        cleaned = pattern.sub("", cleaned)
    for open_re, payloads in ((_CARDS_OPEN_RE, cards_payloads), *((pattern, scenarios_payloads) for pattern in _SCENARIOS_OPEN)):
        match = open_re.search(cleaned)
        if match:
            # Blocco troncato a fine risposta: si legge solo se il JSON e' intero.
            payloads.append(cleaned[match.end():])
            cleaned = cleaned[: match.start()]
    if cards_payloads or scenarios_payloads:
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, {
        "cards": _cards(_first_dict(cards_payloads, "futuro_cards")),
        "scenarios": _scenarios(_first_dict(scenarios_payloads, "futuro_scenarios")),
    }


def _first_dict(payloads: list[str], name: str) -> dict | None:
    for raw in payloads:
        try:
            data = json.loads(raw.strip())
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    if payloads:
        logger.info("Blocco %s illeggibile: nessuna proposta.", name)
    return None


def _cards(data: dict | None) -> list[dict]:
    items = data.get("cards") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    cards = []
    for item in items:
        if not isinstance(item, dict):
            continue
        text = _text(item.get("text"), MAX_CARD_TEXT)
        if not text:
            continue
        kind = item.get("kind") if item.get("kind") in CARD_KINDS else "real"
        cards.append({"text": text, "kind": kind, "note": _text(item.get("note"), MAX_CARD_NOTE)})
    return cards[:MAX_CARDS]


def _scenarios(data: dict | None) -> list[dict]:
    items = data.get("scenarios") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    scenarios = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = _text(item.get("title"), MAX_SCENARIO_TITLE)
        story = _text(item.get("story"), MAX_SCENARIO_STORY)
        if not title and not story:
            continue
        raw_steps = item.get("steps")
        steps = [_text(step, MAX_STEP_TEXT) for step in raw_steps] if isinstance(raw_steps, list) else []
        scenarios.append({"title": title, "story": story, "steps": [step for step in steps if step][:MAX_SCENARIO_STEPS]})
    return scenarios[:MAX_SCENARIOS]


def _text(value, limit: int) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""
