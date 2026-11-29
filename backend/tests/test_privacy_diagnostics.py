"""Startup privacy diagnostics: never change the policy, only report the fix."""
from __future__ import annotations

import httpx

from backend.privacy import diagnostics


def _tags(*names: str) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(200, json={"models": [{"name": name} for name in names]})

    return httpx.MockTransport(handler)


def test_trusted_host_with_model_is_ok(monkeypatch):
    monkeypatch.setenv("PRIVACY_LOCAL_HOSTS", "host.docker.internal")
    result = diagnostics.check("http://host.docker.internal:11434", "qwen3:0.6b",
                               transport=_tags("qwen3:0.6b"))
    assert result["ollama_local"] is True
    assert result["ner_model_installed"] is True
    assert result["error"] is None


def test_untrusted_host_blocks_without_calling_it(monkeypatch):
    monkeypatch.delenv("PRIVACY_LOCAL_HOSTS", raising=False)
    monkeypatch.delenv("TRUSTED_LOCAL_HOSTS", raising=False)

    def handler(request):  # pragma: no cover - must not be reached
        raise AssertionError("untrusted host must not be queried")

    result = diagnostics.check("http://203.0.113.4:11434", "qwen3:0.6b",
                               transport=httpx.MockTransport(handler))
    assert result["ollama_local"] is False
    assert result["error"] == "host_untrusted"


def test_missing_model_is_reported(monkeypatch):
    monkeypatch.setenv("PRIVACY_LOCAL_HOSTS", "host.docker.internal")
    result = diagnostics.check("http://host.docker.internal:11434", "qwen3:0.6b",
                               transport=_tags("llama3:8b"))
    assert result["ner_model_installed"] is False
    assert result["error"] == "model_missing"


def test_unreachable_ollama_is_reported(monkeypatch):
    monkeypatch.setenv("PRIVACY_LOCAL_HOSTS", "host.docker.internal")

    def handler(request):
        raise httpx.ConnectError("refused", request=request)

    result = diagnostics.check("http://host.docker.internal:11434", "qwen3:0.6b",
                               transport=httpx.MockTransport(handler))
    assert result["error"] == "ollama_unreachable"
    assert result["ner_model_installed"] is None


def test_model_without_a_tag_matches_latest(monkeypatch):
    monkeypatch.setenv("PRIVACY_LOCAL_HOSTS", "host.docker.internal")
    result = diagnostics.check("http://host.docker.internal:11434", "qwen3",
                               transport=_tags("qwen3:latest"))
    assert result["ner_model_installed"] is True


def test_state_is_the_last_result(monkeypatch):
    monkeypatch.setenv("PRIVACY_LOCAL_HOSTS", "host.docker.internal")
    diagnostics.check("http://host.docker.internal:11434", "qwen3:0.6b",
                      transport=_tags("qwen3:0.6b"))
    assert diagnostics.state()["ner_model"] == "qwen3:0.6b"
    assert diagnostics.state()["checked"] is True
