"""Step-entry transition signal for QPCS and IDEA (#60).

The full step mandate lives once in the system prompt. The user turn carries a
short transition signal instead of repeating the mandate (default). Setting
`step_transition_signal=full` restores the previous double injection. No model
is called.

    python -m pytest backend/tests/test_step_transition_60.py
"""
import pytest

from backend import chat_logic, models, qpcs
from backend.ai_service import AIService
from backend.api_models import ChatRequest
from backend.chat_logic import STEP_TRANSITION_SIGNAL
from backend.chat_preparation import prepare_chat_turn
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.tests.artifact_database import artifact_session

INSTRUMENTS = ("QPCS", "IDEA")


@pytest.fixture(scope="module")
def database():
    with artifact_session() as db:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            db.add(models.Config(key=definition["key"], value=definition.get("default") or ""))
        db.flush()
        for instrument in INSTRUMENTS:
            chat_logic._ensure_questionnaire_guided_steps(db, instrument)
        db.flush()
        yield db


def _steps(db):
    return [
        step
        for instrument in INSTRUMENTS
        for step in db.query(models.GuidedStep)
        .filter(models.GuidedStep.questionnaire_type == instrument)
        .order_by(models.GuidedStep.sort_order.asc())
        .all()
    ]


def _transition_steps(db):
    return [
        step for step in _steps(db)
        if (step.system_prompt_mode or "").startswith(("qpcs-", "idea-"))
    ]


def _entry(db, ai, step, *, scores=""):
    request = ChatRequest(
        message="",
        questionnaire_type=step.questionnaire_type,
        phase=step.id,
        mode=step.system_prompt_mode,
        use_phase_prompt=True,
        language="it",
        scores_context=scores,
    )
    return prepare_chat_turn(
        db, ai, request, f"entry-{step.id}", {},
        include_retrieval=False, include_history=False, create_anonymous_code=False,
    )


def test_default_keeps_the_full_mandate_once_and_adds_a_short_signal(database):
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local")
    for step in _transition_steps(database):
        turn = _entry(database, ai, step)
        mandate = (step.prompt or "").strip()
        assert mandate
        assert turn.system_prompt_final.count(mandate) == 1, step.id
        assert mandate not in turn.full_message, step.id
        assert STEP_TRANSITION_SIGNAL in turn.full_message, step.id
        assert (turn.system_prompt_final + "\n\n" + turn.full_message).count(mandate) == 1, step.id


def test_short_signal_keeps_the_mandate_when_the_system_prompt_omits_it(database, monkeypatch):
    """The signal never drops the only copy of the mandate.

    Simulates a system prompt that does not assemble the step instruction while
    the request still carries it: the user turn must keep the full mandate.
    """
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local", step_transition_signal="short")
    step = database.query(models.GuidedStep).filter_by(id="qpcs-comunicazione").one()
    original = chat_logic.instruction_parts

    def without_step_instruction(request, system_prompt, step_instruction, persona, meta, component_flags):
        return original(request, system_prompt, "", persona, meta, component_flags)

    monkeypatch.setattr(chat_logic, "instruction_parts", without_step_instruction)
    turn = _entry(database, ai, step)
    mandate = (step.prompt or "").strip()
    assert mandate not in turn.system_prompt_final
    assert mandate in turn.full_message
    assert STEP_TRANSITION_SIGNAL not in turn.full_message


def test_qpcs_scores_still_travel_in_the_user_turn(database):
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local")
    step = database.query(models.GuidedStep).filter_by(id="qpcs-comunicazione").one()
    labels = qpcs.names("it")
    scores = "\n".join(f"- {code} ({label}): 4/9" for code, label in labels.items())
    turn = _entry(database, ai, step, scores=scores)
    # The official profile reaches each step scoped to its factor (qpcs.STEP_CODES).
    assert f"- F1 ({labels['F1']}): 4/9" in turn.full_message
    assert STEP_TRANSITION_SIGNAL in turn.full_message
    assert (step.prompt or "").strip() not in turn.full_message


def test_full_mode_restores_the_previous_double_injection(database):
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local", step_transition_signal="full")
    for step in _transition_steps(database):
        turn = _entry(database, ai, step)
        mandate = (step.prompt or "").strip()
        assert mandate in turn.system_prompt_final, step.id
        assert mandate in turn.full_message, step.id
        assert STEP_TRANSITION_SIGNAL not in turn.full_message, step.id
        assert (turn.system_prompt_final + "\n\n" + turn.full_message).count(mandate) == 2, step.id


def test_step_prompt_component_off_keeps_the_mandate_in_the_user_turn(database):
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local", step_transition_signal="short")
    step = database.query(models.GuidedStep).filter_by(id="idea-evidence").one()
    key = chat_logic.prompt_component_config_key("IDEA", step.id)
    database.add(models.Config(key=key, value='{"step_prompt": false}'))
    database.flush()
    try:
        turn = _entry(database, ai, step)
        mandate = (step.prompt or "").strip()
        assert mandate not in turn.system_prompt_final
        assert mandate in turn.full_message
        assert STEP_TRANSITION_SIGNAL not in turn.full_message
    finally:
        database.query(models.Config).filter_by(key=key).delete()
        database.flush()


def test_follow_up_turns_are_unchanged(database):
    ai = AIService(database)
    ai.config.update(active_provider="ollama", model_name="test-local")
    step = database.query(models.GuidedStep).filter_by(id="qpcs-emozioni").one()
    request = ChatRequest(
        message="Non mi sento a mio agio a parlare in pubblico.",
        questionnaire_type="QPCS",
        phase=step.id,
        mode=step.system_prompt_mode,
        use_phase_prompt=False,
        language="it",
    )
    turn = prepare_chat_turn(
        database, ai, request, "follow-up", {},
        include_retrieval=False, include_history=False, create_anonymous_code=False,
    )
    assert turn.full_message == "Non mi sento a mio agio a parlare in pubblico."
    assert STEP_TRANSITION_SIGNAL not in turn.full_message
