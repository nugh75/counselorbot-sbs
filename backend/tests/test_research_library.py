"""Model leaderboard and test documentation (#1141): access gate, safe paths, missing leaderboard.

Files only, no database: everything is written to a temporary RESEARCH_DOCS_DIR.
"""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth
from backend import research_library as library
from backend.routes import research as research_routes

TEACHER = dict(username="teacher", name="Teacher", authenticated=True, is_admin=False, groups=["docenti"])
STUDENT = dict(username="student", name="S", authenticated=True, is_admin=False, groups=["studenti"])
GUEST = dict(username="", name="", authenticated=False, is_admin=False, groups=[])

ROWS = [
    {"variante": "gemma4_12b · senza ragionamento", "modello": "gemma4_12b", "ragionamento": "off", "lettura": "no",
     "vince_media": 0.49, "bloccanti": 0.08, "affidabile": "sì"},
    {"variante": "deepseek · con ragionamento", "modello": "deepseek", "ragionamento": "on", "lettura": "no",
     "vince_media": 0.6, "bloccanti": 0.0, "affidabile": "sì"},
    {"variante": "mystery · con ragionamento", "modello": "mystery", "ragionamento": "on", "lettura": "no"},
]


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def api(tmp_path, monkeypatch):
    root = tmp_path / "audit"
    monkeypatch.setenv("RESEARCH_PAGES", "true")
    monkeypatch.setenv("RESEARCH_DOCS_DIR", str(root))
    write(root, library.LEADERBOARD_FILE, json.dumps({"rows": ROWS, "strumenti": {"QSA": ROWS[:2], "rotto": "x"},
                                                      "meta": [{"label": "Generato", "value": "2026-12-06"}],
                                                      "giri": [{"id": "v2", "titolo": "Giro v2", "avanzamento": {}}, "rotto", {"titolo": "senza id"}]}))
    write(root, "conversazioni-simulate/chat/gemma4_12b-off/qsa-local-brevissimo.md", "# QSA chat\n[indice](../README.md)")
    write(root, "conversazioni-simulate/chat/README.md", "# Chat di prova\n")
    write(root, "conversazioni-simulate/modelli/deepseek/qsa-api-brevissimo.json", "{}")
    write(root, "conversazioni-simulate/decisioni.md", "# Decisioni\n")
    write(root, "esperimenti/README.md", "# Diario degli esperimenti\n")
    write(root, "esperimenti/2026-12-06-prova/README.md", "# Prova\n")
    write(root, "esperimenti/2026-12-06-prova/prova.py", "print('no')\n")
    write(root, "griglia-valutazione-conversazioni.md", "# Griglia\n")
    write(root, "conversazioni-simulate.md", "# Dati\n")
    write(root, ".hidden/secret.md", "# hidden\n")
    identity = dict(TEACHER)
    app = FastAPI()
    app.include_router(research_routes.router)
    app.dependency_overrides[auth.get_identity] = lambda: dict(identity)
    with TestClient(app) as client:
        yield client, identity, root, tmp_path, monkeypatch


ROUTES = ["/research/leaderboard", "/research/experiments", "/research/chats", "/research/chats/detail?folder=deepseek&file=qsa-api-brevissimo.json", "/research/docs", "/research/docs/file?path=esperimenti/README.md"]


@pytest.mark.parametrize("url", ROUTES)
def test_flag_off_hides_every_route(api, url):
    client, _identity, _root, _tmp, monkeypatch = api
    monkeypatch.setenv("RESEARCH_PAGES", "false")
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("user", [STUDENT, GUEST])
@pytest.mark.parametrize("url", ROUTES)
def test_students_and_guests_get_404(api, user, url):
    client, identity, *_ = api
    identity.clear()
    identity.update(user)
    assert client.get(url).status_code == 404


def test_leaderboard_rows_get_their_channel(api):
    client, *_ = api
    body = client.get("/research/leaderboard").json()
    assert body["available"] is True
    assert body["meta"] == [{"label": "Generato", "value": "2026-12-06"}]
    assert [row["canale"] for row in body["rows"]] == ["local", "api", None]
    assert body["rows"][0]["vince_media"] == 0.49
    assert list(body["instruments"]) == ["QSA"]
    assert [row["canale"] for row in body["instruments"]["QSA"]] == ["local", "api"]
    assert body["giri"] == [{"id": "v2", "titolo": "Giro v2", "avanzamento": {}}]


def test_missing_or_broken_leaderboard_is_reported_not_raised(api):
    client, _identity, root, *_ = api
    (root / library.LEADERBOARD_FILE).unlink()
    assert client.get("/research/leaderboard").json() == {"available": False, "rows": [], "instruments": {}, "meta": [], "giri": []}
    write(root, library.LEADERBOARD_FILE, "{not json")
    assert client.get("/research/leaderboard").json()["available"] is False
    write(root, library.LEADERBOARD_FILE, json.dumps({"meta": []}))
    assert client.get("/research/leaderboard").json()["available"] is False


