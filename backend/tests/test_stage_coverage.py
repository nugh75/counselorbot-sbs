"""Sintesi e report consapevoli delle tappe dietro `stage_coverage` (F6, #1164).

Synthetic PostgreSQL only. The switch is off by default: with it off no block is
appended to the synthesis and no row reaches the report/PDF. With it on, a
free-order path gets a [STAGE COVERAGE] block that names covered and missing
stages by label (no ids) and forbids attributing content to a stage that was not
covered.
"""
from __future__ import annotations

from io import BytesIO

import pytest
from pypdf import PdfReader

from backend import experimental_directives, models, stage_layout
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn, stage_coverage_directive
from backend.guided_step_label_i18n import STEP_LABEL_I18N
from backend.pdf_generator import generate_questionnaire_pdf
from backend.routes import survey
from backend.tests.artifact_database import artifact_session
from backend.tests.test_prompt_routing import ai  # noqa: F401 - pytest fixture


def _seed_qsa_steps(db):
    for step in _default_steps():
        data = dict(step)
        data.setdefault("label_i18n", STEP_LABEL_I18N.get(step["id"]))
        db.add(models.GuidedStep(**data))
    db.commit()


def _default_steps():
    from backend.prompt_config import DEFAULT_GUIDED_STEPS
    return DEFAULT_GUIDED_STEPS


def _seed_progress(db, session_id="s1", username="alice", phases=("sl-elaboration", "sl-selfcontrol")):
    for phase in phases:
        db.add(models.Log(session_id=session_id, action="chat_message", username=username,
                          questionnaire_type="QSA", phase=phase, details={}))
    db.commit()


def _prepare(db, ai_service, key_on, session_id="s1"):
    ai_service.config.update({experimental_directives.CONFIG_KEY: "stage_coverage" if key_on else ""})
    request = ChatRequest(message="Facciamo il punto.", phase="sl-synthesis",
                          mode="second-level", questionnaire_type="QSA", language="it")
    return prepare_chat_turn(
        db, ai_service, request, session_id, {"username": "alice"},
        include_retrieval=False, include_history=False, create_anonymous_code=False,
    )


def test_switch_off_appends_no_block(ai):  # noqa: F811
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        prepared = _prepare(db, ai, key_on=False)
        assert "[STAGE COVERAGE]" not in prepared.system_prompt_final
        assert experimental_directives.is_enabled({}, "stage_coverage") is False


def test_switch_on_appends_the_block_for_a_free_order_synthesis(ai):  # noqa: F811
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        prepared = _prepare(db, ai, key_on=True)
        assert "[STAGE COVERAGE]" in prepared.system_prompt_final


def test_partial_coverage_lists_the_missing_stages_without_ids():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        block = stage_coverage_directive(db, "s1", "QSA", "alice", "it")
        assert "[STAGE COVERAGE]" in block
        assert "sl-" not in block  # no internal ids
        assert "Elaborazione" in block and "Autocontrollo" in block
        for missing in ("Motivazione", "Gestione Emotiva", "Stile Attributivo", "Dimensione Sociale"):
            assert missing in block
        assert "Do not attribute any content" in block


def test_all_covered_has_no_missing_list():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db, phases=stage_layout.FREE_ORDER["QSA"])
        block = stage_coverage_directive(db, "s1", "QSA", "alice", "it")
        assert "Not covered" not in block
        assert "All stages are covered" in block


def test_linear_path_has_no_block():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        assert stage_coverage_directive(db, "s1", "SAVICKAS", "alice", "it") == ""


def test_pdf_shows_stages_covered_and_missing_only_when_present():
    with_missing = PdfReader(generate_questionnaire_pdf(
        "QSA", {}, "fixture", language="it", mode="brief",
        stage_coverage={"covered": ["Elaborazione"], "missing": ["Motivazione"]},
    ))
    text = "\n".join(page.extract_text() for page in with_missing.pages)
    assert "Tappe svolte" in text and "Elaborazione" in text
    assert "Tappe non svolte" in text and "Motivazione" in text

    without_missing = PdfReader(generate_questionnaire_pdf(
        "QSA", {}, "fixture", language="it", mode="brief",
        stage_coverage={"covered": ["Elaborazione"], "missing": []},
    ))
    full = "\n".join(page.extract_text() for page in without_missing.pages)
    assert "Tappe svolte" in full and "Tappe non svolte" not in full

    no_coverage = PdfReader(generate_questionnaire_pdf("QSA", {}, "fixture", language="it", mode="brief"))
    assert "Tappe svolte" not in "\n".join(page.extract_text() for page in no_coverage.pages)


def _summary_result(db):
    row = models.QuestionnaireResult(session_id="s1", username="alice", questionnaire_type="QSA", scores={})
    db.add(row)
    db.commit()
    return row


def test_report_payload_is_off_by_default():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        result = _summary_result(db)
        assert survey._stage_coverage_payload(db, result, "it") is None


def test_report_payload_lists_labels_when_switch_is_on():
    with artifact_session() as db:
        _seed_qsa_steps(db)
        _seed_progress(db)
        result = _summary_result(db)
        db.add(models.Config(key=experimental_directives.CONFIG_KEY, value="stage_coverage"))
        db.commit()
        payload = survey._stage_coverage_payload(db, result, "it")
        assert payload is not None
        assert len(payload["covered"]) == 2
        assert "Elaborazione" in payload["covered"][0] and "Autocontrollo" in payload["covered"][1]
        assert any("Motivazione" in label for label in payload["missing"])
        assert all("sl-" not in label for label in payload["covered"] + payload["missing"])
