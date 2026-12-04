"""Offline parity battery over every guided step and response language."""
import re
import json

import pytest
from fastapi import HTTPException

from backend import models, schemas
from backend.ai_service import AIService
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.journey_context import SYNTHESIS_STEPS
from backend.model_context import context_profile, fit_context
from backend.prompt_audit import build_prompt_audit, run_prompt_audit_live
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.reasoning_profiles import resolve_plan
from backend.tests.test_smoke import _TestSession, _ensure_guided_steps
from backend.tests.artifact_database import artifact_session


def test_all_steps_and_languages_use_identical_runtime_and_audit_preparation():
    for qtype in ("QSA", "QSAr", "ZTPI", "SAVICKAS", "QPCS", "QPCC", "QAP", "IDEA"):
        _ensure_guided_steps(qtype)
    db = _TestSession()
    try:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            if not db.query(models.Config).filter_by(key=definition["key"]).first():
                db.add(models.Config(key=definition["key"], value=definition["default"]))
        db.flush()
        ai = AIService(db)
        ai.config.update(active_provider="ollama", model_name="test-local", ollama_num_ctx="32768")
        class FixedAI:
            def __new__(cls, _db):
                return ai
        # The database is shared with the rest of the suite, which adds its own steps:
        # only the factory steps are checked here.
        from backend import chat_logic
        factory_ids = {
            step["id"]
            for steps_list in (
                chat_logic.DEFAULT_GUIDED_STEPS, chat_logic.DEFAULT_QSAR_GUIDED_STEPS,
                chat_logic.DEFAULT_ZTPI_GUIDED_STEPS, chat_logic.DEFAULT_SAVICKAS_GUIDED_STEPS,
                chat_logic.DEFAULT_QPCS_GUIDED_STEPS, chat_logic.DEFAULT_QPCC_GUIDED_STEPS,
                chat_logic.DEFAULT_QAP_GUIDED_STEPS, chat_logic.DEFAULT_IDEA_GUIDED_STEPS,
            )
            for step in steps_list
        }
        steps = [s for s in db.query(models.GuidedStep).all() if s.id in factory_ids]
        # 71 = i percorsi di fabbrica, con la lettura del profilo aggiunta a
        # QPCS, QPCC e QAP e il passo «Strategie e consigli» nei sei percorsi a
        # fattori (#749).
        assert len(steps) == 71
        for step in steps:
            for lang in ("it", "en", "es", "fr", "de", "sv"):
                for length in ("short", "medium", "long"):
                    payload = schemas.PromptAuditRequest(
                        questionnaire_type=step.questionnaire_type, phase=step.id,
                        mode=step.system_prompt_mode, use_phase_prompt=True, language=lang,
                        include_knowledge=False, response_length=length,
                        idea_variant="concept", idea_budget=8,
                    )
                    request = ChatRequest(**payload.model_dump())
                    actual = prepare_chat_turn(db, ai, request, "parity", {},
                                               include_retrieval=False, include_history=False,
                                               create_anonymous_code=False)
                    # Local channel: the audit fits with the Ristretto variants of this envelope.
                    data = ai.context_data
                    audited = build_prompt_audit(db, payload, ai_service_cls=FixedAI)
                    plan = resolve_plan("test-local", disable_thinking=ai.disable_thinking,
                                        requested_max_tokens=actual.max_tokens, fallback_max_tokens=700)
                    sys, msg, history, _report = fit_context(
                        actual.system_prompt_final, actual.full_message, actual.history,
                        context_profile(ai.config, "ollama", "test-local"), plan.max_tokens, context_data=data,
                    )
                    assert audited["envelope"] == {"system_prompt_final": sys, "full_message": msg, "history": history}, (step.id, lang, length)
                    assert audited["resolved"]["max_tokens"] == actual.max_tokens
                    assert f"Response language: {lang}" in sys
                    if step.questionnaire_type == "QSAr":
                        assert not re.search(r"\b[AC][1-7]\b", actual.components.get("meta_system_prompt", ""))
                    if step.questionnaire_type == "IDEA":
                        assert "Reply with exactly [[AVANZA_STEP]]" not in sys
                        assert '"add_nodes"' in sys and '"add_edges"' in sys
                        assert '"source"' in sys and '"target"' in sys
                        assert "your narrowing question in the same reply, after the block" not in sys
                        assert actual.effective_response_length == length
                        assert actual.max_tokens >= 1456
                    errors = {item["code"] for item in audited["warnings"]}
                    assert not errors & {"qsar_foreign_factors", "idea_linear_navigation", "conflicting_output_counts", "conflicting_language", "unresolved_persona", "unconditional_advice"}, (step.id, lang, errors)
    finally:
        db.rollback()
        db.close()


