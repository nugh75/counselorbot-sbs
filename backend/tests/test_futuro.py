"""«Pensare al futuro»: percorso a intervista, blocchi privati, obiettivo, notice e note."""
import json
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, futuro_blocks, futuro_notice, models
from backend.chat_logic import _ensure_questionnaire_guided_steps
from backend.prompt_config import DEFAULT_FUTURO_GUIDED_STEPS
from backend.routes import futuro as futuro_routes
from backend.routes import goals as goals_routes
from backend.tests.artifact_database import artifact_session

STEPS = ("patto", "accende", "sguardo", "riconosco", "mondo", "scenari", "passo")
LANGS = ("en", "es", "fr", "de", "sv")


def test_the_path_has_seven_steps_seeded_once_with_labels_and_questions():
    from backend.guided_step_label_i18n import STEP_LABEL_I18N
    from backend.guided_step_questions_seed import DEFAULT_GUIDED_STEP_QUESTIONS

    assert [step["id"] for step in DEFAULT_FUTURO_GUIDED_STEPS] == [f"futuro-{s}" for s in STEPS]
    assert [step["sort_order"] for step in DEFAULT_FUTURO_GUIDED_STEPS] == list(range(7))
    with artifact_session() as db:
        _ensure_questionnaire_guided_steps(db, "FUTURO")
        _ensure_questionnaire_guided_steps(db, "FUTURO")
        rows = db.query(models.GuidedStep).filter_by(questionnaire_type="FUTURO").all()
        assert len(rows) == 7
        for row in rows:
            assert all((row.label_i18n or {}).get(lang) for lang in LANGS), row.id
            assert STEP_LABEL_I18N[row.id]
            assert DEFAULT_GUIDED_STEP_QUESTIONS["FUTURO"][row.id]
    translations = json.load(open("backend/translations_seed.json", encoding="utf-8"))["guided_step_questions"]["FUTURO"]
    for suffix in STEPS:
        for lang in LANGS:
            assert translations[f"futuro-{suffix}"][lang]


def test_prompts_are_registered_and_factory_aligned():
    from backend.prompt_factory_alignment import factory_catalog
    from backend.prompt_registry import REGISTRY

    configs, steps = factory_catalog()
    for key in ("prompt_futuro_interview", "prompt_futuro_summary"):
        assert key in configs and f"config:{key}" in REGISTRY
    for suffix in STEPS:
        step_id = f"futuro-{suffix}"
        assert step_id in steps and f"guided_step:{step_id}" in REGISTRY
    assert "prompt_meta_FUTURO" in {item["key"] for item in __import__("backend.prompt_config", fromlist=["x"]).META_SYSTEM_PROMPT_DEFINITIONS}
    assert "futuro-interview" in __import__("backend.prompt_config", fromlist=["x"]).MODE_TO_SYSTEM_PROMPT_KEY


def test_private_blocks_are_parsed_hidden_and_capped():
    cards = ("```futuro_cards\n" + json.dumps({"cards": [
        {"text": "Curiosità", "kind": "real", "note": "Dai dati"},
        {"text": "Prudenza", "kind": "opposite", "note": ""},
        {"text": "x", "kind": "not-a-kind"},
    ]}) + "\n```")
    scenarios = ("```futuro_scenarios\n" + json.dumps({"scenarios": [
        {"title": "Un anno all'estero", "story": "Una giornata lontano da casa.", "steps": ["Cercare un programma", "Parlarne"]},
        {"title": "Laboratorio", "story": "Un progetto con altri.", "steps": ["Chiedere", "Provare"]},
        {"title": "Studio", "story": "Un percorso scelto.", "steps": ["Informarsi"]},
    ]}) + "\n```")
    text = "Risposta visibile.\n\n" + cards + "\n" + scenarios + "\n[[AVANZA_STEP]]"
    cleaned, draft = futuro_blocks.extract(text)
    assert "```futuro" not in cleaned and cleaned.startswith("Risposta visibile.")
    assert [card["kind"] for card in draft["cards"]] == ["real", "opposite", "real"]
    assert len(draft["scenarios"]) == 3
    assert futuro_blocks.strip_for_display("Testo\n```futuro_cards\n{\"cards\": [") == "Testo"
    assert futuro_blocks.strip_for_display("Testo\n```futuro_scenari\n{\"scenarios\": [") == "Testo"
    assert futuro_blocks.extract(text.replace("futuro_scenarios", "futuro_scenari")) == (cleaned, draft)
    _, payload, _ = scenarios.split("```")
    tagged = "<futuro_scenari" + payload.removeprefix("futuro_scenarios") + "</futuro_scenari>"
    assert futuro_blocks.extract("Risposta visibile.\n" + tagged)[1]["scenarios"] == draft["scenarios"]
    assert futuro_blocks.strip_for_display("Risposta visibile.\n<futuro_scenari\n{\"scenarios\": [") == "Risposta visibile."
    assert futuro_blocks.strip_for_display("Risposta visibile.\n<fut") == "Risposta visibile."
    assert futuro_blocks.directive("futuro-riconosco") and "futuro_cards" in futuro_blocks.directive("futuro-riconosco")
    assert "futuro_scenarios" in futuro_blocks.directive("futuro-scenari")
    assert futuro_blocks.directive("futuro-mondo") == ""


