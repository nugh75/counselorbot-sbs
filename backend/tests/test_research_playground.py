"""Prova chat (#1234): configurazione di prova per la sessione, mai nel DB.

No database: queue and experiment files live in a temporary RESEARCH_DOCS_DIR,
the counselor resolver gets a fake counselor and preset.
"""
import json
from types import SimpleNamespace

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend import auth, experimental_directives, research_playground
from backend.routes import chat as chat_routes
from backend.routes import diagram as diagram_routes
from backend.routes import research as research_routes

TEACHER = dict(username="teacher", name="T", authenticated=True, is_admin=False, groups=["docenti"])
STUDENT = dict(username="student", name="S", authenticated=True, is_admin=False, groups=["studenti"])

QUEUE = {"blocks": [
    {"id": "b1", "out": "modelli/gemma4_e4b-off-x-v4-base", "model": "gemma4:e4b", "reasoning": "off",
     "updated": "2026-12-09T10:00:00+01:00"},
    {"id": "b2", "out": "modelli/gemma4_e4b-off-x-v4-hold", "model": "gemma4:e4b", "reasoning": "off",
     "directive": "hold_no_question", "updated": "2026-12-09T11:00:00+01:00"},
    {"id": "b3", "out": "modelli/flash-on-x-v3", "provider": "openrouter", "model": "google/gemini-3.8-flash",
     "updated": "2026-12-01T10:00:00+01:00"},
]}
ARCHIVE = {"blocks": [
    {"id": "b1", "out": "modelli/gemma4_e4b-off-x-v4-base", "model": "gemma4:e4b", "reasoning": "off",
     "updated": "2026-12-09T10:00:00+01:00"},
    {"id": "a1", "out": "modelli/qwen-on-x-v2", "model": "qwen3.8:latest", "reasoning": "on",
     "updated": "2026-12-11T09:00:00+01:00"},
]}
CHANGES = {"modifiche": [
    {"id": "2026-12-09-sintesi-senza-domanda", "titolo": "Sintesi e pausa senza domanda", "chiave": "hold_no_question",
     "verdetto": "da_ripetere", "esito": {"stato": "da_ripetere"},
     "coppie": [{"prima": "gemma4_e4b-off-x-v4-base", "dopo": "gemma4_e4b-off-x-v4-hold"}]},
    {"id": "2026-12-11-una-domanda", "titolo": "Prompt riscritti", "chiave": None, "verdetto": "non_funziona",
     "esito": {"stato": "promossa"}, "coppie": []},
]}

GEMMA_OFF = {"provider": "ollama", "model": "gemma4:e4b", "reasoning": "off"}


@pytest.fixture
def docs(tmp_path, monkeypatch):
    sims = tmp_path / "conversazioni-simulate"
    sims.mkdir()
    (sims / "queue.json").write_text(json.dumps(QUEUE), encoding="utf-8")
    (sims / "queue-archivio.json").write_text(json.dumps(ARCHIVE), encoding="utf-8")
    (tmp_path / "esperimenti").mkdir()
    (tmp_path / "esperimenti" / "modifiche.json").write_text(json.dumps(CHANGES), encoding="utf-8")
    monkeypatch.setenv("RESEARCH_DOCS_DIR", str(tmp_path))
    monkeypatch.setenv("RESEARCH_PAGES", "true")
    monkeypatch.setenv("RESEARCH_ONLY", "true")
    research_playground._cache.clear()
    return tmp_path


def header(model=None, directives=()):
    body = {"directives": list(directives)}
    if model is not None:
        body["model"] = model
    return {research_playground.HEADER: json.dumps(body)}


# --- elenco --------------------------------------------------------------------

def test_tested_models_are_distinct_most_recent_first(docs):
    models = research_playground.tested_models()
    assert [(m["provider"], m["model"], m["reasoning"]) for m in models] == [
        ("ollama", "qwen3.8:latest", "on"),
        ("ollama", "gemma4:e4b", "off"),
        ("openrouter", "google/gemini-3.8-flash", "on"),
    ]
    assert models[1]["blocks"] == 2  # b1 counted once across queue and archive


