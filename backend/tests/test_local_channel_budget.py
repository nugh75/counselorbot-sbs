"""Budget of the local context channel with realistic profile, notebook, history and sources.

The local profile is the production one (2026-12-04): qwen3.8 on Ollama,
16384-token window, 10000 input tokens, no assigned level. Each surface must
fit below the input budget, and the large channel must stay untouched.
The compact pedagogical contract keeps the local contracts within 1,000 tokens.
"""
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend import chat_logic, models
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.model_context import context_profile, fit_context
from backend.prompt_config import GUIDED_CHOICE_DIRECTIVE, GUIDED_CHOICE_DIRECTIVE_COMPACT
from backend.prompt_short_variants import seed_short_prompt_variants
from backend.tests.artifact_database import artifact_session

INPUT_BUDGET = 10000
PROFILES = {
    "ollama_num_ctx": "16384",
    "model_context_profiles": json.dumps({
        "ollama/qwen3.8:latest": {"compact": True, "input_tokens": INPUT_BUDGET, "context_tokens": 16384},
    }),
}
LOCAL = context_profile(PROFILES, "ollama", "qwen3.8:latest")
LARGE = context_profile(PROFILES, "deepseek", "deepseek-chat")

SENTENCE = ("Mi capita di rimandare lo studio quando la materia mi sembra difficile, poi recupero "
            "nei giorni prima della verifica e mi accorgo che avrei dovuto organizzarmi prima. ")
NOTEBOOK = "[NOTEBOOK]\n" + "\n".join(f"- {field}: {SENTENCE * 2}" for field in (
    "goal", "main_difficulty", "strengths", "context", "interests", "study_habits", "support", "next_step"))
KNOWLEDGE = "\n\n---\n\n".join(f"[SOURCE {n}] Fonte {n}\n{SENTENCE * 9}" for n in range(1, 7))
HISTORY = [turn for _ in range(10) for turn in (
    {"role": "user", "content": SENTENCE * 3}, {"role": "assistant", "content": SENTENCE * 8})]
PERSONA = "Sei un counselor riflessivo e caldo. " + SENTENCE * 5
SCORES = {
    "QSA": ", ".join(f"{code}: {n % 9 + 1}/9" for n, code in enumerate(
        ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "A1", "A2", "A3", "A4", "A5", "A6", "A7"])),
    "ZTPI": "T1: 3/9, T2: 7/9, T3: 5/9, T4: 2/9, T5: 8/9",
}


@pytest.fixture
def db():
    with artifact_session() as session:
        for instrument in ("QSA", "ZTPI", "IDEA"):
            chat_logic._ensure_questionnaire_guided_steps(session, instrument)
        seed_short_prompt_variants(session, {row.key: row for row in session.query(models.Config).all()})
        session.add(models.Counselor(slug="budget", name="Budget", persona=PERSONA, is_active=True))
        session.flush()
        yield session


def _prepare(db, instrument, phase, *, follow_up=False, mode=None):
    ai = SimpleNamespace(config={**{row.key: row.value for row in db.query(models.Config).all()}, **PROFILES})
    step = db.get(models.GuidedStep, phase) if phase else None
    counselor = db.query(models.Counselor).filter_by(slug="budget").one()
    request = ChatRequest(
        message=SENTENCE if follow_up or not phase else "", questionnaire_type=instrument, phase=phase,
        mode=mode or step.system_prompt_mode, language="it", use_phase_prompt=bool(phase) and not follow_up,
        counselor_id=counselor.id, scores_context=SCORES.get(instrument, ""))
    turn = prepare_chat_turn(db, ai, request, f"budget-{instrument}-{phase}", {"username": "budget.student"},
                             c_persona=PERSONA, counselor_name=counselor.name, include_history=False,
                             retrieval_context={"knowledge_context": KNOWLEDGE}, journey_override=NOTEBOOK)
    return turn, ai.context_data


CHAT_CASES = [
    ("QSA", "intro", False), ("QSA", "cognitive", False), ("QSA", "sl-elaboration", True),
    ("QSA", "sl-synthesis", False), ("ZTPI", "ztpi-intro", False), ("ZTPI", "ztpi-t1", True),
    ("IDEA", "idea-intro", False), ("IDEA", "idea-statement", True),
]


