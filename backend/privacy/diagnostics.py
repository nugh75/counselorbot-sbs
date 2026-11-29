"""Startup check of the local privacy gateway, without changing the policy.

An Ollama host missing from ``PRIVACY_LOCAL_HOSTS`` or a NER model not pulled
blocks every external chat (the gateway refuses to send raw text to an
untrusted detector). Both failures were silent, so this module checks them
once and logs one explicit fix. It never makes a host trusted.

CLI (used by the school-server installer)::

    python -m backend.privacy.diagnostics
"""
from __future__ import annotations

import json
import logging

import httpx

from . import policy

logger = logging.getLogger(__name__)

_DEFAULT_OLLAMA = "http://localhost:11434"
_DEFAULT_MODEL = "qwen3:0.6b"

_STATE: dict = {"checked": False}


def _normalize_model(name: str) -> str:
    name = (name or "").strip()
    return name if ":" in name else name + ":latest"


def check(ollama_url: str | None, ner_model: str | None, *,
          transport=None, timeout: float = 3.0) -> dict:
    """Return the state and log one ERROR when the gateway would block chats."""
    base = (ollama_url or _DEFAULT_OLLAMA).rstrip("/")
    model = (ner_model or _DEFAULT_MODEL).strip()
    result = {
        "checked": True,
        "ollama_host": base,
        "ollama_local": policy.is_trusted_local(base),
        "ner_model": model,
        "ner_model_installed": None,
        "error": None,
    }
    if not result["ollama_local"]:
        result["error"] = "host_untrusted"
        _STATE.update(result)
        logger.error(
            "Privacy gateway: Ollama host %s is not a trusted local host, so the "
            "NER detector is refused and external chats are blocked. Fix: add it "
            "to PRIVACY_LOCAL_HOSTS (for example PRIVACY_LOCAL_HOSTS=%s).",
            base, base.split("//", 1)[-1].split(":", 1)[0])
        return result
    try:
        with httpx.Client(timeout=timeout, follow_redirects=False,
                          trust_env=False, transport=transport) as client:
            response = client.get(f"{base}/api/tags")
        response.raise_for_status()
        installed = {_normalize_model(m.get("name"))
                     for m in response.json().get("models", [])
                     if isinstance(m, dict)}
    except Exception as exc:
        result["error"] = "ollama_unreachable"
        _STATE.update(result)
        logger.error(
            "Privacy gateway: cannot reach Ollama at %s (%s), so the NER detector "
            "fails and external chats are blocked. Fix: set OLLAMA_BASE_URL to the "
            "local Ollama and add its host to PRIVACY_LOCAL_HOSTS.",
            base, exc)
        return result
    result["ner_model_installed"] = _normalize_model(model) in installed
    if not result["ner_model_installed"]:
        result["error"] = "model_missing"
        _STATE.update(result)
        logger.error(
            "Privacy gateway: NER model %s is not installed in Ollama at %s, so "
            "external chats are blocked. Fix: run `ollama pull %s`.",
            model, base, model)
        return result
    _STATE.update(result)
    return result


def state() -> dict:
    """Last startup result (read-only, no secrets)."""
    return dict(_STATE)


def main() -> int:
    from ..ai_service import AIService
    from ..database import SessionLocal

    db = SessionLocal()
    try:
        config = AIService(db).config
        result = check(config.get("ollama_ip"), config.get("pii_ner_model"))
    finally:
        db.close()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["error"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