def test_dry_run_replays_material_and_history_without_writes_or_retrieval(monkeypatch, tmp_path):
    from backend import chat_logic, chat_preparation
    from backend.memory_service import SessionMemory
    memory = SessionMemory(memory_dir=tmp_path)
    memory.record_interaction('captured', user_message='Early example retained', bot_response='A previous reflection', transcript_user='Early example retained')
    before = {path.name: (path.read_bytes(), path.stat().st_mtime_ns) for path in tmp_path.iterdir()}
    monkeypatch.setattr(chat_logic, 'session_memory', memory)
    monkeypatch.setattr(chat_preparation, '_retrieved_context', lambda *args, **kwargs: pytest.fail('dry run must not retrieve'))
    captured = {'knowledge_context': 'Captured source material', 'skills_blocks': {'section': ['Captured operative skill']}}
    with artifact_session() as db:
        ai = AIService(db)
        ai.config.update(active_provider='ollama', model_name='test-local')
        payload = schemas.PromptAuditRequest(session_id='captured', message='Reflect on my example', include_history=True, include_knowledge=True, retrieval_context=captured)
        audited = build_prompt_audit(db, payload, ai_service_cls=lambda _db: ai)
        assert 'Captured source material' in audited['envelope']['system_prompt_final']
        assert 'Captured operative skill' in audited['envelope']['system_prompt_final']
        assert audited['envelope']['history'][0]['content'] == 'Early example retained'
        assert not db.new and not db.dirty
    assert {path.name: (path.read_bytes(), path.stat().st_mtime_ns) for path in tmp_path.iterdir()} == before


def test_live_audit_fallback_receives_original_history(monkeypatch, tmp_path):
    from backend import chat_logic
    from backend.memory_service import SessionMemory
    memory = SessionMemory(memory_dir=tmp_path)
    early = 'EARLY_EVIDENCE ' + 'example ' * 600
    memory.record_interaction('fallback', user_message=early, bot_response='Previous reply', transcript_user=early)
    monkeypatch.setattr(chat_logic, 'session_memory', memory)
    with artifact_session() as db:
        ai = AIService(db)
        ai.config.update(active_provider='ollama', model_name='small', ai_fallback_targets=json.dumps([{'provider':'ollama','model':'large'}]), model_context_profiles=json.dumps({'ollama/small': {'context_tokens':2048}, 'ollama/large':{'context_tokens':32768}}))
        def answer(message, system, model, **kwargs):
            assert model == 'large'
            assert 'EARLY_EVIDENCE' in kwargs['history'][0]['content']
            return 'La tua esperienza offre un esempio concreto da approfondire.'
        ai._providers['ollama']['call'] = answer
        payload = schemas.PromptAuditRequest(session_id='fallback', message='Please reflect', include_history=True, include_knowledge=False)
        result = run_prompt_audit_live(db, payload, ai_service_cls=lambda _db: ai)
        assert result['resolved']['model'] == 'large'
        assert result['resolved']['context_budget']['history_messages_dropped'] == 0
        assert 'EARLY_EVIDENCE' in result['envelope']['history'][0]['content']


def test_only_the_synthesis_opens_on_life_and_work():
    """QSA, QSAr e QPCC chiudevano sul metodo di studio e basta: la prospettiva
    di vita e professione viveva solo in QAP, ZTPI, SAVICKAS e nell'area 5 del
    QPCS. Taccuino e Portfolio erano gia' nell'envelope, ma nessuno chiedeva di
    usarli per collegare un filo al perche' dello studente."""
    for qtype in ("QSA", "QSAr", "QPCS", "QPCC", "QAP", "ZTPI", "SAVICKAS", "IDEA"):
        _ensure_guided_steps(qtype)
    db = _TestSession()
    try:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            if not db.query(models.Config).filter_by(key=definition["key"]).first():
                db.add(models.Config(key=definition["key"], value=definition["default"]))
        db.flush()
        ai = AIService(db)
        ai.config.update(active_provider="ollama", model_name="test-local")
        carried = set()
        for step in db.query(models.GuidedStep).all():
            request = ChatRequest(questionnaire_type=step.questionnaire_type, phase=step.id,
                                  mode=step.system_prompt_mode, use_phase_prompt=True, language="it")
            prepared = prepare_chat_turn(db, ai, request, "perspective", {},
                                         include_retrieval=False, include_history=False,
                                         create_anonymous_code=False)
            is_synthesis = step.id in SYNTHESIS_STEPS or step.system_prompt_mode.endswith("-summary")
            assert ("[PERSPECTIVE]" in prepared.system_prompt_final) == is_synthesis, step.id
            if is_synthesis:
                carried.add(step.id)
        # La chiusura di ogni strumento deve arrivarci: nessuno resta sul metodo.
        # QPCC e QAP hanno le stesse sintesi nei default e in produzione.
        assert {"sl-synthesis", "qsar-synthesis", "qpcs-sintesi", "qpcc-sintesi",
                "qap-sintesi", "ztpi-btp", "savickas-final", "idea-synthesis"} <= carried
    finally:
        db.close()


