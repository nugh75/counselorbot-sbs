"""Prompt-change engine (#1208): dry run, one-transaction apply, backup, revert.

The first plan is the #1201 table (one question per stage). Runs on the
disposable PostgreSQL used by the backend suite, never on a real database:
    DATABASE_URL=postgresql://postgres:test@localhost:55440/counselorbot_test \
        python3 -m pytest backend/tests/test_prompt_changes_script.py -q
"""
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import prompt_changes as pc  # noqa: E402
from backend import models, prompt_revisions  # noqa: E402
from backend.tests.artifact_database import artifact_session  # noqa: E402

PLAN_PATH = ROOT / "scripts" / "prompt_changes" / "2026-12-11-una-domanda.json"
PLAN = pc.load_plan(PLAN_PATH)
CONFIG = prompt_revisions.SCOPE_CONFIG
STEP = prompt_revisions.SCOPE_GUIDED_STEP

STAY_NEW = (
    "Stay with this area: after the opening question ask no further questions; give back what they do, "
    "how they choose and what it produces, in their words."
)


def _keys(scope):
    seen = []
    for change in PLAN.changes:
        if change.scope == scope and change.key not in seen:
            seen.append(change.key)
    return seen


def _old_value(scope, key):
    return " ".join(c.befores[0] for c in PLAN.changes if c.scope == scope and c.key == key)


def _seed(db):
    for key in _keys(CONFIG):
        db.add(models.Config(key=key, value=_old_value(CONFIG, key), description=""))
    for index, step_id in enumerate(_keys(STEP)):
        db.add(models.GuidedStep(
            id=step_id, questionnaire_type="QSA", sort_order=index, label=step_id,
            prompt=_old_value(STEP, step_id), system_prompt_mode="generic", color_theme="blue",
        ))
    db.flush()


def _live(db):
    configs = {row.key: row.value for row in db.query(models.Config).all()}
    steps = {row.id: row.prompt for row in db.query(models.GuidedStep).all()}
    return {**{(CONFIG, k): v for k, v in configs.items()}, **{(STEP, k): v for k, v in steps.items()}}


def test_plan_file_is_valid_and_covers_both_scopes():
    assert PLAN.id == "2026-12-11-una-domanda"
    assert len(PLAN.changes) == 31
    assert {change.scope for change in PLAN.changes} == {CONFIG, STEP}


def test_a_malformed_plan_is_refused(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"id": "x", "changes": [{"scope": "nowhere", "key": "k", "before": ["a"], "after": "b"}]}))
    with pytest.raises(ValueError, match="scope sconosciuto"):
        pc.load_plan(bad)


def test_dry_run_reports_every_key_as_to_change_and_writes_nothing():
    with artifact_session() as db:
        _seed(db)
        results = pc.check(db, PLAN)
        assert {result.status for result in results} == {pc.TO_CHANGE}
        assert len(results) == len(_keys(CONFIG)) + len(_keys(STEP))
        assert db.query(models.PromptRevision).count() == 0


def test_apply_saves_a_backup_first_records_revisions_and_is_idempotent(tmp_path):
    with artifact_session() as db:
        _seed(db)
        before = _live(db)
        results, replaced, backup_path = pc.apply(db, PLAN, tmp_path)
        db.commit()
        assert replaced == len(PLAN.changes)
        assert {result.status for result in results} == {pc.TO_CHANGE}

        live = _live(db)
        for change in PLAN.changes:
            value = live[(change.scope, change.key)]
            assert change.after in value or change.after == "", change.key
            for phrase in change.befores:
                assert phrase not in value, change.key

        backup = json.loads(backup_path.read_text(encoding="utf-8"))
        assert backup["kind"] == pc.BACKUP_KIND and backup["plan"] == PLAN.id
        assert backup["plan_sha256"] == PLAN.sha256
        assert {(e["scope"], e["key"]) for e in backup["entries"]} == set(before)
        for entry in backup["entries"]:
            assert entry["before"] == before[(entry["scope"], entry["key"])]
            assert entry["after"] == live[(entry["scope"], entry["key"])]

        for scope in (CONFIG, STEP):
            for key in _keys(scope):
                latest = prompt_revisions.latest(db, scope, key)
                assert latest.origin == prompt_revisions.ORIGIN_ADMIN
                assert latest.note == PLAN.note

        assert {result.status for result in pc.check(db, PLAN)} == {pc.ALREADY_NEW}
        _, second, second_backup = pc.apply(db, PLAN, tmp_path)
        assert second == 0 and second_backup is None
        assert len(list(tmp_path.iterdir())) == 1


