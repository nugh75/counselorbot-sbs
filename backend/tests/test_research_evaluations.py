"""Research evaluation page (#1140): access gate, own answers only, anonymous export.

Synthetic PostgreSQL only; tasks are written to a temporary RESEARCH_DOCS_DIR.
"""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, models
from backend import research_evaluations as evaluations
from backend.routes import research as research_routes
from backend.tests.artifact_database import artifact_session

TEACHER = dict(username="teacher", name="Teacher", email="t@example.org", authenticated=True, is_admin=False,
               groups=["docenti"])
RESEARCHER = dict(username="researcher", name="R", authenticated=True, is_admin=False, is_researcher=True,
                  groups=["ricercatori"])
ADMIN = dict(username="admin", name="A", authenticated=True, is_admin=True, groups=["admins"])
STUDENT = dict(username="student", name="S", authenticated=True, is_admin=False, groups=["studenti"])
GUEST = dict(username="", name="", authenticated=False, is_admin=False, groups=[])

TASK = {
    "id": "domande-laterali",
    "title": "Domande suggerite",
    "description": "Quali togliere, quale in alto",
    "cases": [
        {
            "id": "c1",
            "meta": {"strumento": "QSA", "turno": 3},
            "blocks": [{"label": "Studente", "text": "Ciao", "markdown": False},
                       {"label": "Bot", "text": "**Ciao**", "markdown": True}],
            "items": ["Domanda A", "Domanda B", "Domanda C"],
        },
        {"id": "c2", "meta": {}, "blocks": [], "items": ["Domanda D"]},
    ],
    "actions": {"multi": {"key": "drop", "label": "Togli"}, "single": {"key": "best", "label": "Metti in alto"}},
    "note": True,
}


