"""F2 (#1160): una domanda sola per tappa dietro l'interruttore `no_follow_up`.

Spento il prompt è byte-identico; acceso l'apertura della tappa conserva la sua
domanda e i turni successivi la vietano, senza toccare accordi, consigli né i
prompt di passo personalizzati nel DB. Nessun modello viene mai chiamato.
"""
import pytest

from backend import models, prompt_config
from backend.ai_service import AIService
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.prompt_contract import (
    EXPLAIN_AND_CHECK,
    EXPLAIN_NO_CHECK,
    QUESTION_BUDGET_SENTINEL,
    question_budget,
    turn_contract,
)
from backend.tests.artifact_database import artifact_session

ALL_STEP_LISTS = (
    ("QPCC", prompt_config.DEFAULT_QPCC_GUIDED_STEPS),
    ("QAP", prompt_config.DEFAULT_QAP_GUIDED_STEPS),
    ("QPCS", prompt_config.DEFAULT_QPCS_GUIDED_STEPS),
    ("QSAR", prompt_config.DEFAULT_QSAR_GUIDED_STEPS),
    ("ZTPI", prompt_config.DEFAULT_ZTPI_GUIDED_STEPS),
    ("SAVICKAS", prompt_config.DEFAULT_SAVICKAS_GUIDED_STEPS),
    ("EVENTO_STUDIO", prompt_config.DEFAULT_EVENTO_STUDIO_GUIDED_STEPS),
    ("EVENTO_PROFESSIONALE", prompt_config.DEFAULT_EVENTO_PROFESSIONALE_GUIDED_STEPS),
    ("OBIETTIVO_STUDIO", prompt_config.DEFAULT_OBIETTIVO_STUDIO_GUIDED_STEPS),
    ("OBIETTIVO_DOCENZA", prompt_config.DEFAULT_OBIETTIVO_DOCENZA_GUIDED_STEPS),
    ("QSA", prompt_config.DEFAULT_GUIDED_STEPS),
)

ALL_STEPS = tuple(step for _, steps in ALL_STEP_LISTS for step in steps)
STEPS = {step["id"]: step for step in ALL_STEPS}
STUDENT = {"username": "no-follow-up-student", "groups": ["studenti"], "is_admin": False,
           "is_researcher": False, "authenticated": True}
ON = {"experimental_directives": "no_follow_up"}
OFF = {"experimental_directives": ""}


@pytest.fixture(scope="module")
def runtime():
    with artifact_session() as db:
        db.add_all(models.GuidedStep(**step) for step in ALL_STEPS)
        db.flush()
        ai = AIService(db)
        ai.config.update(active_provider="ollama", model_name="test-local")
        yield db, ai


@pytest.fixture(autouse=True)
def forbid_generation(monkeypatch):
    monkeypatch.setattr(AIService, "get_response", lambda *args, **kwargs: pytest.fail(
        "Contract tests must never generate a model response"))


def prepare(runtime, step, *, entry, directives=None, message="", session_id="synthetic-no-follow-up"):
    db, ai = runtime
    request = ChatRequest(
        questionnaire_type=step["questionnaire_type"], phase=step["id"],
        mode=step["system_prompt_mode"] if entry else "generic",
        use_phase_prompt=entry, message=message, language="it", guided_path="complete",
    )
    return prepare_chat_turn(
        db, ai, request, session_id, STUDENT, include_retrieval=False,
        include_history=False, create_anonymous_code=False, config_overrides=directives,
    )


@pytest.mark.parametrize("step", ALL_STEPS, ids=lambda step: step["id"])
def test_off_is_byte_identical(runtime, step):
    """Spenta la chiave l'envelope non cambia e non contiene il nuovo blocco."""
    for entry in (True, False):
        base = prepare(runtime, step, entry=entry, directives=None,
                       message="" if entry else "Continuo da qui.")
        off = prepare(runtime, step, entry=entry, directives=OFF,
                      message="" if entry else "Continuo da qui.")
        assert off.system_prompt_final == base.system_prompt_final
        assert QUESTION_BUDGET_SENTINEL not in off.system_prompt_final
        assert EXPLAIN_NO_CHECK[0] not in off.system_prompt_final
        assert EXPLAIN_NO_CHECK[1] not in off.system_prompt_final


def test_entry_turn_keeps_stage_question(runtime):
    """All'apertura resta la domanda di tappa, senza il controllo che la spiazzerebbe."""
    prepared = prepare(runtime, STEPS["sl-motivation"], entry=True, directives=ON)
    contract = prepared.components["turn_contract"]
    assert "Close by asking exactly ONE open question" in prepared.model_message
    assert "close with a check" not in contract
    assert "opening question" in contract
    assert question_budget(True) in contract