@pytest.mark.parametrize("stream", [False, True])
def test_chat_hands_cards_scenarios_and_goal_to_the_client_and_hides_them(monkeypatch, stream):
    from backend.tests.test_smoke import _FakeAIService, _fake_user_identity, _TestSession, client, main

    summary = "Hai scelto un primo passo."
    raw = (
        summary + "\n\n```futuro_cards\n" + json.dumps({"cards": [{"text": "Curiosità", "kind": "real"}]}) + "\n```"
        + "\n```futuro_scenari\n" + json.dumps({"scenarios": [{"title": "Uno", "story": "Storia", "steps": ["Passo"]}]}) + "\n```"
        + "\n```goal\n" + json.dumps({"title": "Provare il laboratorio", "motivation": "Mi interessa"}) + "\n```"
        + "\n[[AVANZA_STEP]]"
    )
    sid = "futuro-chat-stream" if stream else "futuro-chat-sync"

    def output(*args, **kwargs):
        for char in raw:
            yield {"type": "content", "text": char}

    import backend.routes.chat as chat_routes
    monkeypatch.setattr(chat_routes, "AIService", _FakeAIService)
    monkeypatch.setattr(_FakeAIService, "stream_response", output)
    monkeypatch.setattr(_FakeAIService, "get_response", lambda *args, **kwargs: raw)
    main.app.dependency_overrides[auth.get_identity_view_as] = _fake_user_identity
    try:
        response = client.post("/chat/stream" if stream else "/chat", json={
            "session_id": sid, "message": "Chiudo", "mode": "futuro-summary",
            "questionnaire_type": "FUTURO", "phase": "futuro-passo", "language": "it",
        })
        assert response.status_code == 200
        if stream:
            events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
            body = next(event for event in events if event.get("done"))
            assert all("```futuro" not in event.get("display", "") for event in events)
            assert all("```goal" not in event.get("display", "") for event in events)
        else:
            body = response.json()
        assert body["response"].startswith(summary)
        assert body["futuro_cards"][0]["text"] == "Curiosità"
        assert body["futuro_scenarios"][0]["title"] == "Uno"
        assert body["goal_draft"]["title"] == "Provare il laboratorio"
    finally:
        main.app.dependency_overrides.pop(auth.get_identity_view_as, None)
        with _TestSession() as db:
            db.query(models.Log).filter_by(session_id=sid).delete()
            db.commit()


@pytest.fixture
def notice_api(monkeypatch):
    calls = []

    class FakeModel:
        def __init__(self, *args, **kwargs):
            pass

        def get_response(self, prompt, system, mode, **kwargs):
            batch = json.loads(prompt.splitlines()[-1])
            first = batch[0]
            calls.append(system)
            quote = first["text"][:40]
            return json.dumps({
                "sections": {name: [{"text": f"Nota {name}", "evidence": [{"source": first["id"], "quote": quote}]}]
                             for name in futuro_notice.SECTIONS},
                "conversation_prompts": [{"text": "Cosa ti incuriosisce di più?"}, {"text": "Quale passo vuoi provare?"}],
            })

    monkeypatch.setattr(futuro_notice, "AIService", FakeModel)

    with artifact_session() as db:
        group = models.StudentGroup(code="GR-FUTURO", name="Futuro", owner_username="teacher")
        other = models.StudentGroup(code="GR-OTHER", name="Other", owner_username="unrelated")
        db.add_all([group, other]); db.flush()
        db.add_all([
            models.GroupMembership(group_id=group.id, username="student", joined_via="web"),
            models.Log(username="student", session_id="futuro-session", questionnaire_type="FUTURO",
                       action="chat_message", details={"user_input": "Mi affascina l'astronomia e vorrei fare qualcosa per il clima", "bot_response": "Risposta"}),
        ])
        db.commit()
        identity = {"username": "teacher", "authenticated": True, "is_admin": False,
                    "is_researcher": False, "groups": ["docenti"]}
        app = FastAPI()
        app.include_router(futuro_routes.router)
        app.include_router(goals_routes.router)
        app.dependency_overrides[database.get_db] = lambda: db
        app.dependency_overrides[auth.get_current_user] = lambda: identity
        app.dependency_overrides[auth.get_current_plan_manager] = lambda: identity
        with TestClient(app) as client:
            yield client, db, identity, group.id, calls


