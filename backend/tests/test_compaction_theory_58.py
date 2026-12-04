"""Compaction removes the whole optional theory block, internal headings too (#58).

The meta block carries its own bracketed heading (e.g. [PELLEREY
SELF-DIRECTION]); it is part of the theory, not a boundary before the next
top-level section. Step mandate, personal evidence, certified sources and JSON
contracts stay. No model is called.

    python -m pytest backend/tests/test_compaction_theory_58.py
"""
import json

from backend import chat_logic, models, schemas
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.model_context import context_profile, fit_context
from backend.prompt_audit import build_prompt_audit
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS, PELLEREY_SELF_DIRECTION
from backend.tests.artifact_database import artifact_session
from backend.tests.test_prompt_routing import ai  # noqa: F401 - pytest fixture

THEORY = PELLEREY_SELF_DIRECTION
META = "[META SYSTEM PROMPT]\n" + THEORY
PROTECTED_BEFORE = "[STEP MANDATE]\nAsk one question about the example."
PROTECTED_AFTER = (
    "[ESSENTIAL SESSION EVIDENCE]\nThe student studies in the afternoon.\n\n"
    "[CERTIFIED READINGS]\n[SOURCE 1] A certified book\n\n"
    "[IDEA MAP]\n{\"nodes\": [{\"id\": \"n1\"}]}\n\n"
    "[TURN CONTRACT]\nFollow the exact schema."
)
WITH_META = PROTECTED_BEFORE + "\n\n" + META + "\n\n" + PROTECTED_AFTER


def test_compact_removes_theory_even_with_its_own_internal_heading():
    system = WITH_META
    data = {"system": system, "fragments": {"meta": META}}
    fitted, _, _, report = fit_context(system, "message", [], {"compact": True}, 100, context_data=data)
    assert "[PELLEREY SELF-DIRECTION]" not in fitted
    assert "Directing yourself in study and work" not in fitted
    assert "optional_theory" in report["removed"]


def test_compact_keeps_mandate_evidence_sources_and_json_contracts():
    system = WITH_META
    data = {"system": system, "fragments": {"meta": META}}
    fitted, _, _, _ = fit_context(system, "message", [], {"compact": True}, 100, context_data=data)
    assert "[STEP MANDATE]\nAsk one question about the example." in fitted
    assert "The student studies in the afternoon." in fitted
    assert "[SOURCE 1] A certified book" in fitted
    assert '{"nodes": [{"id": "n1"}]}' in fitted
    assert "[TURN CONTRACT]\nFollow the exact schema." in fitted
    assert "PELLEREY" not in fitted


def test_compact_without_metadata_removes_the_same_whole_block():
    system = WITH_META
    data = {"system": system, "fragments": {"meta": META}}
    with_metadata, _, _, _ = fit_context(system, "message", [], {"compact": True}, 100, context_data=data)
    without_metadata, _, _, _ = fit_context(system, "message", [], {"compact": True}, 100)
    assert with_metadata == without_metadata
    assert "Directing yourself in study and work" not in without_metadata


def test_chat_streaming_preview_and_prompt_lab_share_the_compact_envelope(ai):
    with artifact_session() as db:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            db.add(models.Config(key=definition["key"], value=definition.get("default") or ""))
        db.flush()
        chat_logic._ensure_questionnaire_guided_steps(db, "QSA")
        db.flush()
        step = db.query(models.GuidedStep).filter_by(id="cognitive").one()
        ai.config.update(
            active_provider="ollama", model_name="compact-local",
            ai_fallback_targets="[]",
            model_context_profiles=json.dumps({"ollama/compact-local": {"compact": True}}),
        )
        request = ChatRequest(questionnaire_type="QSA", phase=step.id, mode=step.system_prompt_mode,
                              use_phase_prompt=True, language="it")
        prepared = prepare_chat_turn(db, ai, request, "compaction-parity", {},
                                     include_retrieval=False, include_history=False,
                                     create_anonymous_code=False)
        profile = context_profile(ai.config, "ollama", "compact-local")
        lab_system, _, lab_history, _ = fit_context(
            prepared.system_prompt_final, prepared.full_message, prepared.history,
            profile, prepared.max_tokens, context_data=ai.context_data,
        )
        seen = []
        def stream(message, system, model, **kwargs):
            seen.append(("stream", system))
            return [{"type": "content", "text": "ok"}]
        def call(message, system, model, **kwargs):
            seen.append(("chat", system))
            return "ok"
        ai._providers["ollama"].update(call=call, stream=stream)
        # Dispatch the message routes/chat.py sends, so the level variant applies as in production.
        ai.get_response(prepared.full_message, prepared.system_prompt_final, "generic",
                        history=prepared.history)
        list(ai.stream_response(prepared.full_message, prepared.system_prompt_final, "generic",
                                history=prepared.history))
        payload = schemas.PromptAuditRequest(
            questionnaire_type="QSA", phase=step.id, mode=step.system_prompt_mode,
            use_phase_prompt=True, language="it", include_knowledge=False, include_history=False,
        )
        audited = build_prompt_audit(db, payload, ai_service_cls=lambda _db: ai)["envelope"]
    dispatched = dict(seen)
    assert dispatched["chat"] == dispatched["stream"] == lab_system == audited["system_prompt_final"]
    assert lab_history == audited["history"]
    assert "[PELLEREY COGNITIVE FRAMEWORK]" not in lab_system
    assert "PELLEREY" not in lab_system
    assert "[TURN CONTRACT]" in lab_system