def test_catalog_links_directives_to_experiments(docs):
    data = research_playground.catalog()
    keys = [d["key"] for d in data["directives"]]
    assert keys == list(experimental_directives.DIRECTIVES) + list(experimental_directives.SWITCHES)
    hold = next(d for d in data["directives"] if d["key"] == "hold_no_question")
    assert hold["experiments"] == [{"id": "2026-12-09-sintesi-senza-domanda", "title": "Sintesi e pausa senza domanda",
                                    "verdict": "da_ripetere", "outcome": "da_ripetere"}]
    exp = {e["id"]: e for e in data["experiments"]}
    assert exp["2026-12-09-sintesi-senza-domanda"]["models"] == [GEMMA_OFF]
    assert exp["2026-12-11-una-domanda"]["key"] is None


def test_catalog_without_files_is_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("RESEARCH_DOCS_DIR", str(tmp_path))
    research_playground._cache.clear()
    data = research_playground.catalog()
    assert data["models"] == [] and data["experiments"] == []
    assert all(d["experiments"] == [] for d in data["directives"])


# --- header ----------------------------------------------------------------------

def test_parse_accepts_tested_model_and_known_keys(docs):
    raw = header(GEMMA_OFF, ["stage_choice", "distress_first"])[research_playground.HEADER]
    chosen = research_playground.parse(raw)
    assert chosen.model == ("ollama", "gemma4:e4b", "off")
    assert chosen.directives == ("distress_first", "stage_choice")  # module order


@pytest.mark.parametrize("raw", [
    "not json",
    json.dumps(["distress_first"]),
    json.dumps({"directives": ["unknown_key"]}),
    json.dumps({"directives": "distress_first"}),
    json.dumps({"model": {"provider": "ollama", "model": "gemma4:e4b", "reasoning": "on"}}),  # never tested
    json.dumps({"model": {"provider": "openai", "model": "gpt-x", "reasoning": "on"}}),
    json.dumps({"model": "gemma4:e4b"}),
    "x" * 5000,
])
def test_parse_ignores_invalid_header(docs, raw):
    assert research_playground.parse(raw) is None


def test_apply_config_replaces_db_directives_and_stage_ui():
    config = {experimental_directives.CONFIG_KEY: "distress_first", "stage_choice_ui": "true"}
    research_playground.apply_config(config, research_playground.SessionConfig(None, ()))
    assert config[experimental_directives.CONFIG_KEY] == ""
    assert config["stage_choice_ui"] == "false"
    research_playground.apply_config(config, research_playground.SessionConfig(None, ("stage_choice",)))
    assert experimental_directives.is_enabled(config, "stage_choice")
    assert config["stage_choice_ui"] == "true"


def test_apply_config_without_choice_leaves_db_config():
    config = {experimental_directives.CONFIG_KEY: "distress_first"}
    research_playground.apply_config(config, None)
    assert config == {experimental_directives.CONFIG_KEY: "distress_first"}


@pytest.fixture
def probe(docs, monkeypatch):
    identity = dict(TEACHER)
    app = FastAPI()

    @app.get("/probe")
    def _probe(chosen=Depends(research_playground.session_config)):
        return None if chosen is None else {"model": chosen.model, "directives": list(chosen.directives)}

    async def fake_identity(request):
        return dict(identity)

    monkeypatch.setattr(auth, "get_identity", fake_identity)
    with TestClient(app) as client:
        yield client, identity


def test_session_config_on_for_staff_on_research_only_instance(probe):
    client, _ = probe
    assert client.get("/probe", headers=header(GEMMA_OFF, ["hold_no_question"])).json() == {
        "model": ["ollama", "gemma4:e4b", "off"], "directives": ["hold_no_question"]}


def test_session_config_without_header_is_none(probe):
    client, _ = probe
    assert client.get("/probe").json() is None


@pytest.mark.parametrize("flag", ["RESEARCH_ONLY", "RESEARCH_PAGES"])
def test_session_config_off_outside_test_instance(probe, monkeypatch, flag):
    client, _ = probe
    monkeypatch.setenv(flag, "false")
    assert client.get("/probe", headers=header(GEMMA_OFF)).json() is None


