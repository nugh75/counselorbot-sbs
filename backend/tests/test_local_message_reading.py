"""Lettura del messaggio con il modello decisionale: solo canale locale.

HTTP simulato, nessuna chiamata reale a Ollama. Envelope realistico di
`test_local_channel_budget` (Postgres dedicato ai test).
"""
from types import SimpleNamespace

import httpx

from backend import decision_models, models
from backend.api_models import ChatRequest
from backend.chat_preparation import prepare_chat_turn
from backend.decision_models import READING_INSTRUCTIONS, reading_instructions
from backend.model_context import fit_context
from backend.tests.test_local_channel_budget import (  # noqa: F401 - fixture db
    HISTORY, LARGE, LOCAL, PERSONA, PROFILES, SCORES, SENTENCE, db,
)

ON = {"decision_message_reading": "true", "ollama_ip": "http://ollama:11434"}


def _noul(p):
    return {"type": "noul", "noul": p}


def _answers(gender=None, **nouls):
    answers = {key: _noul(p) for key, p in nouls.items()}
    answers["gender"] = {"type": "choice", "probabilities": gender or {"f": 0.1, "m": 0.1, "u": 0.8}}
    return answers


def test_priority_and_cap_of_three():
    every = _answers(distress=0.9, refuses=0.9, meaning=0.9, advice=0.9, move_on=0.9, gender={"f": 0.95})
    assert reading_instructions(every, "exploration") == ["distress", "refuses", "meaning"]
    assert reading_instructions(_answers(meaning=0.6, advice=0.7), "exploration") == ["meaning", "advice", "gender_neutral"]
    # Nel passo dei consigli la richiesta di consigli non ha bisogno di istruzioni.
    assert reading_instructions(_answers(advice=0.9), "advice") == ["gender_neutral"]
    assert reading_instructions(_answers(distress=0.49, move_on=0.9), "exploration") == ["gender_neutral"]


def test_gender_needs_eighty_percent():
    assert reading_instructions(_answers(gender={"f": 0.79, "m": 0.2}), "exploration") == ["gender_neutral"]
    assert reading_instructions(_answers(gender={"f": 0.8, "m": 0.2}), "exploration") == ["gender_f"]
    assert reading_instructions(_answers(gender={"m": 0.85}), "exploration") == ["gender_m"]


def _fake_post(calls, answers=None, error=None):
    def post(url, json, timeout):
        calls.append((url, json, timeout))
        if error:
            raise error
        return httpx.Response(200, json={"answers": answers}, request=httpx.Request("POST", url))
    return post


def test_none_from_the_client_means_no_instructions(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, error=httpx.ConnectError("down")))
    reading = decision_models.read_message(ON, "x" * 1000, "boh", "exploration")
    assert reading["instructions"] == [] and reading["text"] == "" and reading["reading"] == {}
    url, payload, _ = calls[0]
    assert url == "http://ollama:11434/v1/systemone" and payload["model"] == "tev1:4b-q4_K_M"
    assert payload["state"] == {"counselor_last_message": "x" * 600, "student_message": "boh"}
    assert set(payload["questions"]) == {"distress", "refuses", "meaning", "advice", "move_on", "gender"}


def _prepare(db, provider, config):
    ai = SimpleNamespace(
        config={**{row.key: row.value for row in db.query(models.Config).all()}, **PROFILES, **config},
        _selected_target=lambda p, m: (p, m),
    )
    counselor = db.query(models.Counselor).filter_by(slug="budget").one()
    request = ChatRequest(
        message=SENTENCE, questionnaire_type="QSA", phase="sl-elaboration",
        mode=db.get(models.GuidedStep, "sl-elaboration").system_prompt_mode, language="it",
        counselor_id=counselor.id, scores_context=SCORES["QSA"])
    turn = prepare_chat_turn(db, ai, request, "reading-QSA", {"username": "budget.student"},
                             c_persona=PERSONA, counselor_name=counselor.name, include_history=False,
                             retrieval_context={"knowledge_context": "[SOURCE 1] Fonte\n" + SENTENCE},
                             provider=provider, model="m")
    fit = lambda profile: fit_context(turn.system_prompt_final, turn.full_message, turn.history + HISTORY,  # noqa: E731
                                      profile, turn.max_tokens or 1500, context_data=ai.context_data)[0]
    return ai, fit


def test_large_channel_is_unchanged_with_the_flag_on(db, monkeypatch):
    calls = []
    monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, _answers(distress=0.9)))
    _, off = _prepare(db, "ollama", {})
    ai, on = _prepare(db, "deepseek", ON)
    assert calls == [] and ai.last_message_reading is None
    assert on(LARGE) == off(LARGE) and on(LOCAL) == off(LOCAL)


def test_local_channel_adds_the_instructions_to_the_compact_contract_only(db, monkeypatch):
    calls = []
    monkeypatch.setattr(decision_models.httpx, "post",
                        _fake_post(calls, _answers(distress=0.9, meaning=0.7, gender={"f": 0.9})))
    _, off = _prepare(db, "ollama", {})
    ai, on = _prepare(db, "ollama", ON)
    assert len(calls) == 1
    assert on(LARGE) == off(LARGE)
    local = on(LOCAL)
    for key in ("distress", "meaning", "gender_f"):
        assert READING_INSTRUCTIONS[key] in local
    assert local.index("[TURN CONTRACT]") < local.index(READING_INSTRUCTIONS["distress"])
    assert ai.last_message_reading["instructions"] == ["distress", "meaning", "gender_f"]
    assert ai.last_message_reading["reading"]["distress"] == 0.9
    assert isinstance(ai.last_message_reading["latency_ms"], int)


def test_local_channel_falls_back_when_the_reading_fails(db, monkeypatch):
    monkeypatch.setattr(decision_models.httpx, "post", _fake_post([], error=httpx.TimeoutException("slow")))
    _, off = _prepare(db, "ollama", {})
    ai, on = _prepare(db, "ollama", ON)
    assert on(LOCAL) == off(LOCAL)
    assert ai.last_message_reading["instructions"] == []