def test_index_groups_documents_by_section(api):
    client, *_ = api
    sections = {section["key"]: section["documents"] for section in client.get("/research/docs").json()["sections"]}
    assert list(sections) == ["experiments", "reports", "grid", "decisions", "chats"]
    assert [(doc["path"], doc["title"], doc["group"]) for doc in sections["experiments"]] == [
        ("esperimenti/README.md", "Diario degli esperimenti", ""),
        ("esperimenti/2026-12-06-prova/README.md", "Prova", "2026-12-06-prova"),
    ]
    assert [doc["path"] for doc in sections["grid"]] == ["griglia-valutazione-conversazioni.md"]
    assert [doc["path"] for doc in sections["decisions"]] == [
        "conversazioni-simulate/decisioni.md", library.LEADERBOARD_FILE]
    assert [(doc["path"], doc["group"]) for doc in sections["chats"]] == [
        ("conversazioni-simulate/chat/README.md", ""),
        ("conversazioni-simulate/chat/gemma4_12b-off/qsa-local-brevissimo.md", "gemma4_12b-off"),
    ]
    every = [doc["path"] for docs in sections.values() for doc in docs]
    assert "conversazioni-simulate.md" in [doc["path"] for doc in sections["reports"]]
    assert not any(path.endswith(".py") or ".hidden" in path for path in every)


def test_reads_markdown_and_pretty_json(api):
    client, *_ = api
    doc = client.get("/research/docs/file", params={"path": "esperimenti/README.md"}).json()
    assert doc == {"path": "esperimenti/README.md", "title": "Diario degli esperimenti", "kind": "markdown",
                   "content": "# Diario degli esperimenti\n"}
    data = client.get("/research/docs/file", params={"path": library.LEADERBOARD_FILE}).json()
    assert data["kind"] == "json"
    assert data["content"].startswith('{\n  "rows"')


@pytest.mark.parametrize("path", [
    "../outside.md",
    "esperimenti/../../outside.md",
    "/etc/passwd",
    "esperimenti/2026-12-06-prova/prova.py",
    ".hidden/secret.md",
    "esperimenti",
    "missing.md",
    "esperimenti\\README.md",
    "",
])
def test_unsafe_or_unknown_paths_are_404(api, path):
    client, _identity, root, tmp_path, _ = api
    write(tmp_path, "outside.md", "# secret\n")
    assert client.get("/research/docs/file", params={"path": path}).status_code == 404


def test_symlinks_leaving_the_root_are_blocked(api):
    client, _identity, root, tmp_path, _ = api
    secret = write(tmp_path, "outside.md", "# secret\n")
    (root / "link.md").symlink_to(secret)
    (root / "linked-dir").symlink_to(tmp_path, target_is_directory=True)
    (root / "inside.md").symlink_to(root / "esperimenti" / "README.md")
    assert client.get("/research/docs/file", params={"path": "link.md"}).status_code == 404
    assert client.get("/research/docs/file", params={"path": "linked-dir/outside.md"}).status_code == 404
    assert client.get("/research/docs/file", params={"path": "inside.md"}).status_code == 200
    paths = [doc["path"] for section in client.get("/research/docs").json()["sections"] for doc in section["documents"]]
    assert "link.md" not in paths and not any(path.startswith("linked-dir") for path in paths)


def test_missing_docs_dir_gives_an_empty_index(api):
    client, _identity, _root, tmp_path, monkeypatch = api
    monkeypatch.setenv("RESEARCH_DOCS_DIR", str(tmp_path / "nowhere"))
    sections = client.get("/research/docs").json()["sections"]
    assert all(section["documents"] == [] for section in sections)
    assert client.get("/research/leaderboard").json()["available"] is False


