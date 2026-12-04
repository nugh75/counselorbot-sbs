"""RIASEC guided chat: the path is seeded once and served after scoring.

Bug ba5fe8b8: after a RIASEC submission the guided chat did not start because
RIASEC had no guided steps at all (production: 0 rows, QSA 11, ZTPI 8).
"""
import asyncio

from backend import models
from backend.chat_logic import _ensure_questionnaire_guided_steps, _system_prompt_key
from backend.prompt_config import DEFAULT_RIASEC_GUIDED_STEPS, SYSTEM_PROMPT_DEFAULTS
from backend.routes.chat import get_guided_ui_texts
from backend.tests.artifact_database import artifact_session

LANGS = ("en", "es", "fr", "de", "sv")


def test_guided_ui_texts_serve_the_riasec_path_after_scoring():
    with artifact_session() as db:
        payload = asyncio.run(get_guided_ui_texts(questionnaire_type="RIASEC", lang="en", db=db))
        ids = [step["id"] for step in payload["guided_steps"]]
        assert ids == [step["id"] for step in sorted(DEFAULT_RIASEC_GUIDED_STEPS, key=lambda s: s["sort_order"])]
        assert all(step["label"] for step in payload["guided_steps"])


def test_riasec_seed_is_idempotent_translated_and_never_overwrites():
    with artifact_session() as db:
        _ensure_questionnaire_guided_steps(db, "RIASEC")
        custom = db.get(models.GuidedStep, "riasec-profilo")
        custom.prompt = "custom prompt written by an admin"
        db.commit()
        _ensure_questionnaire_guided_steps(db, "RIASEC")
        rows = db.query(models.GuidedStep).filter_by(questionnaire_type="RIASEC").all()
        assert len(rows) == len(DEFAULT_RIASEC_GUIDED_STEPS)
        assert db.get(models.GuidedStep, "riasec-profilo").prompt == "custom prompt written by an admin"
        for row in rows:
            assert all((row.label_i18n or {}).get(lang) for lang in LANGS), row.id


def test_riasec_steps_resolve_to_a_riasec_system_prompt():
    for step in DEFAULT_RIASEC_GUIDED_STEPS:
        key = _system_prompt_key(step["system_prompt_mode"], step["id"], models.GuidedStep(**step))
        assert key != "prompt_generic", step["id"]
        assert "RIASEC" in SYSTEM_PROMPT_DEFAULTS.get(key, "") or step["id"] == "riasec-intro", step["id"]
