"""Tappe a scelta (F4, #1162): classificazione, progresso e selettore web.

Synthetic PostgreSQL only. The free block lives in code (D7a): these tests pin
that every id exists in the factory steps, that linear paths stay linear, and
that the progress endpoint reads only the owner's student messages.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import auth, database, models, prompt_config, stage_layout
from backend.routes import chat as chat_routes
from backend.tests.artifact_database import artifact_session

FACTORY_STEPS = {
    "QSA": prompt_config.DEFAULT_GUIDED_STEPS,
    "QSAr": prompt_config.DEFAULT_QSAR_GUIDED_STEPS,
}

LINEAR = ("SAVICKAS", "EVENTO_STUDIO", "FUTURO", "OBIETTIVO_STUDIO", "RIASEC")


def _factory_ids(questionnaire_type: str) -> set[str]:
    return {step["id"] for step in FACTORY_STEPS[questionnaire_type]}


def test_free_block_ids_exist_in_factory_steps():
    for questionnaire_type in ("QSA", "QSAr"):
        known = _factory_ids(questionnaire_type)
        declared = (
            stage_layout.OPENING_ORDER[stage_layout._norm(questionnaire_type)]
            + stage_layout.FREE_ORDER[stage_layout._norm(questionnaire_type)]
            + stage_layout.CLOSING_ORDER[stage_layout._norm(questionnaire_type)]
        )
        assert set(declared) <= known, sorted(set(declared) - known)
    assert stage_layout.free_stage_ids("QSA") == frozenset(stage_layout.FREE_ORDER["QSA"])
    assert len(stage_layout.free_stage_ids("QSA")) == 6
    assert len(stage_layout.free_stage_ids("QSAr")) == 5


@pytest.mark.parametrize("questionnaire_type", LINEAR)
def test_linear_paths_have_no_free_block(questionnaire_type):
    assert stage_layout.free_stage_ids(questionnaire_type) == frozenset()
    assert not stage_layout.is_free_order(questionnaire_type)
    step = models.GuidedStep(id="anything", questionnaire_type=questionnaire_type,
                             sort_order=1, label="Step", prompt="p")
    assert stage_layout.stage_kind(step) == "linear"


def test_stage_kind_classifies_free_path_steps():
    def kind(questionnaire_type: str, step_id: str) -> str:
        return stage_layout.stage_kind(
            models.GuidedStep(id=step_id, questionnaire_type=questionnaire_type,
                              sort_order=0, label="Step", prompt="p"))

    assert kind("QSA", "cognitive") == "opening"
    assert kind("QSA", "sl-motivation") == "free"
    assert kind("QSA", "sl-synthesis") == "closing"
    assert kind("QSA", "custom-admin-step") == "linear"
    assert kind("QSAr", "qsar-processing") == "free"
    assert kind("QSAr", "qsar-strategies") == "closing"


def test_stage_progress_counts_only_the_owner_student_messages():
    with artifact_session() as db:
        db.add_all([
            models.Log(session_id="s1", action="chat_message", username="alice",
                       questionnaire_type="QSA", phase="sl-motivation", details={}),
            # An exploration in the same phase is not a student message.
            models.Log(session_id="s1", action="chat_message", username="alice",
                       questionnaire_type="QSA", phase="sl-elaboration",
                       details={"exploration": {"id": "branch-1"}}),
            # Another user's messages never count, even in the same session id.
            models.Log(session_id="s1", action="chat_message", username="bruno",
                       questionnaire_type="QSA", phase="sl-selfcontrol", details={}),
            # Another session never counts.
            models.Log(session_id="s2", action="chat_message", username="alice",
                       questionnaire_type="QSA", phase="sl-emotions", details={}),
        ])
        db.commit()

        progress = stage_layout.stage_progress(db, "s1", "QSA", "alice")
        assert progress.covered == ["sl-motivation"]
        assert progress.missing == [
            "sl-elaboration", "sl-selfcontrol", "sl-emotions",
            "sl-attribution", "sl-social",
        ]
        assert progress.current == "sl-motivation"

        # A linear instrument has nothing to track.
        empty = stage_layout.stage_progress(db, "s1", "SAVICKAS", "alice")
        assert (empty.covered, empty.missing, empty.current) == ([], [], None)


@pytest.fixture(autouse=True)
def _isolated_ai_service(monkeypatch):
    """Pin the real AIService on the test DB (test isolation, #1182).

    test_smoke (imported by other suites and before this module in the full
    suite) replaces ``chat_routes.AIService`` with a fake bound to its own DB
    that has no ``stage_choice_ui`` key. That leaked here, so the flag read
    stayed False even after enabling the config on this isolated session.
    """
    from backend.ai_service import AIService as RealAIService
    monkeypatch.setattr(chat_routes, "AIService", RealAIService)


def _app(db, username: str) -> TestClient:
    app = FastAPI()
    app.include_router(chat_routes.router)
    identity = {"username": username, "authenticated": True, "is_admin": False}
    app.dependency_overrides[database.get_db] = lambda: db
    app.dependency_overrides[auth.get_identity_view_as] = lambda: identity
    app.dependency_overrides[auth.get_current_user] = lambda: identity
    return TestClient(app)


def test_guided_progress_endpoint_is_owner_only():
    with artifact_session() as db:
        db.add(models.Log(session_id="shared-session", action="chat_message",
                          username="alice", questionnaire_type="QSA",
                          phase="sl-motivation", details={}))
        db.commit()

        forbidden = _app(db, "bruno").get(
            "/guided/progress?session_id=shared-session&questionnaire_type=QSA")
        assert forbidden.status_code == 403, forbidden.text

        owner = _app(db, "alice").get(
            "/guided/progress?session_id=shared-session&questionnaire_type=QSA")
        assert owner.status_code == 200, owner.text
        body = owner.json()
        assert body["covered"] == ["sl-motivation"]
        assert "sl-motivation" not in body["missing"]
        assert len(body["missing"]) == 5


def test_guided_ui_texts_marks_free_steps_and_reads_the_flag():
    with artifact_session() as db:
        client = _app(db, "alice")
        payload = client.get("/qsa/guided-ui-texts?questionnaire_type=QSA&lang=it").json()
        steps = {step["id"]: step for step in payload["guided_steps"]}
        assert steps["sl-motivation"]["free_order"] is True
        assert steps["cognitive"]["free_order"] is False
        assert steps["sl-synthesis"]["free_order"] is False
        # Flag off by default: today's interface.
        assert payload["stage_choice_ui"] is False

        db.add(models.Config(key="stage_choice_ui", value="true"))
        db.commit()
        enabled = client.get("/qsa/guided-ui-texts?questionnaire_type=QSA&lang=it").json()
        assert enabled["stage_choice_ui"] is True