def test_notice_is_visible_to_the_student_and_the_class_teacher_notes_are_append_only(notice_api):
    client, db, identity, group_id, calls = notice_api
    identity.update(username="student", groups=[])
    student_url = "/user/futuro-notice"
    state = client.get(student_url).json()
    assert state["username"] == "student" and state["status"] == "missing" and state["pending_chunks"]
    for chunk in state["pending_chunks"]:
        assert client.post(student_url, params={"chunk": chunk}).status_code == 200
    ready = client.get(student_url).json()
    assert ready["status"] == "ready" and ready["sections"]["motivation"][0]["text"] == "Nota motivation"
    assert ready["conversation_prompts"][0] == "Cosa ti incuriosisce di più?"

    identity.update(username="teacher")
    teacher_url = f"/admin/groups/{group_id}/students/student/futuro-notice"
    assert client.get(teacher_url).json()["status"] == "ready"
    assert client.post(teacher_url, params={"chunk": "a" * 64}).status_code == 409

    # Lo studente scrive sul proprio notice; il docente sulla classe.
    identity.update(username="student", groups=[])
    assert client.post("/user/futuro-notice/notes", json={"text": "La mia nota"}).status_code == 201
    identity.update(username="teacher", groups=["docenti"])
    assert client.post(f"{teacher_url}/notes", json={"text": "Nota del docente"}).status_code == 201
    notes = client.get(f"{teacher_url}/notes").json()
    assert [note["author_role"] for note in notes] == ["student", "teacher"]
    assert [note["author_username"] for note in notes] == ["student", "teacher"]
    assert [note["text"] for note in notes] == ["La mia nota", "Nota del docente"]

    # Un altro docente non accede al notice della classe.
    identity.update(username="unrelated", groups=["docenti"])
    assert client.get(teacher_url).status_code == 403


def test_another_teacher_and_a_different_student_cannot_read_the_notice(notice_api):
    client, db, identity, group_id, calls = notice_api
    identity.update(username="unrelated", groups=["docenti"])
    url = f"/admin/groups/{group_id}/students/student/futuro-notice"
    assert client.get(url).status_code == 403
    assert client.post(url, params={"chunk": "a" * 64}).status_code == 403
    assert client.post(f"{url}/notes", json={"text": "x"}).status_code == 403

    # Lo studente vede solo il proprio: l'endpoint non accetta un altro username.
    identity.update(username="student", groups=[])
    assert client.get("/user/futuro-notice").json()["username"] == "student"


def test_saving_the_goal_happens_only_on_an_explicit_request(notice_api):
    client, db, identity, group_id, calls = notice_api
    identity.update(username="student", groups=[])
    assert db.query(models.PersonalGoal).filter_by(username="student").count() == 0
    created = client.post("/user/goals", json={"title": "Provare il laboratorio", "motivation": "Mi interessa"})
    assert created.status_code == 201, created.text
    assert db.query(models.PersonalGoal).filter_by(username="student").count() == 1


def test_questionnaire_data_enter_as_implicit_raw_background():
    from backend.futuro_context import implicit_questionnaire_context

    with artifact_session() as db:
        db.add(models.QuestionnaireResult(username="student", session_id="qsa", questionnaire_type="QSA",
                                          scores={"C1": 7, "A6": 5},
                                          submitted_at=datetime(2026, 11, 1, 8, tzinfo=timezone.utc)))
        db.add(models.QuestionnaireResult(username="other", session_id="other", questionnaire_type="QSA",
                                          scores={"C1": 2}))
        db.commit()
        block = implicit_questionnaire_context(db, "student")
        assert "QSA" in block and "C1=7" in block and "A6=5" in block
        assert "never as a summary" in block and "other" not in block
        assert implicit_questionnaire_context(db, "nobody") == ""