@pytest.mark.parametrize("instrument,phase,follow_up", CHAT_CASES)
def test_guided_chat_fits_the_local_budget(db, instrument, phase, follow_up):
    turn, data = _prepare(db, instrument, phase, follow_up=follow_up)
    _, _, _, report = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                  LOCAL, turn.max_tokens or 1500, context_data=data)
    assert report["prompt_variant"] == "ristretto"
    assert report["input_tokens"] < INPUT_BUDGET, report["blocks"]


def test_free_chat_fits_the_local_budget(db):
    turn, data = _prepare(db, "QSA", None, mode="free")
    _, _, _, report = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                  LOCAL, turn.max_tokens or 1500, context_data=data)
    assert report["input_tokens"] < INPUT_BUDGET, report["blocks"]


# Contratto pedagogico (2026-12-04): i contratti cambiano di proposito, quindi il
# canale grande non si confronta piu' con l'envelope di ieri. Lo snapshot va con
# la pagina di revisione: UPDATE_CONTRACT_SNAPSHOTS=1 lo riscrive.
SNAPSHOT_DIR = Path(__file__).resolve().parents[2] / "docs" / "prompts" / "contratto-pedagogico"
SNAPSHOT_CASES = {"intro": ("QSA", "intro", False), "esplorazione": ("QSA", "sl-elaboration", True),
                  "sintesi": ("QSA", "sl-synthesis", False)}
CONTRACT_BLOCKS = ("[TURN CONTRACT]", "[FACILITATION]", "[SELF-QUESTIONING]", "[GUIDED CHOICE]",
                   "[SESSION NOTES]", "[THINKING]", "[VISIBLE RESPONSE FORMAT]", "[SYNTHESIS ADVICE]")


@pytest.mark.parametrize("name", sorted(SNAPSHOT_CASES))
def test_large_channel_envelope_matches_the_reviewed_snapshot(db, name):
    instrument, phase, follow_up = SNAPSHOT_CASES[name]
    turn, data = _prepare(db, instrument, phase, follow_up=follow_up)
    system, message, history, _ = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                              LARGE, turn.max_tokens or 1500, context_data=data)
    assert (system, message, history) == (turn.system_prompt_final, turn.full_message, turn.history + HISTORY)
    assert GUIDED_CHOICE_DIRECTIVE in system
    snapshot = SNAPSHOT_DIR / f"dopo-{name}.txt"
    text = system + "\n\n=== MESSAGE ===\n" + message + "\n"
    if os.environ.get("UPDATE_CONTRACT_SNAPSHOTS"):
        snapshot.write_text(text, encoding="utf-8")
    assert snapshot.read_text(encoding="utf-8") == text, "UPDATE_CONTRACT_SNAPSHOTS=1 after reviewing the change"


@pytest.mark.parametrize("name", sorted(SNAPSHOT_CASES))
def test_local_channel_envelope_matches_the_reviewed_snapshot(db, name):
    # Forme compatte del contratto (#1134): cambiano solo con la pagina di revisione.
    instrument, phase, follow_up = SNAPSHOT_CASES[name]
    turn, data = _prepare(db, instrument, phase, follow_up=follow_up)
    system, message, _, _ = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                        LOCAL, turn.max_tokens or 1500, context_data=data)
    snapshot = SNAPSHOT_DIR / f"locale-{name}.txt"
    text = system + "\n\n=== MESSAGE ===\n" + message + "\n"
    if os.environ.get("UPDATE_CONTRACT_SNAPSHOTS"):
        snapshot.write_text(text, encoding="utf-8")
    assert snapshot.read_text(encoding="utf-8") == text, "UPDATE_CONTRACT_SNAPSHOTS=1 after reviewing the change"


def _contract_tokens(system):
    """Contract blocks in the spec's unit (UTF-8 bytes / 4)."""
    parts = re.split(r"(?m)(?=^\[[A-Z][A-Z0-9 _-]*\])", system)
    return sum(len(part.encode("utf-8")) for part in parts if part.startswith(CONTRACT_BLOCKS)) / 4


@pytest.mark.parametrize("instrument,phase,follow_up", CHAT_CASES)
def test_local_contracts_stay_within_a_thousand_tokens(db, instrument, phase, follow_up):
    turn, data = _prepare(db, instrument, phase, follow_up=follow_up)
    system, _, _, report = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                       LOCAL, turn.max_tokens or 1500, context_data=data)
    assert report["prompt_variant"] == "ristretto"
    assert GUIDED_CHOICE_DIRECTIVE_COMPACT in system and GUIDED_CHOICE_DIRECTIVE not in system
    assert _contract_tokens(system) <= 1000


