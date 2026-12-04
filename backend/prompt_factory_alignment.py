"""Review and explicitly align stored factory prompts across every chat.

Only registered model instructions and guided steps are eligible. UI copy,
language variants, counselor personas, custom steps and operational settings
are excluded. Recognised legacy hashes and seed/migration revisions establish
factory ownership; administrator-owned or unrecognised texts are preserved.
"""
import json
from functools import lru_cache
from pathlib import Path

from . import models, prompt_config, prompt_revisions
from .prompt_updates import apply_plan, digest

STEP_LIST_NAMES = (
    "DEFAULT_GUIDED_STEPS", "DEFAULT_QSAR_GUIDED_STEPS", "DEFAULT_ZTPI_GUIDED_STEPS",
    "DEFAULT_SAVICKAS_GUIDED_STEPS", "DEFAULT_IDEA_GUIDED_STEPS",
    "DEFAULT_EVENTO_STUDIO_GUIDED_STEPS", "DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS",
    "DEFAULT_FUTURO_GUIDED_STEPS",
    "DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS", "DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS",
    "DEFAULT_QPCS_GUIDED_STEPS", "DEFAULT_QPCC_GUIDED_STEPS", "DEFAULT_QAP_GUIDED_STEPS",
    "DEFAULT_RIASEC_GUIDED_STEPS",
)
CONTEXT_KEYS = {
    "site_chat_knowledge_card", "site_chat_platform_context", "counselorbot_chat_context",
    "framework_chat_context", "questionari_chat_context",
}


def factory_catalog():
    configs = {
        item["key"]: item["default"] for item in prompt_config.ALL_CONFIG_TEXT_DEFINITIONS
        if item["key"].startswith(("prompt_", "directive_"))
        or item["key"].endswith("_prompt") or item["key"] in CONTEXT_KEYS
    }
    steps = {step["id"]: step for name in STEP_LIST_NAMES for step in getattr(prompt_config, name)}
    return configs, steps


def _read_legacy():
    return json.loads((Path(__file__).parent / "prompt_factory_legacy.json").read_text(encoding="utf-8"))


_cached_legacy = lru_cache(maxsize=1)(_read_legacy)


def factory_owned(db, scope, key, value, *, legacy=None, cached=False):
    """True se `value` e' un testo di fabbrica che l'allineamento puo' sostituire.

    Di fabbrica: hash registrato o revisione seed/migration uguale al testo, e
    nessuna revisione dell'amministratore come ultima parola.
    """
    legacy = legacy or (_cached_legacy() if cached else _read_legacy())
    group = "configs" if scope == "config" else "steps"
    revision = prompt_revisions.latest(db, scope, key)
    if revision is not None and revision.origin == prompt_revisions.ORIGIN_ADMIN:
        return False
    versioned_factory = revision is not None and revision.value == value and revision.origin in {
        prompt_revisions.ORIGIN_SEED, prompt_revisions.ORIGIN_MIGRATION,
    }
    return versioned_factory or digest(value) in legacy[group].get(key, [])


# Silent forced overwrites (FORCED_FACTORY_KEYS) were removed in #775:
# customised prompts are never overwritten unless explicitly selected by the operator.


def make_plan(db, *, lock_rows=False):
    legacy = _read_legacy()
    configs, steps = factory_catalog()
    changes, preserved = [], []
    targets = (
        ("configs", "config", models.Config, "key", "value", configs),
        ("steps", "guided_step", models.GuidedStep, "id", "prompt", {key: step["prompt"] for key, step in steps.items()}),
    )
    for group, scope, cls, key_field, value_field, defaults in targets:
        for key, after in sorted(defaults.items()):
            query = db.query(cls).filter(getattr(cls, key_field) == key)
            row = (query.with_for_update() if lock_rows else query).first()
            if row is None:
                continue
            before = getattr(row, value_field) or ""
            if before == after:
                continue
            if scope == "guided_step" and (row.questionnaire_type or "").upper() != steps[key]["questionnaire_type"].upper():
                preserved.append({"scope": scope, "key": key, "reason": "different_instrument"})
                continue
            if not factory_owned(db, scope, key, before, legacy=legacy):
                preserved.append({
                    "scope": scope, "key": key, "reason": "personalised",
                    "before": before, "after": after,
                    "expected_hash": digest(before), "status": "customised",
                })
                continue
            changes.append({
                "scope": scope, "key": key, "before": before, "after": after,
                "expected_hash": digest(before), "status": "factory_update",
            })
    return {"version": 1, "changes": changes, "preserved": preserved}


def review_hash(plan):
    return digest(json.dumps(plan, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def apply_review(db, expected_review_hash, *, author, selected=None):
    """Recompute under row locks and accept only the exact reviewed batch.

    When `selected` is None, applies all factory-owned `changes` and leaves
    customised prompts untouched. When `selected` is given as a list of
    `{"scope", "key"}` entries, applies only those items — including
    customised prompts when explicitly selected — and preserves every
    previous version in `prompt_revisions`.
    """
    try:
        plan = make_plan(db, lock_rows=True)
        if review_hash(plan) != expected_review_hash:
            raise ValueError("Factory prompts changed since review")
        if selected is None:
            chosen = plan["changes"]
        else:
            eligible = {
                (item["scope"], item["key"]): item
                for item in (
                    *plan["changes"],
                    *(p for p in plan["preserved"] if p.get("reason") == "personalised"),
                )
            }
            seen = set()
            chosen = []
            for item in selected:
                pair = (item["scope"], item["key"])
                if pair in seen:
                    continue
                if pair not in eligible:
                    raise LookupError(f"Prompt not eligible for alignment: {pair[0]}/{pair[1]}")
                seen.add(pair)
                chosen.append(eligible[pair])
        if not chosen:
            return {"updated": 0, "config_values": {}, "step_prompts": {}}
        updated = apply_plan(
            db, {"version": 1, "changes": chosen},
            author=author, origin=prompt_revisions.ORIGIN_MIGRATION,
        )
        for item in chosen:
            (
                db.query(models.PromptFactoryProposalDismissal)
                .filter(
                    models.PromptFactoryProposalDismissal.scope == item["scope"],
                    models.PromptFactoryProposalDismissal.target_key == item["key"],
                )
                .delete(synchronize_session=False)
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "updated": updated,
        "config_values": {c["key"]: c["after"] for c in chosen if c["scope"] == "config"},
        "step_prompts": {c["key"]: c["after"] for c in chosen if c["scope"] == "guided_step"},
    }
