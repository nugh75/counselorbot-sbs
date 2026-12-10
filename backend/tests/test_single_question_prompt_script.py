"""The #1201 alignment script: dry run, one-transaction apply, stop on a missing phrase.

Runs on the disposable PostgreSQL used by the backend suite.
    DATABASE_URL=postgresql://postgres:test@localhost:55440/counselorbot_test \
        python3 -m pytest backend/tests/test_single_question_prompt_script.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import single_question_prompts as sqp  # noqa: E402
from backend import models, prompt_revisions  # noqa: E402
from backend.tests.artifact_database import artifact_session  # noqa: E402


def _keys(scope):
    seen = []
    for replacement in sqp.SUBSTITUTIONS:
        if replacement.scope == scope and replacement.key not in seen:
            seen.append(replacement.key)
    return seen


def _old_value(scope, key):
    parts = [replacement.befores[0]
             for replacement in sqp.SUBSTITUTIONS
             if replacement.scope == scope and replacement.key == key]
    return " ".join(parts)


def _seed(db):
    for index, key in enumerate(_keys(sqp.SCOPE_CONFIG)):
        db.add(models.Config(key=key, value=_old_value(sqp.SCOPE_CONFIG, key), description=""))
    for index, step_id in enumerate(_keys(sqp.SCOPE_STEP)):
        db.add(models.GuidedStep(
            id=step_id, questionnaire_type="QSA", sort_order=index, label=step_id,
            prompt=_old_value(sqp.SCOPE_STEP, step_id), system_prompt_mode="generic", color_theme="blue",
        ))
    db.flush()


def test_dry_run_reports_every_key_as_to_change_and_writes_nothing():
    with artifact_session() as db:
        _seed(db)
        results = sqp.plan(db)
        assert {result.status for result in results} == {sqp.TO_CHANGE}
        assert len(results) == len(_keys(sqp.SCOPE_CONFIG)) + len(_keys(sqp.SCOPE_STEP))
        assert db.query(models.PromptRevision).count() == 0


def test_apply_writes_in_one_transaction_records_revisions_and_is_idempotent():
    with artifact_session() as db:
        _seed(db)
        results, written = sqp.apply(db)
        db.commit()
        assert written == len(sqp.SUBSTITUTIONS)
        assert {result.status for result in results} == {sqp.TO_CHANGE}

        configs = {row.key: row.value for row in db.query(models.Config).all()}
        steps = {row.id: row.prompt for row in db.query(models.GuidedStep).all()}
        for replacement in sqp.SUBSTITUTIONS:
            value = configs[replacement.key] if replacement.scope == sqp.SCOPE_CONFIG else steps[replacement.key]
            assert replacement.after in value or replacement.after == "", replacement.key
            for before in replacement.befores:
                assert before not in value, replacement.key

        for key in _keys(sqp.SCOPE_CONFIG):
            latest = prompt_revisions.latest(db, prompt_revisions.SCOPE_CONFIG, key)
            assert latest.origin == prompt_revisions.ORIGIN_ADMIN
            assert latest.note == sqp.NOTE
        for step_id in _keys(sqp.SCOPE_STEP):
            latest = prompt_revisions.latest(db, prompt_revisions.SCOPE_GUIDED_STEP, step_id)
            assert latest.origin == prompt_revisions.ORIGIN_ADMIN
            assert latest.note == sqp.NOTE

        assert {result.status for result in sqp.plan(db)} == {sqp.ALREADY_NEW}
        _, second = sqp.apply(db)
        assert second == 0


def test_a_missing_phrase_aborts_before_any_write():
    with artifact_session() as db:
        _seed(db)
        row = db.query(models.Config).filter_by(key="prompt_savickas_summary").one()
        row.value = "An admin text that contains neither the old nor the new sentence."
        db.flush()

        with pytest.raises(RuntimeError, match="Frasi mancanti"):
            sqp.apply(db)

        assert db.query(models.PromptRevision).count() == 0
        assert db.query(models.Config).filter_by(key="prompt_factor").one().value == _old_value(
            sqp.SCOPE_CONFIG, "prompt_factor")


def test_qpcc_semicolon_variant_is_recognised_and_replaced():
    # The live QPCC step uses a semicolon before the optional clause.
    phrase = (
        "Stay with this area: exactly ONE question per turn on what they do, how they choose "
        "and what it produces; explore other aspects in later turns only if needed."
    )
    with artifact_session() as db:
        _seed(db)
        row = db.query(models.GuidedStep).filter_by(id="qpcc-comunicazione").one()
        row.prompt = phrase
        db.flush()

        by_key = {(result.scope, result.key): result for result in sqp.plan(db)}
        assert by_key[(sqp.SCOPE_STEP, "qpcc-comunicazione")].status == sqp.TO_CHANGE

        sqp.apply(db)
        db.commit()
        db.refresh(row)
        assert row.prompt == sqp.STAY_NEW


def test_a_row_missing_from_the_database_is_reported_missing():
    with artifact_session() as db:
        _seed(db)
        db.query(models.Config).filter_by(key="prompt_futuro_summary").delete()
        db.flush()
        results = sqp.plan(db)
        by_key = {(result.scope, result.key): result for result in results}
        assert by_key[(sqp.SCOPE_CONFIG, "prompt_futuro_summary")].status == sqp.MISSING