def write_task(root, folder, data):
    path = root / "esperimenti" / folder
    path.mkdir(parents=True, exist_ok=True)
    (path / "valutazione.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("RESEARCH_PAGES", "true")
    monkeypatch.setenv("RESEARCH_DOCS_DIR", str(tmp_path))
    write_task(tmp_path, "2026-12-domande", TASK)
    with artifact_session() as db:
        identity = dict(TEACHER)
        app = FastAPI()
        app.include_router(research_routes.router)
        app.dependency_overrides[database.get_db] = lambda: db
        app.dependency_overrides[auth.get_identity] = lambda: dict(identity)
        with TestClient(app) as client:
            yield client, db, identity, tmp_path, monkeypatch


def as_user(identity, user):
    identity.clear()
    identity.update(user)


ROUTES = [
    ("get", "/research", None),
    ("get", "/research/evaluations", None),
    ("get", "/research/evaluations/domande-laterali", None),
    ("put", "/research/evaluations/domande-laterali/c1", {"drop": []}),
]


def call(client, method, url, body):
    return client.put(url, json=body) if method == "put" else client.get(url)


@pytest.mark.parametrize("method,url,body", ROUTES)
def test_flag_off_hides_every_route(api, method, url, body):
    client, _db, _identity, _root, monkeypatch = api
    monkeypatch.delenv("RESEARCH_PAGES")
    assert call(client, method, url, body).status_code == 404
    monkeypatch.setenv("RESEARCH_PAGES", "false")
    assert call(client, method, url, body).status_code == 404


@pytest.mark.parametrize("user", [STUDENT, GUEST])
@pytest.mark.parametrize("method,url,body", ROUTES)
def test_students_and_guests_get_404(api, user, method, url, body):
    client, _db, identity, _root, _mp = api
    as_user(identity, user)
    assert call(client, method, url, body).status_code == 404


@pytest.mark.parametrize("user", [TEACHER, RESEARCHER, ADMIN])
def test_teachers_researchers_and_admins_see_the_sections(api, user):
    client, _db, identity, _root, _mp = api
    as_user(identity, user)
    response = client.get("/research")
    assert response.status_code == 200
    assert response.json() == {"sections": ["home", "leaderboard", "experiments", "chats", "evaluations", "docs", "playground"], "only": False}


def test_research_only_instance_says_so(api):
    client, _db, _identity, _root, monkeypatch = api
    monkeypatch.setenv("RESEARCH_ONLY", "true")
    assert client.get("/research").json()["only"] is True


def test_list_shows_tasks_with_my_progress(api):
    client, _db, _identity, root, _mp = api
    write_task(root, "broken", {"id": "rotto", "cases": []})
    assert client.get("/research/evaluations").json() == [{
        "id": "domande-laterali", "title": "Domande suggerite", "description": "Quali togliere, quale in alto",
        "total": 2, "started": 0, "done": 0,
    }]
    client.put("/research/evaluations/domande-laterali/c1", json={"drop": ["Domanda A"], "done": True})
    client.put("/research/evaluations/domande-laterali/c2", json={"drop": []})
    summary = client.get("/research/evaluations").json()[0]
    assert (summary["started"], summary["done"]) == (2, 1)


def test_save_and_read_only_my_answers(api):
    client, db, identity, _root, _mp = api
    saved = client.put("/research/evaluations/domande-laterali/c1",
                       json={"drop": ["Domanda C", "Domanda A"], "best": "Domanda B", "note": "  ok  ", "done": True})
    assert saved.status_code == 200, saved.text
    assert saved.json()["payload"] == {"drop": ["Domanda A", "Domanda C"], "best": "Domanda B", "note": "ok",
                                       "done": True}
    # Autosave updates the same row.
    client.put("/research/evaluations/domande-laterali/c1", json={"drop": ["Domanda A"], "best": None})
    assert db.query(models.EvaluationAnswer).count() == 1

    as_user(identity, RESEARCHER)
    detail = client.get("/research/evaluations/domande-laterali").json()
    assert detail["answers"] == {}
    assert [case["id"] for case in detail["cases"]] == ["c1", "c2"]
    assert detail["cases"][0]["blocks"][1] == {"label": "Bot", "text": "**Ciao**", "markdown": True}
    client.put("/research/evaluations/domande-laterali/c1", json={"best": "Domanda C"})

    as_user(identity, TEACHER)
    answers = client.get("/research/evaluations/domande-laterali").json()["answers"]
    assert answers == {"c1": {"drop": ["Domanda A"], "best": None, "note": None, "done": False}}
    assert db.query(models.EvaluationAnswer).count() == 2


@pytest.mark.parametrize("body", [
    {"drop": ["Non esiste"]},
    {"best": "Non esiste"},
    {"drop": ["Domanda A"], "best": "Domanda A"},
    {"other": 1},
    {"note": 3},
    {"note": "x" * 4001},
    {"done": "yes"},
    ["Domanda A"],
])
def test_invalid_answers_are_rejected(api, body):
    client, db, _identity, _root, _mp = api
    assert client.put("/research/evaluations/domande-laterali/c1", json=body).status_code == 422
    assert db.query(models.EvaluationAnswer).count() == 0


def test_unknown_task_or_case_is_404(api):
    client, _db, _identity, _root, _mp = api
    assert client.get("/research/evaluations/nope").status_code == 404
    assert client.put("/research/evaluations/nope/c1", json={}).status_code == 404
    assert client.put("/research/evaluations/domande-laterali/c9", json={}).status_code == 404


def test_note_refused_when_the_task_has_none(api):
    client, _db, _identity, root, _mp = api
    write_task(root, "2026-12-domande", {**TASK, "note": False})
    assert client.put("/research/evaluations/domande-laterali/c1", json={"note": "x"}).status_code == 422
    assert client.put("/research/evaluations/domande-laterali/c1", json={"note": ""}).status_code == 200


def test_parse_task_rejects_malformed_files():
    with pytest.raises(evaluations.InvalidTask):
        evaluations.parse_task({**TASK, "id": "../escape"})
    with pytest.raises(evaluations.InvalidTask):
        evaluations.parse_task({**TASK, "actions": {}})
    with pytest.raises(evaluations.InvalidTask):
        evaluations.parse_task({**TASK, "cases": [TASK["cases"][0], TASK["cases"][0]]})
    assert evaluations.parse_task(TASK)["note"] is True


def test_export_is_anonymous_and_stable(api):
    client, db, identity, _root, _mp = api
    client.put("/research/evaluations/domande-laterali/c1", json={"drop": ["Domanda A"], "done": True})
    as_user(identity, RESEARCHER)
    client.put("/research/evaluations/domande-laterali/c1", json={"best": "Domanda B"})
    db.add(models.EvaluationAnswer(task_id="altra", case_id="c1", username="teacher", payload={}))
    db.commit()

    exported = evaluations.export_answers(db, "domande-laterali", "segreto")
    text = json.dumps(exported)
    for secret in ("teacher", "researcher", "t@example.org", "Teacher"):
        assert secret not in text
    assert exported["task_id"] == "domande-laterali" and exported["evaluators"] == 2
    assert {a["evaluator"] for a in exported["answers"]} == {
        evaluations.evaluator_id("teacher", "segreto"), evaluations.evaluator_id("researcher", "segreto")}
    assert evaluations.evaluator_id("teacher", "segreto") != evaluations.evaluator_id("teacher", "altro")
    assert all(set(a) == {"case_id", "evaluator", "payload", "created_at", "updated_at"} for a in exported["answers"])
    with pytest.raises(ValueError):
        evaluations.export_answers(db, "domande-laterali", "")


RATING = {
    "id": "voto-risposte",
    "title": "Valuta le risposte",
    "cases": [{"id": "r01", "meta": {}, "blocks": [{"label": "Counselor", "text": "Risposta", "markdown": True}]}],
    "actions": {"scale": {
        "key": "voti", "points": 5, "labels": ["pessima", "scarsa", "sufficiente", "buona", "ottima"],
        "criteria": [{"key": "ascolto", "label": "Ascolto", "help": "Coglie cosa dice lo studente"},
                     {"key": "complessivo", "label": "Complessivo"}],
    }},
    "note": True,
}


def test_scale_task_saves_votes_and_needs_all_of_them_to_be_done(api):
    client, db, _identity, root, _mp = api
    write_task(root, "2026-12-voto", RATING)
    detail = client.get("/research/evaluations/voto-risposte").json()
    assert detail["cases"][0]["items"] == []
    assert detail["actions"]["scale"]["criteria"][1] == {"key": "complessivo", "label": "Complessivo", "help": ""}
    url = "/research/evaluations/voto-risposte/r01"
    draft = client.put(url, json={"voti": {"ascolto": 4, "complessivo": None}})
    assert draft.status_code == 200, draft.text
    assert draft.json()["payload"]["voti"] == {"ascolto": 4}
    assert client.put(url, json={"voti": {"ascolto": 4}, "done": True}).status_code == 422
    done = client.put(url, json={"voti": {"ascolto": 4, "complessivo": 2}, "note": "rigida", "done": True})
    assert done.json()["payload"] == {"voti": {"ascolto": 4, "complessivo": 2}, "note": "rigida", "done": True}
    assert db.query(models.EvaluationAnswer).count() == 1


@pytest.mark.parametrize("body", [
    {"voti": {"ascolto": 6}},
    {"voti": {"ascolto": -1}},
    {"voti": {"ascolto": 3.5}},
    {"voti": {"ascolto": True}},
    {"voti": {"altro": 3}},
    {"voti": [3]},
    {"skipped": "yes"},
])
def test_invalid_votes_are_rejected(api, body):
    client, _db, _identity, root, _mp = api
    write_task(root, "2026-12-voto", RATING)
    assert client.put("/research/evaluations/voto-risposte/r01", json=body).status_code == 422


def test_parse_task_checks_the_scale():
    scale = RATING["actions"]["scale"]
    for broken in ({**scale, "points": 1}, {**scale, "labels": ["a", "b"]}, {**scale, "criteria": []},
                   {**scale, "criteria": [{"key": "a", "label": "A"}, {"key": "a", "label": "B"}]}, {**scale, "key": "note"}):
        with pytest.raises(evaluations.InvalidTask):
            evaluations.parse_task({**RATING, "actions": {"scale": broken}})
    with pytest.raises(evaluations.InvalidTask):  # items still required when a task picks among them
        evaluations.parse_task({**RATING, "actions": {"multi": {"key": "drop", "label": "Togli"}}})


def test_calibration_summary_is_blind_until_done_and_computes_agreement(api):
    client, _db, identity, root, _mp = api
    task = {
        "id": "qualita-pedagogica-test",
        "title": "Qualità",
        "cases": [
            {"id": "p01", "meta": {}, "blocks": [{"label": "Risposta", "text": "Ok", "markdown": True}]},
            {"id": "p02", "meta": {}, "blocks": [{"label": "Risposta", "text": "No", "markdown": True}]},
        ],
        "actions": {"scale": {
            "key": "voti", "points": 4, "labels": ["non pertinente", "no", "in parte", "sì"],
            "criteria": [{"key": "specchio", "label": "Specchio"}, {"key": "ipotesi", "label": "Ipotesi"}],
        }},
        "note": True,
    }
    write_task(root, "2026-12-07-cal", task)
    (root / "esperimenti" / "2026-12-07-cal" / "casi.json").write_text(json.dumps({
        "judge_v3_model": "d1",
        "cases": {
            "p01": {"folder": "m1", "file": "qsa.json", "turn": 2, "instrument": "QSA", "step": "sl-emotions",
                    "judge_v3": {"specchio": {"label": "sì"}, "ipotesi": {"label": "no"}}},
            "p02": {"folder": "m1", "file": "qsa.json", "turn": 4, "instrument": "QSA", "step": "sl-emotions",
                    "judge_v3": {"specchio": {"label": "no"}, "ipotesi": {"label": "sì"}}},
        },
    }), encoding="utf-8")

    # Incomplete for teacher -> blocked behind blindness guard.
    client.put("/research/evaluations/qualita-pedagogica-test/p01", json={"voti": {"specchio": 4, "ipotesi": 4}, "done": True})
    locked = client.get("/research/evaluations/qualita-pedagogica-test/calibration").json()
    assert locked == {"available": False, "reason": "complete_first", "done": 1, "total": 2}

    # Complete for teacher; add researcher ratings too (p01 agrees, p02 disagrees on ipotesi).
    client.put("/research/evaluations/qualita-pedagogica-test/p02", json={"voti": {"specchio": 2, "ipotesi": 2}, "done": True})
    as_user(identity, RESEARCHER)
    client.put("/research/evaluations/qualita-pedagogica-test/p01", json={"voti": {"specchio": 4, "ipotesi": 4}, "done": True})
    client.put("/research/evaluations/qualita-pedagogica-test/p02", json={"voti": {"specchio": 2, "ipotesi": 2}, "done": True})
    as_user(identity, TEACHER)

    res = client.get("/research/evaluations/qualita-pedagogica-test/calibration")
    assert res.status_code == 200
    body = res.json()
    raw = json.dumps(body)
    for pii in ("teacher", "researcher", "t@example.org"):
        assert pii not in raw
    assert body["available"] is True and body["evaluators"] == 2 and body["judge_model"] == "d1"
    crit = {c["key"]: c for c in body["criteria"]}
    assert crit["specchio"]["inter_rater_exact"] == 1.0 and crit["specchio"]["judge_agreement"] == 1.0
    assert crit["ipotesi"]["inter_rater_exact"] == 1.0 and crit["ipotesi"]["judge_agreement"] == 0.0
    assert len(body["disagreements"]) == 2 and body["disagreements"][0]["criterion"] == "ipotesi"


def test_non_rispondo_per_criterion_and_whole_case_and_calibration(api):
    client, _db, identity, root, _mp = api
    task = {
        "id": "cal-abstain",
        "title": "Calibrazione con astensioni",
        "cases": [
            {"id": "p01", "meta": {}, "blocks": [{"label": "Risposta", "text": "Ok", "markdown": True}]},
            {"id": "p02", "meta": {}, "blocks": [{"label": "Risposta", "text": "Dubbia", "markdown": True}]},
        ],
        "actions": {"scale": {
            "key": "voti", "points": 4, "labels": ["non pertinente", "no", "in parte", "sì"],
            "criteria": [{"key": "specchio", "label": "Specchio"}, {"key": "ipotesi", "label": "Ipotesi"}],
        }},
        "note": True,
    }
    write_task(root, "2026-12-07-cal-abstain", task)
    (root / "esperimenti" / "2026-12-07-cal-abstain" / "casi.json").write_text(json.dumps({
        "judge_v3_model": "d1",
        "cases": {
            "p01": {"folder": "m1", "file": "qsa.json", "turn": 2,
                    "judge_v3": {"specchio": {"label": "sì"}, "ipotesi": {"label": "no"}}},
            "p02": {"folder": "m1", "file": "qsa.json", "turn": 4,
                    "judge_v3": {"specchio": {"label": "sì"}, "ipotesi": {"label": "sì"}}},
        },
    }), encoding="utf-8")

    # Single-criterion abstention (0) on p01 + whole-case skip on p02 + whole-case skip on non-scale TASK.
    r1 = client.put("/research/evaluations/cal-abstain/p01", json={"voti": {"specchio": 4, "ipotesi": 0}, "done": True})
    assert r1.status_code == 200, r1.text
    assert r1.json()["payload"] == {"voti": {"specchio": 4, "ipotesi": 0}, "note": None, "done": True}

    r2 = client.put("/research/evaluations/cal-abstain/p02", json={"voti": {}, "skipped": True, "done": True})
    assert r2.status_code == 200, r2.text
    assert r2.json()["payload"] == {"voti": {}, "note": None, "skipped": True, "done": True}

    rt = client.put("/research/evaluations/domande-laterali/c1", json={"skipped": True, "done": True})
    assert rt.status_code == 200, rt.text

    as_user(identity, RESEARCHER)
    assert client.put("/research/evaluations/cal-abstain/p01", json={"voti": {"specchio": 4, "ipotesi": 4}, "done": True}).status_code == 200
    assert client.put("/research/evaluations/cal-abstain/p02", json={"voti": {}, "skipped": True, "done": True}).status_code == 200
    as_user(identity, TEACHER)

    summaries = {s["id"]: s for s in client.get("/research/evaluations").json()}
    assert summaries["cal-abstain"]["done"] == 2
    assert summaries["domande-laterali"]["done"] == 1

    cal = client.get("/research/evaluations/cal-abstain/calibration")
    assert cal.status_code == 200
    body = cal.json()
    assert body["available"] is True
    crit = {c["key"]: c for c in body["criteria"]}
    # Both skipped p02 (2 evaluators); teacher also abstained on ipotesi for p01 -> 3 abstained on ipotesi, 2 on specchio.
    assert crit["specchio"]["abstained"] == 2
    assert crit["specchio"]["inter_rater_pairs"] == 1
    assert crit["specchio"]["judge_cases"] == 1 and crit["specchio"]["judge_agreement"] == 1.0
    assert crit["ipotesi"]["abstained"] == 3
    assert crit["ipotesi"]["inter_rater_pairs"] == 0
    assert crit["ipotesi"]["judge_cases"] == 1 and crit["ipotesi"]["judge_agreement"] == 0.0


def test_task_detail_includes_blinded_notebook_profile_and_prior_history(api):
    client, _db, _identity, root, _mp = api
    task = {
        "id": "with-context",
        "title": "Con contesto completo",
        "cases": [{
            "id": "x01",
            "meta": {"Questionario": "QSA"},
            "blocks": [
                {"label": "Counselor, turno precedente (contesto)", "text": "Tagliato […]", "markdown": True},
                {"label": "Studente", "text": "Dubbio attuale.", "markdown": False},
                {"label": "Risposta da valutare", "text": "Risposta target.", "markdown": True},
            ],
        }],
        "actions": {"scale": {"key": "voti", "points": 3, "labels": ["no", "in parte", "sì"], "criteria": [{"key": "a", "label": "A"}]}},
        "note": True,
    }
    write_task(root, "2026-12-07-with-ctx", task)
    (root / "esperimenti" / "2026-12-07-with-ctx" / "contesto.json").write_text(json.dumps({
        "cases": {
            "x01": {
                "folder": "secret-model-never-expose",
                "persona": "secret-persona-slug",
                "notebook": [{"label": "Obiettivo", "value": "Migliorare fisica"}],
                "profile": [{"code": "A1", "name": "Ansietà di base", "score": 8, "max_score": 9, "band": "area di crescita", "inverted": True}],
                "history": [{"n": 1, "role": "assistant", "step": "Presentazione", "text": "Ciao!"}],
            },
        },
    }), encoding="utf-8")

    detail = client.get("/research/evaluations/with-context").json()
    raw = json.dumps(detail)
    assert "secret-model-never-expose" not in raw and "secret-persona-slug" not in raw
    c = detail["cases"][0]
    assert c["notebook"] == [{"label": "Obiettivo", "value": "Migliorare fisica"}]
    assert c["profile"][0]["inverted"] is True
    assert c["history"] == [{"n": 1, "role": "assistant", "step": "Presentazione", "text": "Ciao!"}]

    # Fallback directly from casi.json + modelli/ chat when contesto.json is absent.
    fallback_task = {**task, "id": "fallback-ctx"}
    write_task(root, "2026-12-07-fallback", fallback_task)
    chat_dir = root / "conversazioni-simulate" / "modelli" / "hidden-model-v2"
    chat_dir.mkdir(parents=True, exist_ok=True)
    (chat_dir / "qsa-local-confuso.json").write_text(json.dumps({
        "transcript": [
            {"role": "assistant", "step": "intro", "content": "Ciao iniziale."},
            {"role": "user", "step": "intro", "content": "Eccomi."},
            {"role": "assistant", "step": "cognitive", "content": "Turno precedente completo senza alcun taglio!"},
            {"role": "user", "step": "cognitive", "content": "Dubbio attuale."},
            {"role": "assistant", "step": "cognitive", "content": "Risposta target."},
            {"role": "user", "step": "affective", "content": "Turno futuro segreto."},
        ],
    }), encoding="utf-8")
    (root / "esperimenti" / "2026-12-07-fallback" / "casi.json").write_text(json.dumps({
        "cases": {"x01": {"folder": "hidden-model-v2", "file": "qsa-local-confuso.json", "turn": 4, "judge_v3": {"a": {"label": "sì"}}}},
    }), encoding="utf-8")

    fb = client.get("/research/evaluations/fallback-ctx").json()
    fb_raw = json.dumps(fb)
    for hidden in ("hidden-model-v2", "qsa-local-confuso", "confuso", "judge_v3", "Turno futuro segreto"):
        assert hidden not in fb_raw
    fc = fb["cases"][0]
    assert fc["blocks"][0]["text"] == "Turno precedente completo senza alcun taglio!"
    assert [h["text"] for h in fc["history"]] == ["Ciao iniziale.", "Eccomi."]


def test_only_reviewed_user_excerpts_enter_their_own_evaluations_and_scores(api, tmp_path):
    from backend import research_user_evaluations as users

    client, db, identity, docs, monkeypatch = api
    memory = tmp_path.parent / f"{tmp_path.name}-memory"
    monkeypatch.setenv("SESSION_MEMORY_DIR", str(memory))
    monkeypatch.setenv("RESEARCH_ONLY", "true")
    task = users.prepare([{
        "transcript": [
            {"role": "user", "content": "Sono Ada Ortica di Città-XYZ, email ada@example.test."},
            {"role": "assistant", "content": "Come studi chimica, Ada?"},
            {"role": "user", "content": "Mi perdo al secondo esercizio."},
            {"role": "assistant", "content": "Rileggiamo insieme il secondo esercizio."},
            {"role": "user", "content": "Turno futuro."},
        ],
        "identifiers": ["Ada Ortica", "Ada", "Città-XYZ"],
        "context": "Ada preferisce disegnare schemi.",
        "turn": 3,
        "session_id": "id-interno-da-non-esporre",
    }])
    task_id = task["id"]
    case_id = task["cases"][0]["id"]
    root = users.private_dir()
    assert root is not None and not root.is_relative_to(docs)
    root.mkdir(parents=True)
    file = root / f"{task_id}.json"
    file.write_text(json.dumps({"reviewed": False, "task": task}))
    assert client.get(f"/research/evaluations/{task_id}").status_code == 404
    file.write_text(json.dumps({"reviewed": True, "task": task}))
    result = client.get(f"/research/evaluations/{task_id}")
    assert result.status_code == 200
    assert result.json()["source"] == "user"
    assert result.json()["note"] is False
    assert result.json()["cases"][0]["blocks"][-2]["text"] == "Mi perdo al secondo esercizio."
    assert len(result.json()["cases"][0]["history"]) == 1
    assert all(term not in result.text for term in
               ["Ada", "Città-XYZ", "@example.test", "id-interno-da-non-esporre", "Turno futuro"])
    assert [item.get("source") for item in client.get("/research/evaluations").json()] == [None, "user"]
    assert client.get(f"/research/evaluations/{task_id}/calibration").status_code == 404
    assert client.get(f"/research/docs/file?path={file}").status_code == 404
    with pytest.raises(ValueError):
        evaluations.export_answers(db, task_id, "a-salt")

    endpoint = f"/research/evaluations/{task_id}/{case_id}"
    votes = {item["key"]: 3 for item in users.CRITERIA}
    votes["consigli"] = 0
    assert client.put(endpoint, json={"voti": votes, "done": False}).status_code == 200
    assert client.get("/research/user-chat-scores").json()["criteria"][0]["score"] is None
    assert client.put(endpoint, json={"voti": votes, "done": True}).status_code == 200
    as_user(identity, RESEARCHER)
    assert client.put(endpoint, json={"skipped": True, "done": True}).status_code == 200
    body = client.get("/research/user-chat-scores").json()
    assert body["cases"] == 1
    assert body["criteria"][0]["score"] == 100
    assert body["criteria"][0]["cases"] == 1
    assert next(item for item in body["criteria"] if item["key"] == "consigli")["score"] is None
    assert "username" not in json.dumps(body)
    as_user(identity, STUDENT)
    assert client.get("/research/user-chat-scores").status_code == 404
    assert client.get(f"/research/evaluations/{task_id}").status_code == 404
    as_user(identity, TEACHER)
    monkeypatch.setenv("RESEARCH_ONLY", "false")
    assert client.get(f"/research/evaluations/{task_id}").status_code == 404
    assert client.get("/research/user-chat-scores").status_code == 404
