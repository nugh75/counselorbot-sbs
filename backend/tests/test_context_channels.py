"""Dual context channel: local providers get the lean level, APIs stay unchanged."""
import json

import pytest

from backend.model_context import (
    DEFAULT_CONTEXT_LEVELS, context_profile, fit_context, validate_routing_config,
)
from backend.tests.test_context_levels import envelope

# The production profile rows (read-only snapshot, 2026-12-04): no `level`.
PROD = {
    "ollama_num_ctx": "16384",
    "model_context_profiles": json.dumps({
        "ollama/qwen3.8:latest": {"compact": True, "input_tokens": 10000, "context_tokens": 16384},
        "openrouter/some/model": {"context_tokens": 262144},
    }),
}


@pytest.mark.parametrize("provider", ["ollama", "llamacpp"])
def test_local_providers_default_to_the_restricted_level(provider):
    profile = context_profile({}, provider, "any-model")
    assert profile["channel"] == "locale"
    assert profile["level"] == "ristretto"
    assert profile["limits"] == DEFAULT_CONTEXT_LEVELS["ristretto"]
    assert profile["compact"] is True


def test_production_local_profile_keeps_its_window_and_gains_the_level():
    profile = context_profile(PROD, "ollama", "qwen3.8:latest")
    assert (profile["channel"], profile["level"]) == ("locale", "ristretto")
    assert profile["input_tokens"] == 10000 and profile["context_tokens"] == 16384


@pytest.mark.parametrize("provider,model", [("openrouter", "some/model"), ("deepseek", "deepseek-chat"),
                                            ("gemini", "gemini-pro"), ("openai", "gpt")])
def test_large_channel_attaches_no_limits(provider, model):
    profile = context_profile(PROD, provider, model)
    assert profile["channel"] == "grande"
    assert "limits" not in profile and "level" not in profile
    assert profile["compact"] is False


def test_large_channel_envelope_is_identical_to_the_unassigned_one():
    system, data = envelope()
    history = [{"role": "user", "content": "old " * 50}, {"role": "assistant", "content": "reply"}] * 6
    before = fit_context(system, "Keep", history, {"context_tokens": None, "input_tokens": None, "compact": False},
                         500, context_data=data)
    after = fit_context(system, "Keep", history, context_profile(PROD, "deepseek", "deepseek-chat"),
                        500, context_data=data)
    assert after[:3] == before[:3]


def test_explicit_model_level_wins_over_the_channel():
    cfg = {"model_context_profiles": json.dumps({"ollama/big": {"level": "totale"},
                                                 "openrouter/tiny": {"level": "minimo"}})}
    assert context_profile(cfg, "ollama", "big")["level"] == "totale"
    assert context_profile(cfg, "openrouter", "tiny")["limits"] == DEFAULT_CONTEXT_LEVELS["minimo"]


def test_explicit_compact_false_is_respected_on_the_local_channel():
    cfg = {"model_context_profiles": json.dumps({"ollama/m": {"compact": False}})}
    assert context_profile(cfg, "ollama", "m")["compact"] is False


def test_channels_are_configurable():
    cfg = {"model_context_channels": json.dumps({"locale": "minimo", "grande": "ristretto"})}
    assert context_profile(cfg, "ollama", "m")["level"] == "minimo"
    assert context_profile(cfg, "openrouter", "m")["level"] == "ristretto"


@pytest.mark.parametrize("value", ['{"locale": "ristretto"}', '{"locale": "", "grande": "totale"}',
                                   '["ristretto"]', '{"locale": "ristretto", "grande": "totale", "x": "y"}'])
def test_invalid_channel_config_is_rejected(value):
    with pytest.raises(ValueError):
        validate_routing_config("model_context_channels", value)


from backend import models  # noqa: E402
from backend.tests.test_context_levels_api import db, client  # noqa: E402,F401


def _save(client, key, value):
    return client.post('/admin/config', json={'key': key, 'value': json.dumps(value), 'description': 'test'})


def test_admin_cannot_map_a_channel_to_a_missing_level(db, client):
    assert _save(client, 'model_context_channels', {'locale': 'nope', 'grande': 'totale'}).status_code == 400
    assert _save(client, 'model_context_channels', {'locale': 'minimo', 'grande': 'totale'}).status_code == 200
    only_total = {'totale': DEFAULT_CONTEXT_LEVELS['totale']}
    assert _save(client, 'model_context_levels', only_total).status_code == 400


def test_levels_endpoint_shows_the_channel_and_level_of_each_model(db, client):
    preset = models.ModelPreset(name='Local', provider='ollama', model='qwen3.8:latest')
    api = models.ModelPreset(name='Api', provider='deepseek', model='deepseek-chat')
    db.add_all([preset, api]); db.flush()
    db.add_all([models.Counselor(slug='a', name='A', preset_id=preset.id, is_active=True),
                models.Counselor(slug='b', name='B', preset_id=api.id, is_active=True)])
    db.flush()
    data = client.get('/admin/model-context-levels').json()
    assert data['channels'] == {'locale': 'ristretto', 'grande': 'totale'}
    assert data['resolved']['ollama/qwen3.8:latest'] == {'channel': 'locale', 'level': 'ristretto'}
    assert data['resolved']['deepseek/deepseek-chat'] == {'channel': 'grande', 'level': 'totale'}