@pytest.mark.parametrize("instrument,phase", [("QSA", "sl-synthesis"), ("ZTPI", "ztpi-t1")])
def test_local_channel_keeps_four_history_turns(db, instrument, phase):
    turn, data = _prepare(db, instrument, phase)
    _, _, history, _ = fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,
                                   LOCAL, turn.max_tokens or 1500, context_data=data)
    assert sum(1 for item in history if item["role"] == "user") >= 4


def _student(db, username="budget.student"):
    db.add(models.LearnerProfileRevision(username=username, data={
        field: SENTENCE * 2 for field in ("goal", "main_difficulty", "strengths", "context", "interests")}))
    for instrument in ("QSA", "ZTPI", "QAP"):
        db.add(models.QuestionnaireResult(session_id=f"budget-{instrument}", questionnaire_type=instrument,
                                          username=username, scores=None))
    db.flush()
    return username


def test_pick_up_the_thread_fits_the_local_budget(db):
    from backend import orientation
    history = [{"role": turn["role"], "content": turn["content"] * 2} for turn in HISTORY[-8:]]
    prepared = orientation.prepare_turn(db, SENTENCE, "it", history, None, _student(db))
    system, message, fitted_history, report = fit_context(
        prepared.system_prompt, prepared.message, prepared.history, LOCAL, 1500,
        context_data=prepared.service.context_data)
    assert report["prompt_variant"] == "ristretto"
    assert report["input_tokens"] < INPUT_BUDGET, report["blocks"]
    large = fit_context(prepared.system_prompt, prepared.message, prepared.history, LARGE, 1500,
                        context_data=prepared.service.context_data)
    assert large[:3] == (prepared.system_prompt, prepared.message, prepared.history)


@pytest.mark.parametrize("collection", ["counselorbot", "competenzestrategiche"])
def test_assistant_fits_the_local_budget(db, monkeypatch, collection):
    from unittest.mock import Mock
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend import auth, database
    from backend.routes import site_chat

    captured = {}
    service = Mock(chatgpt_model=None, personal_target=None, context_data=None)
    service.config = {**{row.key: row.value for row in db.query(models.Config).all()}, **PROFILES}

    def stream(message, system, mode, max_tokens=None, **kwargs):
        for name, profile in (("local", LOCAL), ("large", LARGE)):
            captured[name] = fit_context(system, message, [], profile, max_tokens or 1500,
                                         context_data=service.context_data)
        captured["envelope"] = (system, message)
        # Stop before the route logs the turn: the test never writes outside its schema.
        raise RuntimeError("captured")
        yield  # pragma: no cover

    service.stream_response.side_effect = stream
    results = [{"source": f"doc{n}.md", "title": f"Doc {n}", "text": SENTENCE * 9, "score": 0.9} for n in range(10)]
    monkeypatch.setattr(site_chat, "AIService", Mock(return_value=service))
    monkeypatch.setattr(site_chat, "get_index", Mock(return_value=Mock(search=Mock(return_value=results))))
    monkeypatch.setattr(site_chat.session_memory, "get_relevant_context", lambda *a, **k: SENTENCE * 12)
    monkeypatch.setattr(site_chat, "_portfolio_context", lambda *a: SENTENCE * 12)
    app = FastAPI()
    app.include_router(site_chat.router)
    app.dependency_overrides[auth.get_current_user] = lambda: {"username": "budget.student", "groups": [],
                                                              "authenticated": True, "is_admin": False}
    app.dependency_overrides[database.get_personal_ai_db] = lambda: db
    counselor = db.query(models.Counselor).filter_by(slug="budget").one()
    with TestClient(app) as client:
        response = client.post("/site-chat/stream", json={
            "message": SENTENCE, "collection": collection, "audience": "studente", "language": "it",
            "student_context": NOTEBOOK, "counselor_id": counselor.id})
    assert response.status_code == 200 and "local" in captured, response.text
    _, _, _, report = captured["local"]
    assert report["prompt_variant"] == "ristretto"
    assert report["input_tokens"] < INPUT_BUDGET, report["blocks"]
    assert captured["large"][:2] == captured["envelope"]
