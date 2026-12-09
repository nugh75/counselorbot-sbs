"""Pre-caricamento dei modelli locali all'apertura di uno strumento.

HTTP simulato, nessuna chiamata reale a Ollama, nessun database.
"""
import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi import BackgroundTasks

from backend import decision_models
from backend.routes import chat as chat_routes

BOTH = {"decision_strategy_ranking": "true", "decision_message_reading": "true", "ollama_ip": "http://ollama:11434"}


@pytest.fixture(autouse=True)
def _fresh_memory(monkeypatch):
    monkeypatch.setattr(decision_models, "_last_prewarm", {})


def _record(monkeypatch, error=None):
    calls = []

    def post(url, json, timeout):
        calls.append((url, json))
        if error:
            raise error
        return httpx.Response(200, json={"answers": {}}, request=httpx.Request("POST", url))

    monkeypatch.setattr(decision_models.httpx, "post", post)
    return calls


def test_one_decision_model_by_default_and_keep_alive_on_every_call(monkeypatch):
    calls = _record(monkeypatch)
    decision_models.prewarm(BOTH)
    assert [(url, body["model"], body["keep_alive"]) for url, body in calls] == [
        ("http://ollama:11434/v1/systemone", "tev1:4b-q4_K_M", "30m")]
    decision_models.ask({**BOTH, "decision_keep_alive": "1h"}, {}, {})
    assert calls[-1][1]["keep_alive"] == "1h"


def test_flags_off_load_nothing(monkeypatch):
    calls = _record(monkeypatch)
    decision_models.prewarm({"ollama_ip": "http://ollama:11434"}, counselor_model="qwen3.8")
    assert calls == []


def test_at_most_once_a_minute_per_model(monkeypatch):
    calls = _record(monkeypatch)
    now = [1000.0]
    monkeypatch.setattr(decision_models.time, "monotonic", lambda: now[0])
    decision_models.prewarm(BOTH)
    now[0] += 59
    decision_models.prewarm(BOTH)
    assert len(calls) == 1
    now[0] += 2
    decision_models.prewarm(BOTH)
    assert len(calls) == 2


def test_no_student_data_in_the_request(monkeypatch):
    calls = _record(monkeypatch)
    decision_models.prewarm(BOTH)
    body = calls[0][1]
    assert body["state"] == decision_models.PREWARM_STATE == {"student_message": "ok"}
    assert body["questions"] == decision_models.PREWARM_QUESTIONS


def test_errors_are_swallowed(monkeypatch):
    calls = _record(monkeypatch, error=httpx.ConnectError("down"))
    decision_models.prewarm({**BOTH, "local_counselor_prewarm": "true"}, counselor_model="qwen3.8")
    assert len(calls) == 2


def test_counselor_only_with_its_flag(monkeypatch):
    calls = _record(monkeypatch)
    decision_models.prewarm({"ollama_ip": "http://ollama:11434", "local_counselor_prewarm": "true"},
                            counselor_model="qwen3.8", counselor_options={"num_ctx": 16384}, counselor_keep_alive="5m")
    assert calls == [("http://ollama:11434/api/generate",
                      {"model": "qwen3.8", "keep_alive": "5m", "options": {"num_ctx": 16384}})]
    assert "prompt" not in calls[0][1]


def _route(monkeypatch, provider, config=BOTH):
    ai = SimpleNamespace(config=config, ollama_num_ctx=16384, ollama_keep_alive="5m",
                         _selected_target=lambda p, m: (provider, "qwen3.8"))
    monkeypatch.setattr(chat_routes, "AIService", lambda db, username=None: ai)
    monkeypatch.setattr(chat_routes, "_resolve_counselor", lambda db, cid: (provider, "qwen3.8", None, None, None, None, None))
    monkeypatch.setattr(chat_routes.class_access, "require_counselor", lambda *a: None)
    monkeypatch.setattr(chat_routes.personal_api, "bind_counselor", lambda *a: None)
    tasks = BackgroundTasks()
    chat_routes.prewarm_tool(chat_routes.PrewarmRequest(counselor_id=7), tasks, db=None, identity={})
    return tasks


def test_large_channel_schedules_nothing(monkeypatch):
    calls = _record(monkeypatch)
    assert _route(monkeypatch, "openrouter").tasks == []
    assert calls == []


def test_page_answer_does_not_wait_for_the_model(monkeypatch):
    calls = _record(monkeypatch)
    tasks = _route(monkeypatch, "ollama")
    # La risposta parte prima: alla fine dell'handler nessuna chiamata e' ancora partita.
    assert calls == [] and len(tasks.tasks) == 1
    task = tasks.tasks[0]
    task.func(*task.args, **task.kwargs)
    assert [url for url, _ in calls] == ["http://ollama:11434/v1/systemone"]
    assert json.dumps(task.kwargs["counselor_options"]) == '{"num_ctx": 16384}'
