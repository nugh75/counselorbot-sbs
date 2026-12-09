"""Scelta delle strategie certificate con il modello decisionale: solo canale locale.

HTTP simulato, nessuna chiamata reale a Ollama. Database Postgres dedicato ai test
(stesse fixture di `test_certified_strategy_gating`).
"""
from types import SimpleNamespace

import httpx

from backend import decision_models
from backend.certified_strategy_service import certified_strategy_memory
from backend.tests.test_certified_strategy_gating import PREFIX, _reset, _strategy, _TestSession

ON = {"decision_strategy_ranking": "true", "ollama_ip": "http://ollama:11434", "decision_model": "d1"}


def _three(db):
    for slug in ("a", "b", "c"):
        _strategy(db, slug)


def _retrieve(db, ai, channel):
    return [
        entry["id"]
        for entry in certified_strategy_memory.retrieve(
            db, "ZTPI", scores_context="T2 8/9", query="non riesco a guardare avanti",
            ai_service=ai, channel=channel, message="non riesco a guardare avanti",
        )
    ]


def _fake_post(calls, probabilities=None, error=None):
    def post(url, json, timeout):
        calls.append((url, json, timeout))
        if error:
            raise error
        return httpx.Response(200, json={"answers": {"pick": {"probabilities": probabilities}}},
                              request=httpx.Request("POST", url))
    return post


def test_large_channel_is_unchanged_with_the_flag_on(monkeypatch):
    db = _TestSession()
    try:
        _three(db)
        calls = []
        monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, {}))
        baseline = _retrieve(db, SimpleNamespace(config={}), "grande")
        ai = SimpleNamespace(config=ON)
        assert _retrieve(db, ai, "grande") == baseline
        assert calls == []
        assert ai.last_strategy_selection == {"method": "default", "latency_ms": None}
    finally:
        _reset(db)


def test_local_channel_uses_the_ranking_without_none(monkeypatch):
    db = _TestSession()
    try:
        _three(db)
        calls = []
        probabilities = {"none": 0.6, f"{PREFIX}-c": 0.3, f"{PREFIX}-a": 0.08, f"{PREFIX}-b": 0.02}
        monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, probabilities))
        ai = SimpleNamespace(config=ON)
        assert _retrieve(db, ai, "locale") == [f"{PREFIX}-c", f"{PREFIX}-a"]
        url, payload, timeout = calls[0]
        assert url == "http://ollama:11434/v1/systemone" and timeout == 2.0
        assert payload["model"] == "d1"
        assert payload["state"]["student_message"] == "non riesco a guardare avanti"
        criteria = payload["questions"]["pick"]["criteria"]
        assert set(criteria) == {"none", f"{PREFIX}-a", f"{PREFIX}-b", f"{PREFIX}-c"}
        assert criteria[f"{PREFIX}-a"] == "Nome a. Che cosa fare, in concreto."
        assert ai.last_strategy_selection["method"] == "decision"
        assert isinstance(ai.last_strategy_selection["latency_ms"], int)
    finally:
        _reset(db)


def test_local_channel_falls_back_on_timeout_or_error(monkeypatch):
    db = _TestSession()
    try:
        _three(db)
        baseline = _retrieve(db, SimpleNamespace(config={}), "grande")
        for error in (httpx.TimeoutException("slow"), httpx.ConnectError("down")):
            calls = []
            monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, error=error))
            ai = SimpleNamespace(config=ON)
            assert _retrieve(db, ai, "locale") == baseline
            assert len(calls) == 1
            assert ai.last_strategy_selection["method"] == "default"
    finally:
        _reset(db)


def test_local_channel_with_the_flag_off_never_asks(monkeypatch):
    db = _TestSession()
    try:
        _three(db)
        calls = []
        monkeypatch.setattr(decision_models.httpx, "post", _fake_post(calls, {}))
        _retrieve(db, SimpleNamespace(config={}), "locale")
        assert calls == []
    finally:
        _reset(db)


def test_channel_follows_the_counselor_target():
    from backend.chat_preparation import _model_channel

    ai = SimpleNamespace(_selected_target=lambda provider, model: (provider, model))
    assert _model_channel(ai, "ollama", "qwen") == "locale"
    assert _model_channel(ai, "llamacpp", "default") == "locale"
    assert _model_channel(ai, "openrouter", "x") == "grande"
    assert _model_channel(None, "ollama", "qwen") == "grande"
