"""One-off move of stored factory prompts to the pedagogical contract (2026-12-04).

`pedagogical_contract_previous.json` keeps the factory texts that changed with
the contract (explain and check, duplicated rules removed). A stored row moves
to today's factory text only while it is still exactly that previous text; a
customised row stays as it is and is returned, so the review page
(`docs/prompts/contratto-pedagogico.md`) can list it for the administrator (#775).

Exception approved by the user on 2026-12-04: the customised rows in
APPROVED_OVERWRITE move to today's factory text too, once. The marker
OVERWRITE_DONE_KEY makes it one-off; the replaced text stays in the history.
"""
import json
from pathlib import Path

from . import models, prompt_revisions
from .prompt_factory_alignment import factory_catalog
from .prompt_short_variants import LEVEL, SHORT_PROMPT_VARIANTS
from .prompt_variants import variant_key

PREVIOUS = json.loads((Path(__file__).parent / "pedagogical_contract_previous.json").read_text(encoding="utf-8"))
NOTE = "pedagogical contract (2026-12-04)"
# Customised production rows the user asked to realign on 2026-12-04.
APPROVED_OVERWRITE = frozenset({
    "prompt_intro", "prompt_qsar_intro", "prompt_ztpi_intro", "prompt_savickas_intro",
    "prompt_qpcs_welcome", "prompt_qpcc_welcome", "prompt_qap_welcome",
    "prompt_evstudio_intro", "prompt_evprof_intro", "prompt_second_level", "prompt_qsar_second_level",
})
OVERWRITE_DONE_KEY = "pedagogical_contract_overwrite_done"


def previous_factory_text(group: str, key: str) -> str:
    return PREVIOUS[group][key]


def _current_factory() -> dict:
    configs, steps = factory_catalog()
    shorts = {variant_key(key, LEVEL): text for key, text in SHORT_PROMPT_VARIANTS.items()}
    return {"configs": {**configs, **shorts}, "steps": {key: step["prompt"] for key, step in steps.items()}}


def migrate(db) -> list[dict]:
    """Update untouched factory rows; return the customised ones, left unchanged."""
    current = _current_factory()
    overwrite = db.get(models.Config, OVERWRITE_DONE_KEY) is None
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
            versioned = scope == "guided_step" or prompt_revisions.is_versioned_config_key(key)
            if value != before:
                if not (overwrite and scope == "config" and key in APPROVED_OVERWRITE):
                    preserved.append({"scope": scope, "key": key, "value": value})
                    continue
                if versioned:  # keep the customised text in the history before replacing it
                    prompt_revisions.record(db, scope, key, value, prompt_revisions.ORIGIN_MIGRATION,
                                            note=f"{NOTE}: customised text before the approved overwrite")
            setattr(row, field, after)
            if versioned:
                prompt_revisions.record(db, scope, key, after, prompt_revisions.ORIGIN_MIGRATION, note=NOTE)
    if overwrite:
        db.add(models.Config(key=OVERWRITE_DONE_KEY, value="2026-12-04",
                             description="One-off approved overwrite of customised prompts (pedagogical contract)"))
    return preserved
