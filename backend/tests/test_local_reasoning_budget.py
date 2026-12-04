"""Local models shrink or switch off reasoning instead of failing on context.

Production case (2026-12-04, log 13858/13860): qwen4:latest on Ollama, 16384
window, legacy reasoning reserve 6000 + answer 4000, essential input ~7500.
"""
import pytest

from backend.model_context import (
    ContextCapacityError,
    context_profile,
    fit_context,
    fit_planned_context,
    validate_routing_config,
)
from backend.reasoning_profiles import resolve_plan

CONFIG = {"ollama_num_ctx": "16384"}
LOCAL = context_profile(CONFIG, "ollama", "qwen4:latest")
LARGE = context_profile(CONFIG, "deepseek", "deepseek-chat")


def _system(tokens):
    # estimate_tokens: ceil(bytes / 3) + 8
    return "x" * ((tokens - 8) * 3)


def _plan(model="qwen4:latest", provider="ollama"):
    return resolve_plan(model, disable_thinking=False, requested_max_tokens=4000, provider=provider)


def test_production_case_failed_before_the_fix():
    plan = _plan()
    assert (plan.enabled, plan.reasoning_budget, plan.max_tokens) == (True, 6000, 10000)
    with pytest.raises(ContextCapacityError):
        fit_context(_system(7500), "", [], LOCAL, plan.max_tokens)


def test_local_reasoning_is_capped_and_the_call_fits():
    plan, system, _, _, report = fit_planned_context(_system(7500), "", [], LOCAL, _plan(), CONFIG)
    assert (plan.enabled, plan.reasoning_budget, plan.max_tokens) == (True, 2048, 6048)
    assert "local_reasoning_reduced" in plan.warnings
    assert report["output_tokens"] == 6048
    assert report["local_reasoning"]["status"] == "reduced"
    assert report["local_reasoning"]["planned_reserve_tokens"] == 6000
    assert report["total_tokens"] <= 16384


def test_local_reasoning_shrinks_to_the_space_left():
    config = {**CONFIG, "local_reasoning_max_tokens": "6000"}
    plan, *_, report = fit_planned_context(_system(7500), "", [], LOCAL, _plan(), config)
    assert plan.enabled and plan.reasoning_budget == 16384 - 256 - 4000 - report["input_tokens"]
    assert report["total_tokens"] == 16384


def test_local_reasoning_switches_off_below_the_minimum():
    plan, *_, report = fit_planned_context(_system(11800), "", [], LOCAL, _plan(), CONFIG)
    assert (plan.enabled, plan.reasoning_budget, plan.max_tokens) == (False, 0, 4000)
    assert plan.reasoning_control == "disabled"
    assert "local_reasoning_disabled" in plan.warnings
    assert report["local_reasoning"]["status"] == "disabled"
    assert report["output_tokens"] == 4000


def test_local_reasoning_planned_within_cap_is_untouched():
    plan = _plan()
    config = {**CONFIG, "local_reasoning_max_tokens": "8000"}
    fitted, *_, report = fit_planned_context(_system(2000), "", [], LOCAL, plan, config)
    assert fitted == plan
    assert "local_reasoning" not in report


def test_essential_context_too_large_still_fails():
    with pytest.raises(ContextCapacityError):
        fit_planned_context(_system(13000), "", [], LOCAL, _plan(), CONFIG)


def test_large_channel_is_unchanged():
    plan = _plan("deepseek-chat", "deepseek")
    args = (_system(7500), "msg", [{"role": "user", "content": "hi"}])
    fitted, system, message, history, report = fit_planned_context(*args, LARGE, plan, CONFIG)
    assert fitted == plan
    assert (system, message, history, report) == fit_context(*args, LARGE, plan.max_tokens)


def test_local_reasoning_cap_config_is_validated():
    validate_routing_config("local_reasoning_max_tokens", "2048")
    validate_routing_config("local_reasoning_max_tokens", "0")
    for bad in ("-1", "40000", "abc"):
        with pytest.raises(ValueError):
            validate_routing_config("local_reasoning_max_tokens", bad)


class _NoConfig:
    def query(self, _model):
        return self

    def all(self):
        return []


class _Reply:
    def raise_for_status(self):
        return None

    def json(self):
        return {"message": {"content": "Risposta"}}


@pytest.mark.parametrize("input_tokens,think,num_predict", [(7500, True, 6048), (11800, False, 4000)])
def test_ollama_call_sends_the_shrunk_plan(input_tokens, think, num_predict):
    from unittest.mock import patch

    from backend.ai_service import AIService

    service = AIService(_NoConfig())
    payloads = []

    def fake_post(_url, *, json, timeout):
        payloads.append(json)
        return _Reply()

    with patch("backend.ai_service.httpx.post", fake_post):
        assert service.call_model("ollama", "qwen4:latest", "", _system(input_tokens), max_tokens=4000) == "Risposta"
    assert (payloads[0]["think"], payloads[0]["options"]["num_predict"]) == (think, num_predict)
    assert service.last_context_report["output_tokens"] == num_predict