def test_free_chat_without_a_phase_carries_the_profile_and_no_step():
    # The free chat sends no `phase`: it is prepared like any chat outside the
    # guided path, with the scores in the context and no step instructions.
    with artifact_session() as db:
        ai = AIService(db)
        ai.config.update(active_provider='ollama', model_name='test-local')
        request = ChatRequest(
            message='Come leggo il mio punteggio C1?', mode='generic', questionnaire_type='QSA',
            scores_context='- C1: 7/9\n- C2: 2/9', language='it', session_id='free-chat', response_format='bullets',
        )
        prepared = prepare_chat_turn(db, ai, request, 'free-chat', {'username': 'free'}, include_retrieval=False, include_history=False)
        assert prepared.step_label in (None, '')
        assert prepared.effective_message == 'Come leggo il mio punteggio C1?'
        assert 'C1' in prepared.system_prompt_final and '7' in prepared.system_prompt_final


def test_free_chat_turn_uses_its_own_prompt_and_contract_and_no_step_prompts():
    # #754: the free chat sends mode `free` without a phase. It gets the free chat
    # system prompt and turn contract, never the step prompts or the step contract.
    from backend.prompt_config import (
        DEFAULT_FREE_CHAT_CONTRACT, DEFAULT_SYSTEM_PROMPT_FREE_CHAT, DEFAULT_SYSTEM_PROMPT_GENERIC,
        GUIDED_CHOICE_DIRECTIVE,
    )
    _ensure_guided_steps("QSA")
    db = _TestSession()
    try:
        ai = AIService(db)
        ai.config.update(active_provider='ollama', model_name='test-local')
        request = ChatRequest(
            message='Come leggo il mio punteggio C1?', mode='free', questionnaire_type='QSA',
            scores_context='- C1: 7/9\n- C2: 2/9', language='it', session_id='free-chat-754', response_format='bullets',
        )
        prepared = prepare_chat_turn(db, ai, request, 'free-chat-754', {'username': 'free'},
                                     include_retrieval=False, include_history=False)
        final = prepared.system_prompt_final
        assert prepared.prompt_key == 'prompt_free_chat'
        assert DEFAULT_SYSTEM_PROMPT_FREE_CHAT[:80] in final
        assert DEFAULT_SYSTEM_PROMPT_GENERIC not in final
        assert DEFAULT_FREE_CHAT_CONTRACT.splitlines()[1] in final
        assert 'Response language: it.' in final
        assert '[TURN CONTRACT]' not in final
        assert '[[AVANZA_STEP]]' not in final
        assert '[GUIDED PATH]' not in final
        assert GUIDED_CHOICE_DIRECTIVE.strip()[:60] not in final
        assert '[ADVICE DISTRIBUTION]' not in final
        for step in db.query(models.GuidedStep).filter_by(questionnaire_type='QSA').all():
            assert not step.prompt or step.prompt.strip()[:80] not in final, step.id
        assert prepared.step_label in (None, '')
        assert 'C1' in final and '7' in final
    finally:
        db.close()


def test_free_chat_contract_is_editable_in_administration():
    from backend.chat_preparation import free_chat_contract
    from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS, DEFAULT_FREE_CHAT_CONTRACT, MODE_TO_SYSTEM_PROMPT_KEY
    keys = {item['key'] for item in ALL_CONFIG_TEXT_DEFINITIONS}
    assert {'prompt_free_chat', 'prompt_free_chat_contract'} <= keys
    assert MODE_TO_SYSTEM_PROMPT_KEY['free'] == 'prompt_free_chat'
    assert free_chat_contract({}, 'en').startswith(DEFAULT_FREE_CHAT_CONTRACT)
    assert free_chat_contract({'prompt_free_chat_contract': 'Custom rules.'}, 'en') == 'Custom rules.\nResponse language: en.'


def test_invalid_phase_is_preview_only():
    with artifact_session() as db:
        payload = schemas.PromptAuditRequest(use_phase_prompt=True, phase='missing-step', include_knowledge=False)
        assert not build_prompt_audit(db, payload)['resolved']['runtime_valid']
        with pytest.raises(HTTPException) as exc:
            run_prompt_audit_live(db, payload)
        assert exc.value.status_code == 400


def test_deliberate_compact_profile_keeps_removal_evidence_without_capacity_warning(monkeypatch):
    import backend.model_context as audit
    original = audit.fit_context
    dropped = [0]
    def compact_fit(*args, **kwargs):
        system, message, history, report = original(*args, **kwargs)
        return system, message, history, {**report, 'compact': True, 'removed': ['optional-background'], 'history_messages_dropped': dropped[0]}
    monkeypatch.setattr(audit, 'fit_context', compact_fit)
    _ensure_guided_steps('QSA')
    with _TestSession() as db:
        result = build_prompt_audit(db, schemas.PromptAuditRequest(questionnaire_type='QSA', phase='intro', mode='intro', include_knowledge=False))
        assert not any(w['code'] == 'context_reduced' for w in result['warnings'])
        assert result['resolved']['context_budget']['removed'] == ['optional-background']
        dropped[0] = 1
        reduced = build_prompt_audit(db, schemas.PromptAuditRequest(questionnaire_type='QSA', phase='intro', mode='intro', include_knowledge=False))
        assert any(w['code'] == 'context_reduced' for w in reduced['warnings'])
