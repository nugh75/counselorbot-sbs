"""Canonical QPCS profile across imports, guided turns and existing installs."""

import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend import models, prompt_config, qpcs, schemas, scoring_service
from backend.ai_service import AIService
from backend.api_models import ChatRequest
from backend.chat_logic import _phase_factor_codes
from backend.chat_preparation import prepare_chat_turn
from backend.qpcs_alignment import _legacy, apply_plan, make_plan
from backend.qsa_extractor import QUESTIONNAIRE_FACTORS, _validate_scores
from backend.questionnaire_catalog import INSTRUMENT_CATALOG_DEFAULTS
from backend.tests.artifact_database import artifact_session

SCORES = dict(zip(qpcs.CODES, (1, 9, 3, 4, 5, 6), strict=True))
LEGACY_SCORES = {f"S{i}": 5 for i in range(1, 6)}


def test_qpcs_catalog_matches_import_and_frontend():
    assert qpcs.CODES == ("F1", "F2", "F3", "F4", "F5", "F6")
    assert tuple(qpcs.STEP_CODES.values()) == tuple((code,) for code in qpcs.CODES)
    catalog = INSTRUMENT_CATALOG_DEFAULTS["QPCS"]
    assert tuple(factor["code"] for factor in catalog["factors"]) == qpcs.CODES
    assert all(factor["orientation"] == "resource" for factor in catalog["factors"])
    assert not catalog["items"]
    assert QUESTIONNAIRE_FACTORS["QPCS"] == qpcs.CODES
    assert _validate_scores(SCORES, qpcs.CODES) == SCORES
    root = Path(__file__).parents[2]
    items = root / "questionari/item_catalog/qpcs.json"
    if items.exists():
        archive = json.loads(items.read_text())
        assert len(archive["items"]) == archive["n_items"] == 55
        assert archive["report_scale"] == {"type": "stanine", "min": 1, "max": 9}
        assert archive["factors"] == qpcs.FACTORS
        assert all(item["factor"] is None for item in archive["items"])
    schema = root / "frontend/src/lib/qpcs-schema.json"
    if schema.exists():
        assert json.loads(schema.read_text()) == qpcs.FACTORS


@pytest.mark.parametrize("invalid", [
    LEGACY_SCORES, {"F1": 5}, {**SCORES, "F2": True}, {**SCORES, "F2": 1.5},
    {**SCORES, "F2": 0}, {**SCORES, "F2": 10}, {**SCORES, "S1": 8},
])
def test_new_qpcs_results_require_six_integer_stanines(invalid):
    for model in (schemas.QuestionnaireResultCreate, schemas.PracticeResultCreate):
        with pytest.raises(ValidationError):
            model(session_id="test", questionnaire_type="QPCS", scores=invalid)
        assert model(session_id="test", questionnaire_type="QPCS", scores=SCORES).scores == SCORES


def test_qpcs_guided_steps_keep_factors_scoped_and_f2_direct():
    with artifact_session() as db:
        db.add_all(models.GuidedStep(**step) for step in prompt_config.DEFAULT_QPCS_GUIDED_STEPS)
        db.flush()
        ai = AIService(db)
        ai.config.update(active_provider="ollama", model_name="test-local")
        score_text = "\n".join(f"- {code} (wrong label): {value}/9" for code, value in SCORES.items())
        for phase, (code,) in qpcs.STEP_CODES.items():
            assert _phase_factor_codes(db, phase) == {code}
            request = ChatRequest(
                questionnaire_type="QPCS", phase=phase, use_phase_prompt=True,
                language="it", scores_context=score_text,
            )
            turn = prepare_chat_turn(db, ai, request, "fixture", {},
                                     include_retrieval=False, include_history=False, create_anonymous_code=False)
            assert "[CANONICAL QPCS PROFILE]" in turn.system_prompt_final
            assert "A high F2 is a perceived resource" in turn.system_prompt_final
            assert "wrong label" not in turn.model_scores_context
            assert turn.message_scores_context.strip() == f"- {code} ({qpcs.names()[code]}): {SCORES[code]}/9"
        assert qpcs.score_context(score_text.replace("1/9", "1.0/9")) == qpcs.score_context(score_text)
        for invalid in ("S1: 5/9", score_text + "\n- F1: 5/9", score_text.replace("1/9", "-1/9")):
            request = ChatRequest(questionnaire_type="QPCS", phase="qpcs-profilo", scores_context=invalid)
            with pytest.raises(HTTPException) as error:
                prepare_chat_turn(db, ai, request, "fixture", {}, include_retrieval=False, include_history=False)
            assert error.value.detail == qpcs.LEGACY_DETAIL


def test_existing_install_alignment_is_reviewable_reversible_and_keeps_profiles():
    legacy = _legacy()
    phase = "qpcs-emozioni"
    with artifact_session() as db:
        db.add(models.Instrument(code="QPCS", is_active=True, name_en="QPCS", status="experimental"))
        db.add_all(models.GuidedStep(**step) for step in legacy["steps"].values())
        db.add_all(models.Config(key=key, value=value) for key, value in legacy["configs"].items())
        item = models.QuestionnaireItem(instrument_code="QPCS", item_number=1, factor_code="S1",
                                        text_en="Replacement", active=True)
        result = models.QuestionnaireResult(session_id="old", questionnaire_type="QPCS",
                                             username="fixture", scores=LEGACY_SCORES)
        question = models.GuidedStepQuestion(questionnaire_type="QPCS", step_id=phase,
                                             language="it", text=legacy["questions"][phase]["it"][0])
        db.add_all([item, result, question])
        db.commit()
        custom_step = db.get(models.GuidedStep, "qpcs-fiducia")
        custom_step.prompt = "Personalised prompt"
        db.commit()
        assert not scoring_service.locale_available(db, "QPCS", "en")
        with pytest.raises(scoring_service.ScoringError):
            scoring_service.compute_profile(db, "QPCS", "en", {1: 3})
        plan = make_plan(db)
        assert "step prompt:qpcs-fiducia" in plan["preserved"]
        question.text = "Administrator edited after plan"
        db.commit()
        with pytest.raises(ValueError, match="changed since review"):
            apply_plan(db, plan)
        assert db.get(models.GuidedStep, "qpcs-prospettiva") is None
        assert item.active
        question.text = legacy["questions"][phase]["it"][0]
        db.commit()
        assert apply_plan(db, plan) > 0
        assert db.get(models.GuidedStep, "qpcs-prospettiva").sort_order == 6
        assert question.is_active and question.text not in legacy["questions"][phase]["it"]
        assert not item.active
        assert result.scores == LEGACY_SCORES
        assert custom_step.prompt == "Personalised prompt"
        assert not make_plan(db)["changes"]
        assert apply_plan(db, plan, rollback=True) > 0
        assert db.get(models.GuidedStep, "qpcs-prospettiva") is None
        assert item.active and result.scores == LEGACY_SCORES
        assert question.text == legacy["questions"][phase]["it"][0]