def test_a_missing_phrase_aborts_before_any_write_or_backup(tmp_path):
    with artifact_session() as db:
        _seed(db)
        row = db.query(models.Config).filter_by(key="prompt_savickas_summary").one()
        row.value = "An admin text that contains neither the old nor the new sentence."
        db.flush()

        assert pc.MISSING in {result.status for result in pc.check(db, PLAN)}
        with pytest.raises(RuntimeError, match="Frasi mancanti"):
            pc.apply(db, PLAN, tmp_path)

        assert db.query(models.PromptRevision).count() == 0
        assert list(tmp_path.iterdir()) == []
        assert db.query(models.Config).filter_by(key="prompt_factor").one().value == _old_value(CONFIG, "prompt_factor")


def test_qpcc_semicolon_variant_is_recognised_and_replaced(tmp_path):
    phrase = (
        "Stay with this area: exactly ONE question per turn on what they do, how they choose "
        "and what it produces; explore other aspects in later turns only if needed."
    )
    with artifact_session() as db:
        _seed(db)
        row = db.query(models.GuidedStep).filter_by(id="qpcc-comunicazione").one()
        row.prompt = phrase
        db.flush()

        by_key = {(result.scope, result.key): result for result in pc.check(db, PLAN)}
        assert by_key[(STEP, "qpcc-comunicazione")].status == pc.TO_CHANGE

        pc.apply(db, PLAN, tmp_path)
        db.commit()
        db.refresh(row)
        assert row.prompt == STAY_NEW


def test_a_row_missing_from_the_database_is_reported_missing():
    with artifact_session() as db:
        _seed(db)
        db.query(models.Config).filter_by(key="prompt_futuro_summary").delete()
        db.flush()
        by_key = {(result.scope, result.key): result for result in pc.check(db, PLAN)}
        assert by_key[(CONFIG, "prompt_futuro_summary")].status == pc.MISSING


def test_revert_puts_the_saved_texts_back_and_is_idempotent(tmp_path):
    with artifact_session() as db:
        _seed(db)
        original = _live(db)
        _, _, backup_path = pc.apply(db, PLAN, tmp_path)
        db.commit()
        backup = pc.load_backup(backup_path)

        assert {result.status for result in pc.check_revert(db, backup)} == {pc.TO_REVERT}
        results, written = pc.revert(db, backup)
        db.commit()
        assert written == len(original)
        assert _live(db) == original
        latest = prompt_revisions.latest(db, CONFIG, "prompt_factor")
        assert latest.value == original[(CONFIG, "prompt_factor")]
        assert latest.note.startswith("ritorno indietro: " + PLAN.id)

        assert {result.status for result in pc.check_revert(db, backup)} == {pc.ALREADY_REVERTED}
        _, again = pc.revert(db, backup)
        assert again == 0
        assert {result.status for result in pc.check(db, PLAN)} == {pc.TO_CHANGE}


def test_revert_refuses_a_prompt_edited_after_the_apply(tmp_path):
    with artifact_session() as db:
        _seed(db)
        _, _, backup_path = pc.apply(db, PLAN, tmp_path)
        db.commit()
        row = db.query(models.Config).filter_by(key="prompt_factor").one()
        row.value = "Edited by an admin after the promotion."
        db.flush()
        revisions = db.query(models.PromptRevision).count()
        backup = pc.load_backup(backup_path)

        by_key = {(r.scope, r.key): r for r in pc.check_revert(db, backup)}
        assert by_key[(CONFIG, "prompt_factor")].status == pc.CHANGED_SINCE
        with pytest.raises(RuntimeError, match="Ritorno bloccato"):
            pc.revert(db, backup)
        assert db.query(models.PromptRevision).count() == revisions
        assert db.query(models.Config).filter_by(key="prompt_qpcc_factor").one().value != _old_value(
            CONFIG, "prompt_qpcc_factor")


