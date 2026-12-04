"""Factory short variants for the local channel: short, faithful, seeded only if missing."""
import re

import pytest

from backend import models
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.prompt_registry import _CONFIG_RULES
from backend.prompt_short_variants import SHORT_PROMPT_VARIANTS, seed_short_prompt_variants
from backend.prompt_variants import variant_key
from backend.tests.artifact_database import artifact_session

FACTORY = {item["key"]: item.get("default") or "" for item in ALL_CONFIG_TEXT_DEFINITIONS}
# Chat prompts the local channel reads, from ~2000 factory characters up.
EXPECTED = {
    "counselorbot_chat_context", "site_chat_knowledge_card",
    "prompt_counselorbot_chat_studente", "prompt_counselorbot_chat_docente",
    "prompt_site_chat_studente", "prompt_site_chat_docente",
    "prompt_intro", "prompt_qsar_intro", "prompt_ztpi_intro", "prompt_savickas_intro",
    "prompt_evstudio_intro", "prompt_evprof_intro", "prompt_obbstudio_intro", "prompt_obbdocenza_intro",
    "prompt_qpcs_welcome", "prompt_qpcc_welcome", "prompt_qap_welcome",
    "prompt_idea_focus", "prompt_qpcs_analysis", "prompt_qpcc_factor", "prompt_obiettivo_interview",
    "prompt_qsar_second_level", "prompt_second_level",
    "directive_thinking",  # contratto pedagogico, 2026-12-04
}


def test_the_large_chat_prompts_have_a_short_variant():
    assert set(SHORT_PROMPT_VARIANTS) == EXPECTED


@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_short_variant_is_at_most_forty_percent(key):
    assert SHORT_PROMPT_VARIANTS[key].strip()
    assert len(SHORT_PROMPT_VARIANTS[key]) <= 0.4 * len(FACTORY[key])


@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_short_variant_keeps_rules_markers_and_sentinels(key):
    short, factory = SHORT_PROMPT_VARIANTS[key], FACTORY[key]
    for rule in _CONFIG_RULES.get(key, ()):
        assert rule.evidence in short
    for marker in set(re.findall(r"\[\[[A-Z_]+\]\]|\[[A-Z][A-Z -]+\]", factory)) - {"[SOURCE n]"}:
        assert marker in short, marker
    assert "{" not in short  # placeholders resolved like the factory text


def test_seed_inserts_only_missing_rows_and_never_touches_existing_ones():
    with artifact_session() as db:
        custom = variant_key("prompt_idea_focus", "ristretto")
        emptied = variant_key("prompt_second_level", "ristretto")
        db.add_all([models.Config(key=custom, value="Admin text"), models.Config(key=emptied, value=""),
                    models.Config(key="prompt_qpcc_factor__short", value="Legacy short")])
        db.flush()
        existing = {row.key: row for row in db.query(models.Config).all()}
        assert seed_short_prompt_variants(db, existing) is True
        db.flush()
        values = {row.key: row.value for row in db.query(models.Config).all()}
        assert values[custom] == "Admin text" and values[emptied] == ""
        assert variant_key("prompt_qpcc_factor", "ristretto") not in values
        assert values[variant_key("prompt_intro", "ristretto")] == SHORT_PROMPT_VARIANTS["prompt_intro"]
        again = {row.key: row for row in db.query(models.Config).all()}
        assert seed_short_prompt_variants(db, again) is False


def test_review_page_is_current():
    import importlib.util
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("review", root / "scripts" / "render_local_variant_review.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.OUT.read_text(encoding="utf-8") == module.render(), "run scripts/render_local_variant_review.py"
