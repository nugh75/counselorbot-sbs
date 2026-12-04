"""One-off migration to the pedagogical contract (2026-12-04).

A stored prompt changes only when it is still the previous factory text; a
customised one stays and is reported for the review page (#775), except the
rows the user approved for a one-off overwrite on 2026-12-04.
"""
from backend import models, prompt_revisions
from backend.pedagogical_contract_migration import (
    APPROVED_OVERWRITE,
    OVERWRITE_DONE_KEY,
    PREVIOUS,
    migrate,
    previous_factory_text,
)
from backend.prompt_factory_alignment import factory_catalog
from backend.tests.artifact_database import artifact_session


CUSTOM_KEPT = "prompt_obbstudio_intro"  # customisable, not in the approved list


def _row(db, key, value):
    row = db.get(models.Config, key)
    if row is None:
        db.add(models.Config(key=key, value=value))
    else:
        row.value = value


def test_factory_rows_move_to_the_new_text_and_customised_rows_stay():
    configs, steps = factory_catalog()
    assert CUSTOM_KEPT in PREVIOUS["configs"] and CUSTOM_KEPT not in APPROVED_OVERWRITE
    with artifact_session() as db:
        old_intro = previous_factory_text("configs", "prompt_intro")
        db.add(models.Config(key="prompt_intro", value=old_intro))
        _row(db, CUSTOM_KEPT, "Admin wording: explain only when asked.")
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
        assert db.get(models.Config, CUSTOM_KEPT).value == "Admin wording: explain only when asked."
        assert db.get(models.GuidedStep, "sl-synthesis").prompt == steps["sl-synthesis"]["prompt"]
        assert {"scope": "config", "key": CUSTOM_KEPT} in [
            {"scope": item["scope"], "key": item["key"]} for item in preserved]
        revision = prompt_revisions.latest(db, "config", "prompt_intro")
        assert revision is not None and revision.origin == prompt_revisions.ORIGIN_MIGRATION
        assert migrate(db) == preserved  # idempotent


def test_previous_texts_cover_every_changed_factory_prompt():
    assert "prompt_intro" in PREVIOUS["configs"] and "sl-synthesis" in PREVIOUS["steps"]
    assert previous_factory_text("steps", "sl-synthesis").endswith(
        "If useful, name the area that deserves attention first and explain briefly why.")


def test_approved_customised_rows_are_overwritten_once_and_kept_in_history():
    configs, _ = factory_catalog()
    assert len(APPROVED_OVERWRITE) == 11
    with artifact_session() as db:
        for key in APPROVED_OVERWRITE:
            _row(db, key, f"Admin wording for {key}.")
        db.flush()

        preserved = migrate(db)
        db.flush()

        assert not {item["key"] for item in preserved} & APPROVED_OVERWRITE
        assert db.get(models.Config, OVERWRITE_DONE_KEY) is not None
        for key in APPROVED_OVERWRITE:
            assert db.get(models.Config, key).value == configs[key], key
            history = [rev.value for rev in db.query(models.PromptRevision).filter_by(scope="config", target_key=key)]
            assert f"Admin wording for {key}." in history, key
            latest = prompt_revisions.latest(db, "config", key)
            assert latest.value == configs[key] and latest.origin == prompt_revisions.ORIGIN_MIGRATION

        # One-off: a later customisation survives the next startup.
        _row(db, "prompt_intro", "Admin wording after the overwrite.")
        db.flush()
        again = migrate(db)
        assert db.get(models.Config, "prompt_intro").value == "Admin wording after the overwrite."
        assert "prompt_intro" in {item["key"] for item in again}