def test_experiments_are_served_and_a_missing_file_is_reported(api):
    client, _identity, root, *_ = api
    assert client.get("/research/experiments").json() == {"available": False, "changes": [], "meta": []}
    write(root, library.EXPERIMENTS_FILE, json.dumps({"giudice": "d1", "versione_domande": "v7", "meta": [],
                                                      "aggiornato": "2026-12-06T21:03+01:00", "minuti_per_blocco": 20,
                                                      "blocchi_in_coda": 330,
                                                      "modifiche": [{"id": "a", "coppie": []}, "rotto"]}))
    body = client.get("/research/experiments").json()
    assert body["available"] is True and body["judge"] == "d1" and body["version"] == "v7"
    assert (body["updated"], body["minutes_per_block"], body["queued_blocks"]) == ("2026-12-06T21:03+01:00", 20, 330)
    assert body["changes"] == [{"id": "a", "coppie": []}]
    assert (body["end"], body["data_from"], body["next_update"]) == (None, None, None)
    write(root, library.EXPERIMENTS_FILE, json.dumps({"modifiche": [], "dati_del": "2026-12-11T12:56+01:00",
                                                      "fine_prevista": {"da": "2026-12-11T13:30+01:00", "a": "2026-12-11T14:30+01:00"},
                                                      "prossimo_aggiornamento": "2026-12-11T13:10+01:00"}))
    body = client.get("/research/experiments").json()
    assert body["end"] == {"da": "2026-12-11T13:30+01:00", "a": "2026-12-11T14:30+01:00"}
    assert (body["data_from"], body["next_update"]) == ("2026-12-11T12:56+01:00", "2026-12-11T13:10+01:00")


def test_chats_index_detail_and_round_channel(api):
    client, _identity, root, tmp_path, _ = api
    assert client.get("/research/chats").json() == {"available": False, "chats": []}
    write(root, library.CHAT_INDEX_FILE, json.dumps({
        "generated": "2026-12-07T08:00",
        "chats": [{"cartella": "gemma4_12b-off-x-v2", "file": "qsa-local-confuso.json", "giro": "v2"}, "bad"],
    }))
    chats_body = client.get("/research/chats").json()
    assert chats_body["available"] is True and len(chats_body["chats"]) == 1
    write(root, "conversazioni-simulate/modelli/gemma4_12b-off-x-v2/qsa-local-confuso.json", json.dumps({
        "instrument": "QSA", "persona": "confuso", "language": "it", "channel": "local", "reasoning": "off",
        "profile": "invertiti_bassi", "scores": {"QSA": {"A1": 2}},
        "transcript": [
            {"role": "assistant", "step": "intro", "kind": "opening", "content": "Ciao", "seconds": 3.5, "first_token_seconds": 0.7},
            {"role": "user", "step": "intro", "content": "ok"},
        ],
        "logs": [{"provider": "ollama", "model": "gemma4:12b", "phase": "intro", "cost_usd": None, "attempts": []}],
    }))
    write(root, "conversazioni-simulate/decisioni/gemma4_12b-off-x-v2/qsa-local-confuso.json", json.dumps({
        "turns": [{"i": 0, "role": "assistant", "blockers": ["ID visibili"], "worst_severity": "lieve", "grid": {"G3": 3}},
                  {"i": 1, "role": "user", "reading": {"distress": 0.1}}],
    }))
    # Folder-level channel lookup finds -x-v2 even if non-x folder does not exist.
    write(root, library.LEADERBOARD_FILE, json.dumps({
        "rows": [{"variante": "gemma4_12b · v2", "modello": "gemma4_12b", "cartella": "gemma4_12b-off-x-v2", "ragionamento": "off", "lettura": "no"}],
        "v3_stato": {"tarata": False, "pesi": {"A": 2, "B": 2}},
    }))
    lb = client.get("/research/leaderboard").json()
    assert lb["rows"][0]["canale"] == "local" and lb["v3_stato"] == {"tarata": False, "pesi": {"A": 2, "B": 2}}

    detail = client.get("/research/chats/detail", params={"folder": "gemma4_12b-off-x-v2", "file": "qsa-local-confuso.json"}).json()
    assert detail["profile"] == "invertiti_bassi" and detail["scores"] == {"A1": 2}
    assert "A1" in detail["inverted_factors"]
    assert detail["turns"][0]["blockers"] == ["ID visibili"] and detail["turns"][0]["first_token_seconds"] == 0.7
    assert detail["turns"][1]["reading"] == {"distress": 0.1}

    # Path traversal blocked.
    write(tmp_path, "secret.json", "{}")
    assert client.get("/research/chats/detail", params={"folder": "../..", "file": "secret.json"}).status_code == 404
    assert client.get("/research/chats/detail", params={"folder": "gemma4_12b-off-x-v2", "file": "missing.json"}).status_code == 404


def test_provisional_v3_stays_separate_from_calibrated_scores(api):
    client, _identity, root, *_ = api
    provisional = {"strumento": "QSA", "varianti": {"gemma4_12b-off": {"n": 2, "aree": {"A": 80}}}}
    write(root, library.V3_PROVISIONAL_FILE, json.dumps(provisional))
    body = client.get("/research/leaderboard").json()
    assert body["v3_provvisoria"] == provisional
    assert "aree_v3" not in body["rows"][0]
    write(root, library.LEADERBOARD_FILE, json.dumps({"rows": ROWS, "v3_stato": {"tarata": True}}))
    assert "v3_provvisoria" not in client.get("/research/leaderboard").json()
