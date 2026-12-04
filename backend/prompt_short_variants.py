"""Factory short texts of the Ristretto level, read by the local context channel.

Each text shortens the factory default of a large chat prompt to at most 40%,
keeping role, safety, format and content rules. They enter the database as
`<key>__level_ristretto` rows only when missing: the database stays the runtime
source (#775) and an administrator edits them in Salute dei prompt.
Review page: docs/prompts/varianti-canale-locale.md.
"""
from pathlib import Path

from . import prompt_config as pc
from .prompt_variants import variant_key

LEVEL = "ristretto"
_DIR = Path(__file__).parent / "prompts" / "ristretto"
_FACTORY = {item["key"]: item.get("default") or "" for item in pc.ALL_CONFIG_TEXT_DEFINITIONS}


def _text(name: str) -> str:
    return (_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def _intro(key: str, flow: str) -> str:
    """Same frame as the factory intro: its opening line and closing limit, a short flow and rules."""
    body = _FACTORY[key].split(pc.INTRO_ALLOWED_QUESTIONS)[0]
    opener, rest = body.split("\n\nIn this turn:\n", 1)
    limit = rest[rest.rindex("Do NOT yet"):]
    return f"{opener}\n\nIn this turn:\n{flow}\n{limit}\n\n{_text('_intro_rules')}"


def _fill(text: str, values: dict) -> str:
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    return text


def _build() -> dict[str, str]:
    rules = _text("_site_chat_rules")
    score = _text("_intro_flow_score")
    variants = {key: _text(key) for key in (
        "counselorbot_chat_context", "site_chat_knowledge_card", "prompt_idea_focus", "prompt_qpcs_analysis",
        "prompt_qpcc_factor", "prompt_obiettivo_interview", "prompt_qsar_second_level", "prompt_second_level",
        "directive_thinking",
    )}
    for key in ("prompt_counselorbot_chat_studente", "prompt_counselorbot_chat_docente",
                "prompt_site_chat_studente", "prompt_site_chat_docente"):
        variants[key] = _text(key) + "\n\n" + rules
    for key in ("prompt_intro", "prompt_qsar_intro", "prompt_ztpi_intro", "prompt_qpcs_welcome", "prompt_qap_welcome"):
        variants[key] = _intro(key, score)
    variants["prompt_savickas_intro"] = _intro("prompt_savickas_intro", _text("_intro_flow_savickas"))
    variants["prompt_qpcc_welcome"] = _intro("prompt_qpcc_welcome", _text("_intro_flow_qpcc"))
    for key, domain in (("prompt_evstudio_intro", "study"), ("prompt_evprof_intro", "work")):
        variants[key] = _intro(key, _fill(_text("_intro_flow_evento"), {"domain": domain}))
    for key, instrument in (("prompt_obbstudio_intro", "OBIETTIVO_STUDIO"), ("prompt_obbdocenza_intro", "OBIETTIVO_DOCENZA")):
        variants[key] = _intro(key, _fill(_text("_intro_flow_obiettivo"), pc._OBIETTIVO_STEP_REPLACEMENTS[instrument]))
    return variants


SHORT_PROMPT_VARIANTS: dict[str, str] = _build()


def seed_short_prompt_variants(db, existing: dict) -> bool:
    """Insert missing short rows; a stored row (even empty) or a legacy `__short` wins."""
    from . import models
    changed = False
    for key, text in SHORT_PROMPT_VARIANTS.items():
        target = variant_key(key, LEVEL)
        if target in existing or f"{key}__short" in existing:
            continue
        db.add(models.Config(key=target, value=text, description=f"Variante corta (canale locale) di {key}"))
        changed = True
    return changed