def test_session_config_ignored_for_students(probe):
    client, identity = probe
    identity.clear()
    identity.update(STUDENT)
    assert client.get("/probe", headers=header(GEMMA_OFF, ["distress_first"])).json() is None


def test_session_config_skips_identity_outside_test_instance(docs, monkeypatch):
    """Production: no header or flags off means no identity lookup at all."""
    async def boom(request):
        raise AssertionError("identity resolved")

    monkeypatch.setattr(auth, "get_identity", boom)
    monkeypatch.setenv("RESEARCH_ONLY", "false")
    app = FastAPI()

    @app.get("/probe")
    def _probe(chosen=Depends(research_playground.session_config)):
        return chosen is None

    with TestClient(app) as client:
        assert client.get("/probe").json() is True
        assert client.get("/probe", headers=header(GEMMA_OFF)).json() is True


def test_session_config_ignores_untested_model(probe):
    client, _ = probe
    bad = {"provider": "ollama", "model": "llama-unknown", "reasoning": "on"}
    assert client.get("/probe", headers=header(bad)).json() is None


# --- risoluzione del modello ----------------------------------------------------------

class FakeQuery:
    def __init__(self, preset):
        self.preset = preset

    def filter(self, *_):
        return self

    def first(self):
        return self.preset


class FakeDb:
    def __init__(self, preset):
        self.preset = preset

    def query(self, _model):
        return FakeQuery(self.preset)


@pytest.fixture
def counselor(monkeypatch):
    found = SimpleNamespace(preset_id=17, persona="persona", name="Luz")
    monkeypatch.setattr(chat_routes.personal_api, "require_visible_counselor", lambda db, cid: found)
    preset = SimpleNamespace(provider="ollama", model="qwen3.8:latest", disable_thinking=False,
                             reasoning_budget=512, reasoning_effort="low")
    return FakeDb(preset)


def test_resolver_keeps_counselor_preset_without_choice(counselor):
    assert chat_routes._resolve_counselor(counselor, 5) == (
        "ollama", "qwen3.8:latest", "persona", "Luz", False, 512, "low")


def test_resolver_uses_chosen_model_and_reasoning(counselor):
    chosen = research_playground.SessionConfig(("openrouter", "google/gemini-3.8-flash", "off"), ())
    assert chat_routes._resolve_counselor(counselor, 5, chosen) == (
        "openrouter", "google/gemini-3.8-flash", "persona", "Luz", True, 512, "low")


def test_resolver_directives_only_keeps_counselor_model(counselor):
    chosen = research_playground.SessionConfig(None, ("distress_first",))
    assert chat_routes._resolve_counselor(counselor, 5, chosen)[:2] == ("ollama", "qwen3.8:latest")


def _uses_session_config(route) -> bool:
    return any(dep.call is research_playground.session_config for dep in route.dependant.dependencies)


@pytest.mark.parametrize("router, path", [
    (chat_routes.router, "/chat"),
    (chat_routes.router, "/chat/stream"),
    (chat_routes.router, "/qsa/guided-ui-texts"),
    (diagram_routes.router, "/diagram/from-message"),
])
def test_chat_routes_read_the_session_config(router, path):
    route = next(r for r in router.routes if getattr(r, "path", None) == path)
    assert _uses_session_config(route)


# --- endpoint -------------------------------------------------------------------------

@pytest.fixture
def api(docs):
    identity = dict(TEACHER)
    app = FastAPI()
    app.include_router(research_routes.router)
    app.dependency_overrides[auth.get_identity] = lambda: dict(identity)
    with TestClient(app) as client:
        yield client, identity


def test_catalog_endpoint_for_staff(api):
    client, _ = api
    res = client.get("/research/playground")
    assert res.status_code == 200
    assert res.json()["models"][0]["model"] == "qwen3.8:latest"


def test_catalog_endpoint_404_when_research_pages_off(api, monkeypatch):
    client, _ = api
    monkeypatch.setenv("RESEARCH_PAGES", "false")
    assert client.get("/research/playground").status_code == 404


def test_catalog_endpoint_404_for_students(api):
    client, identity = api
    identity.clear()
    identity.update(STUDENT)
    assert client.get("/research/playground").status_code == 404