def test_later_turn_forbids_closing_question(runtime):
    """Il secondo turno chiude con il divieto della domanda finale come ultima istruzione."""
    prepared = prepare(runtime, STEPS["sl-motivation"], entry=False, directives=ON,
                       message="Di solito mi blocco quando il compito sembra troppo lungo.")
    contract = prepared.components["turn_contract"]
    assert QUESTION_BUDGET_SENTINEL in contract
    assert "do not end your reply with a question" in contract
    assert "close with a check" not in contract
    assert contract.rstrip().endswith(question_budget(False))


@pytest.mark.parametrize("phase", ["savickas-patto", "qpcc-intro", "sl-strategies"])
def test_agreement_and_advice_steps_unchanged(runtime, phase):
    """Accordi e consigli conservano la loro domanda, acceso o spento."""
    step = STEPS[phase]
    on = prepare(runtime, step, entry=True, directives=ON)
    off = prepare(runtime, step, entry=True, directives=OFF)
    assert on.components["turn_contract"] == off.components["turn_contract"]
    assert QUESTION_BUDGET_SENTINEL not in on.system_prompt_final


def test_custom_db_step_prompt_not_rewritten():
    """Un prompt di passo personalizzato resta intatto: si aggiunge solo il blocco."""
    custom = ("Personalizzato: in later turns ask the student about their own effort "
              "and keep this exact wording.")
    with artifact_session() as db:
        db.add(models.GuidedStep(id="sl-motivation", questionnaire_type="QSA", sort_order=5,
                                 label="Motivazione", prompt=custom,
                                 system_prompt_mode="second-level", color_theme="blue"))
        db.flush()
        ai = AIService(db)
        ai.config.update(active_provider="ollama", model_name="test-local")
        request = ChatRequest(questionnaire_type="QSA", phase="sl-motivation", mode="generic",
                              message="Vado avanti.", language="it", guided_path="complete")
        prepared = prepare_chat_turn(
            db, ai, request, "custom-no-follow-up", STUDENT, include_retrieval=False,
            include_history=False, create_anonymous_code=False, config_overrides=ON,
        )
        assert custom in prepared.system_prompt_final
        assert prepared.system_prompt_final.count("in later turns ask the student") == 1
        assert QUESTION_BUDGET_SENTINEL in prepared.components["turn_contract"]
        db.expire_all()
        assert db.query(models.GuidedStep).filter_by(id="sl-motivation").one().prompt == custom


def test_guided_ui_texts_exposes_the_switch():
    """Il client riceve la chiave: spenta di default, accesa dalla config."""
    import asyncio

    from backend.ai_service import AIService as RealAIService
    from backend.routes import chat as chat_routes

    # test_smoke (importato da altre suite) sostituisce chat_routes.AIService con
    # un fake legato al DB globale: qui serve quello vero, sul DB isolato.
    original = chat_routes.AIService
    chat_routes.AIService = RealAIService
    try:
        with artifact_session() as db:
            assert asyncio.run(chat_routes.get_guided_ui_texts(
                questionnaire_type="QSA", lang="it", db=db))["no_follow_up"] is False
        with artifact_session() as db:
            db.add(models.Config(key="experimental_directives", value="no_follow_up"))
            db.flush()
            assert asyncio.run(chat_routes.get_guided_ui_texts(
                questionnaire_type="QSA", lang="it", db=db))["no_follow_up"] is True
    finally:
        chat_routes.AIService = original


def test_compact_variant_has_budget():
    """Anche la forma compatta riceve il blocco, all'apertura e nei turni successivi."""
    later = turn_contract(language="it", questionnaire_type="QSA", phase="sl-motivation",
                          advice_allowed=False, no_follow_up=True, step_entry=False, compact=True)
    entry = turn_contract(language="it", questionnaire_type="QSA", phase="sl-motivation",
                          advice_allowed=False, no_follow_up=True, step_entry=True, compact=True)
    off = turn_contract(language="it", questionnaire_type="QSA", phase="sl-motivation",
                        advice_allowed=False, step_entry=False, compact=True)
    assert later.rstrip().endswith(question_budget(False, True))
    assert entry.rstrip().endswith(question_budget(True, True))
    assert QUESTION_BUDGET_SENTINEL in later and QUESTION_BUDGET_SENTINEL in entry
    assert QUESTION_BUDGET_SENTINEL not in off