def test_command_line_dry_run_apply_and_revert(tmp_path, monkeypatch, capsys):
    with artifact_session() as db:
        _seed(db)
        monkeypatch.setattr(db, "close", lambda: None)
        factory = lambda: db  # noqa: E731
        backups = tmp_path / "backups"

        assert pc.main([str(PLAN_PATH)], session_factory=factory) == 0
        assert "Prova a secco" in capsys.readouterr().out
        assert db.query(models.PromptRevision).count() == 0

        assert pc.main([str(PLAN_PATH), "--apply", "--backup-dir", str(backups)], session_factory=factory) == 0
        out = capsys.readouterr().out
        (backup_path,) = backups.iterdir()
        assert f"Copia dei testi precedenti: {backup_path}" in out
        assert f"--revert {backup_path}" in out

        assert pc.main(["--revert", str(backup_path)], session_factory=factory) == 0
        assert pc.TO_REVERT in capsys.readouterr().out
        assert pc.main(["--revert", str(backup_path), "--apply"], session_factory=factory) == 0
        assert {result.status for result in pc.check(db, PLAN)} == {pc.TO_CHANGE}

        db.query(models.Config).filter_by(key="prompt_futuro_summary").delete()
        db.flush()
        assert pc.main([str(PLAN_PATH)], session_factory=factory) == 1


FAKE_DOCKER = r'''#!/usr/bin/env python3
"""Stand-in for `docker exec` / `docker cp`: the "container" is a local folder."""
import os, shutil, subprocess, sys
root = os.environ["FAKE_CONTAINER_ROOT"]
def inside(path):
    return root + path if path.startswith("/tmp/") else path
def side(path):
    return inside(path.split(":", 1)[1]) if not path.startswith("/") and ":" in path else path
args = sys.argv[1:]
if args[0] == "exec":
    rest, cwd = args[1:], None
    if rest[0] == "-w":
        cwd, rest = os.environ["FAKE_APP_DIR"], rest[2:]
    program = [inside(arg) for arg in rest[1:]]
    if program[0] == "python":
        program[0] = sys.executable
    sys.exit(subprocess.call(program, cwd=cwd))
if args[0] == "cp":
    src, dst = [side(arg) for arg in args[1:] if arg != "-q"]
    if src.endswith("/."):
        shutil.copytree(src[:-2], dst, dirs_exist_ok=True)
    else:
        shutil.copy(src, dst)
    sys.exit(0)
sys.exit(f"fake docker: unsupported {args}")
'''


@pytest.fixture
def committed_database():
    """A throwaway database on the disposable server, committed so a subprocess sees it."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    parsed = urlsplit(os.environ["DATABASE_URL"])
    name = "prompt_change_" + uuid.uuid4().hex[:12]
    admin = create_engine(urlunsplit((parsed.scheme, parsed.netloc, "/postgres", "", "")), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
    url = urlunsplit((parsed.scheme, parsed.netloc, "/" + name, parsed.query, ""))
    engine = create_engine(url)
    try:
        models.Base.metadata.create_all(engine)
        with Session(engine) as db:
            _seed(db)
            db.commit()
        yield url, engine
    finally:
        engine.dispose()
        with admin.connect() as connection:
            connection.exec_driver_sql(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        admin.dispose()


def test_host_wrapper_runs_in_the_container_and_brings_the_backup_home(tmp_path, committed_database):
    from sqlalchemy.orm import Session

    url, engine = committed_database
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    docker = bin_dir / "docker"
    docker.write_text(FAKE_DOCKER)
    docker.chmod(0o755)
    (tmp_path / "container" / "tmp").mkdir(parents=True)
    host_backups = tmp_path / "host-backups"
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "DATABASE_URL": url,
        "FAKE_CONTAINER_ROOT": str(tmp_path / "container"),
        "FAKE_APP_DIR": str(ROOT),
        "PROMPT_CHANGE_BACKUP_DIR": str(host_backups),
    }
    wrapper = str(ROOT / "scripts" / "prompt-change.sh")

    def run(*args):
        return subprocess.run([wrapper, "counselorbot_test_backend", *args], env=env,
                              capture_output=True, text=True, timeout=120)

    with Session(engine) as db:
        original = _live(db)

    dry = run(str(PLAN_PATH))
    assert dry.returncode == 0, dry.stderr
    assert pc.TO_CHANGE in dry.stdout and not host_backups.exists()

    applied = run(str(PLAN_PATH), "--apply")
    assert applied.returncode == 0, applied.stderr
    (backup_path,) = host_backups.iterdir()
    assert f"scripts/prompt-change.sh counselorbot_test_backend --revert {backup_path}" in applied.stdout
    with Session(engine) as db:
        assert _live(db) != original

    assert run("--revert", str(backup_path)).returncode == 0
    reverted = run("--revert", str(backup_path), "--apply")
    assert reverted.returncode == 0, reverted.stderr
    with Session(engine) as db:
        assert _live(db) == original
    assert list((tmp_path / "container" / "tmp").iterdir()) == []
