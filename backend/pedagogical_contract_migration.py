"""One-off move of stored factory prompts to the pedagogical contract (2026-12-04).

`pedagogical_contract_previous.json` keeps the factory texts that changed with
the contract (explain and check, duplicated rules removed). A stored row moves
to today's factory text only while it is still exactly that previous text; a
customised row stays as it is and is returned, so the review page
(`docs/prompts/contratto-pedagogico.md`) can list it for the administrator (#775).
"""
import json
from pathlib import Path

from . import models, prompt_revisions
from .prompt_factory_alignment import factory_catalog
from .prompt_short_variants import LEVEL, SHORT_PROMPT_VARIANTS
from .prompt_variants import variant_key

PREVIOUS = json.loads((Path(__file__).parent / "pedagogical_contract_previous.json").read_text(encoding="utf-8"))
NOTE = "pedagogical contract (2026-12-04)"


def previous_factory_text(group: str, key: str) -> str:
    return PREVIOUS[group][key]


def _current_factory() -> dict:
    configs, steps = factory_catalog()
    shorts = {variant_key(key, LEVEL): text for key, text in SHORT_PROMPT_VARIANTS.items()}
    return {"configs": {**configs, **shorts}, "steps": {key: step["prompt"] for key, step in steps.items()}}


def migrate(db) -> list[dict]:
    """Update untouched factory rows; return the customised ones, left unchanged."""
    current = _current_factory()
    preserved = []
    targets = (("configs", "config", models.Config, "value"), ("steps", "guided_step", models.GuidedStep, "prompt"))
    for group, scope, model, field in targets:
        for key, before in sorted(PREVIOUS[group].items()):
            row = db.get(model, key)
            after = current[group].get(key)
            if row is None or after is None:
                continue
            value = getattr(row, field) or ""
            if value == after:
                continue
            if value != before:
                preserved.append({"scope": scope, "key": key, "value": value})
                continue
            setattr(row, field, after)
            if scope == "guided_step" or prompt_revisions.is_versioned_config_key(key):
                prompt_revisions.record(db, scope, key, after, prompt_revisions.ORIGIN_MIGRATION, note=NOTE)
    return preserved
