"""One-off migration to the pedagogical contract (2026-12-04).

A stored prompt changes only when it is still the previous factory text; a
customised one stays and is reported for the review page (#775).
"""
from backend import models, prompt_revisions
from backend.pedagogical_contract_migration import PREVIOUS, migrate, previous_factory_text
from backend.prompt_factory_alignment import factory_catalog
from backend.tests.artifact_database import artifact_session


def test_factory_rows_move_to_the_new_text_and_customised_rows_stay():
    configs, steps = factory_catalog()
    with artifact_session() as db:
        old_intro = previous_factory_text("configs", "prompt_intro")
        db.add(models.Config(key="prompt_intro", value=old_intro))
        db.add(models.Config(key="prompt_qsar_intro", value="Admin wording: explain only when asked."))
        step = db.get(models.GuidedStep, "sl-synthesis")
        if step is None:
            from backend import chat_logic
            chat_logic._ensure_questionnaire_guided_steps(db, "QSA")
            step = db.get(models.GuidedStep, "sl-synthesis")
        step.prompt = previous_factory_text("steps", "sl-synthesis")
        db.flush()

        preserved = migrate(db)
        db.flush()

        assert db.get(models.Config, "prompt_intro").value == configs["prompt_intro"]
        assert db.get(models.Config, "prompt_qsar_intro").value == "Admin wording: explain only when asked."
        assert db.get(models.GuidedStep, "sl-synthesis").prompt == steps["sl-synthesis"]["prompt"]
        assert {"scope": "config", "key": "prompt_qsar_intro"} in [
            {"scope": item["scope"], "key": item["key"]} for item in preserved]
        revision = prompt_revisions.latest(db, "config", "prompt_intro")
        assert revision is not None and revision.origin == prompt_revisions.ORIGIN_MIGRATION
        assert migrate(db) == preserved  # idempotent


def test_previous_texts_cover_every_changed_factory_prompt():
    assert "prompt_intro" in PREVIOUS["configs"] and "sl-synthesis" in PREVIOUS["steps"]
    assert previous_factory_text("steps", "sl-synthesis").endswith(
        "If useful, name the area that deserves attention first and explain briefly why.")
