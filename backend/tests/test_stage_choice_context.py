"""Tappe a scelta (F5, #1163): il counselor propone le tappe rimaste.

Synthetic PostgreSQL only. The switch is off by default: with it off the
navigation context is byte-identical to today. With `stage_choice` on, a free
stage replaces «Next guided step» with a [STAGES] block that lists covered and
open stages by label (no ids) and names the synthesis that comes after them.
"""
from __future__ import annotations

from types import SimpleNamespace

from backend import experimental_directives, models, prompt_config, stage_layout
from backend.api_models import ChatRequest
from backend.chat_logic import _guided_path_context, build_context_envelope
from backend.guided_step_label_i18n import STEP_LABEL_I18N
from backend.tests.artifact_database import artifact_session


def _seed_qsa_steps(db):
    for step in prompt_config.DEFAULT_GUIDED_STEPS:
        data = dict(step)
        data.setdefault("label_i18n", STEP_LABEL_I18N.get(step["id"]))
        db.add(models.GuidedStep(**data))
    db.commit()


def _seed_progress(db, session_id="s1", username="alice"):
    for phase in ("sl-elaboration", "sl-selfcontrol"):
        db.add(models.Log(session_id=session_id, action="chat_message", username=username,
                          questionnaire_type="QSA", phase=phase, details={}))
    db.commit()


def _envelope(db, step_id, key_on, session_id="s1"):
    ai = SimpleNamespace(config={
        experimental_directives.CONFIG_KEY: "stage_choice" if key_on else "",
    })
    request = ChatRequest(message="Mi riconosco.", phase=step_id,
                          questionnaire_type="QSA", language="it")
    system_final, _, _ = build_context_envelope(
        db, ai, request, session_id, {"username": "alice"},
        c_persona="", system_prompt="SYS", step_label="Motivazione", step_id=step_id,
        questionnaire_type="QSA", effective_message="Mi riconosco.",
        model_scores_context="", message_scores_context="", knowledge_context="",
        include_history=False, include_session_memory=False, create_anonymous_code=False,
    )
    return system_final


def test_key_off_is_identical_and_appends_no_directive_text():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        baseline = _guided_path_context(db, "QSA", "sl-motivation", "it")
        off = _guided_path_context(db, "QSA", "sl-motivation", "it", progress=None)
        assert off == baseline
        assert "Next guided step:" in baseline
        assert "[STAGES]" not in baseline

        assert experimental_directives.enabled({experimental_directives.CONFIG_KEY: ""}) == []
        assert experimental_directives.apply("BASE", ["stage_choice"]) == "BASE"


def test_free_stage_replaces_next_step_with_stages_block():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        progress = stage_layout.stage_progress(db, "s1", "QSA", "alice")

        context = _guided_path_context(db, "QSA", "sl-motivation", "it", progress=progress)
        assert "Next guided step:" not in context
        assert "Current guided step:" in context

        stage_line = next(line for line in context.splitlines() if line.startswith("[STAGES]"))
        assert "sl-" not in stage_line  # no internal ids in the block
        assert "Elaborazione" in stage_line and "Autocontrollo" in stage_line
        assert "Gestione Emotiva" in stage_line
        assert "Dimensione Sociale" in stage_line
        assert "Sintesi Integrata" in stage_line  # after them: the synthesis

        assert "[[AVANZA_STEP]]" in context
        assert "Do not propose a stage yourself" in context
        assert "without analysing their scores" in context

        english = _guided_path_context(db, "QSA", "sl-motivation", "en", progress=progress)
        english_line = next(line for line in english.splitlines() if line.startswith("[STAGES]"))
        assert "Elaboration and Organisation" in english_line
        assert "Self-control" in english_line
        assert "Emotional Management" in english_line
        assert "Integrated Synthesis" in english_line


def test_fixed_stage_keeps_today_context():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        progress = stage_layout.StageProgress(
            covered=["sl-motivation"], missing=["sl-elaboration"], current="sl-motivation")
        baseline = _guided_path_context(db, "QSA", "cognitive", "it")
        fixed = _guided_path_context(db, "QSA", "cognitive", "it", progress=progress)
        assert fixed == baseline
        assert "Next guided step:" in fixed
        assert "[STAGES]" not in fixed


def test_linear_path_is_unchanged():
    with artifact_session() as db:
        for step in prompt_config.DEFAULT_SAVICKAS_GUIDED_STEPS:
            db.add(models.GuidedStep(**step))
        db.commit()
        baseline = _guided_path_context(db, "SAVICKAS", "savickas-patto", "it")
        with_progress = _guided_path_context(
            db, "SAVICKAS", "savickas-patto", "it",
            progress=stage_layout.StageProgress(["a"], ["b"], "a"))
        assert with_progress == baseline
        assert "[STAGES]" not in baseline


def test_last_open_free_stage_names_the_synthesis():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        progress = stage_layout.StageProgress(
            covered=["sl-elaboration", "sl-selfcontrol", "sl-motivation",
                     "sl-emotions", "sl-attribution"],
            missing=["sl-social"], current="sl-social")
        context = _guided_path_context(db, "QSA", "sl-social", "it", progress=progress)
        stage_line = next(line for line in context.splitlines() if line.startswith("[STAGES]"))
        assert "Dimensione Sociale" in stage_line
        assert "Sintesi Integrata" in stage_line


def test_stage_choice_switch_controls_the_block():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        off = _envelope(db, "sl-motivation", key_on=False)
        on = _envelope(db, "sl-motivation", key_on=True)
        assert "[STAGES]" not in off
        assert "Next guided step:" in off
        assert "[STAGES]" in on
        assert "Next guided step:" not in on
