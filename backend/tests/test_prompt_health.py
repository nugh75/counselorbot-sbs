"""Static prompt health check (#760): registry vs database, reviewed baseline, warnings on save.

Uses its own Postgres database (`counselorbot_test_prompt_health`), recreated
at import with the factory texts only, so the baseline does not depend on
what other suites leave in `counselorbot_test`. No model is called.

    python -m pytest backend/tests/test_prompt_health.py
"""
import contextlib
import os

os.environ.setdefault("COUNSELOR_TRANSLATE_DISABLED", "1")
os.environ.setdefault("ADMIN_SYNC_DISABLED", "1")

from urllib.parse import urlsplit, urlunsplit

import psycopg2
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from starlette.testclient import TestClient

from backend import auth, chat_logic, database, models, prompt_health, prompt_revisions
from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
from backend.prompt_registry import is_prompt_config_key

TEST_DB_NAME = "counselorbot_test_prompt_health"
_base = urlsplit(os.environ["DATABASE_URL"])
_test_url = urlunsplit((_base.scheme, _base.netloc, f"/{TEST_DB_NAME}", _base.query, _base.fragment))
_admin_url = urlunsplit((_base.scheme, _base.netloc, "/postgres", _base.query, _base.fragment))

INSTRUMENTS = (
    "QSA", "QSAr", "ZTPI", "SAVICKAS", "QPCS", "QPCC", "QAP", "IDEA",
    "EVENTO_STUDIO", "EVENTO_PROFESSIONALE", "FUTURO", "OBIETTIVO_STUDIO", "OBIETTIVO_DOCENZA",
)

# Findings on the factory texts of today's main, reviewed in PR #760. The list
# can only shrink: fix the prompt, then remove its line.
KNOWN_BASELINE: set = set()


def test_code_prompt_card_and_cached_findings_have_real_repository_references():
    db = _Session()
    try:
        card = prompt_health.prompt_card(db, "code:turn_contract")
        assert card["consumer"] == "backend.prompt_contract:turn_contract"
        assert card["editable"] is False
        finding = {"id": "source-test", "prompts": ["code:turn_contract", "code:request", "guided_step:sl-social"],
                   "sentences": []}
        # Read-time enrichment also covers runs stored before source metadata existed.
        sources = prompt_health.with_acks([finding], {})[0]["sources"]
        assert sources[0]["consumer"] == "backend.prompt_contract:turn_contract"
        assert sources[1]["consumer"] is None and sources[1]["factory_source"] is None
        assert sources[2]["factory_source"].startswith("prompt_config.")
    finally:
        db.close()


def test_cached_findings_gain_per_sentence_locations_without_changing_ids_or_acks():
    finding = {"id": "cached-reference", "prompts": ["code:request"], "sentences": [
        {"prompt": "code:request", "text": "Do not write internal working notes addressed to yourself, such as a plan, a checklist or phrases that"},
        {"prompt": "code:request", "text": "In EVERY visible reply, weave in one short, natural orientation sentence: what we are exploring now, why it matters to this step, and what comes next."},
    ]}
    note = {"note": "Existing decision"}
    cached = prompt_health.with_acks([finding], {finding["id"]: note})[0]
    assert cached["id"] == finding["id"] and cached["ack"] == note
    assert cached["sentences"][0]["code_location"]["matches"][0]["file"] == "backend/chat_logic.py"
    assert cached["sentences"][1]["code_location"]["matches"][0]["file"] == "backend/prompts/guided_choice_directive.md"
    assert all("code_location" not in sentence for sentence in finding["sentences"])


def _recreate_database():
    conn = psycopg2.connect(_admin_url)
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)')
            cur.execute(f'CREATE DATABASE "{TEST_DB_NAME}"')
    finally:
        conn.close()


_recreate_database()
_engine = create_engine(_test_url)
_Session = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
database.Base.metadata.create_all(bind=_engine)


def _seed_factory():
    db = _Session()
    try:
        for definition in ALL_CONFIG_TEXT_DEFINITIONS:
            db.add(models.Config(key=definition["key"], value=definition.get("default") or "",
                                 description=definition.get("description")))
        db.commit()
        for instrument in INSTRUMENTS:
            chat_logic._ensure_questionnaire_guided_steps(db, instrument)
    finally:
        db.close()


_seed_factory()


class _Edit:
    """Change a prompt for one test and put the factory text back afterwards."""

    def __init__(self, db, scope, key, value, *, admin=False):
        self.db, self.scope, self.key, self.value, self.admin = db, scope, key, value, admin

    def _row(self):
        if self.scope == "config":
            return self.db.query(models.Config).filter(models.Config.key == self.key).first()
        return self.db.query(models.GuidedStep).filter(models.GuidedStep.id == self.key).first()

    def __enter__(self):
        row = self._row()
        if row is None:
            row = models.Config(key=self.key, value="")
            self.db.add(row)
            self.created = True
        else:
            self.created = False
        field = "value" if self.scope == "config" else "prompt"
        self.before = getattr(row, field)
        setattr(row, field, self.value)
        if self.admin:
            prompt_revisions.record(self.db, self.scope, self.key, self.value, prompt_revisions.ORIGIN_ADMIN, author="admin")
        self.db.commit()
        return self

    def __exit__(self, *exc):
        self.db.rollback()
        row = self._row()
        if self.created:
            self.db.delete(row)
        else:
            setattr(row, "value" if self.scope == "config" else "prompt", self.before)
        self.db.query(models.PromptRevision).filter(models.PromptRevision.target_key == self.key).delete()
        self.db.commit()


def _codes(findings):
    return {(f["code"], tuple(f["prompts"])) for f in findings}


def test_factory_database_has_only_registered_prompts():
    db = _Session()
    try:
        texts = prompt_health.active_texts(db)
        assert any(pid.startswith("guided_step:") for pid in texts)
        keys = [row.key for row in db.query(models.Config).all() if is_prompt_config_key(row.key)]
        assert keys and all(f"config:{k}" in texts for k in keys)
        assert prompt_health._registration_findings(texts) == []
    finally:
        db.close()


def test_baseline_of_factory_texts_matches_the_reviewed_list():
    db = _Session()
    try:
        findings = prompt_health.compute_findings(db)
    finally:
        db.close()
    assert _codes(findings) == KNOWN_BASELINE, sorted(_codes(findings))
    for conflict in (f for f in findings if f["code"] == "rule_conflict"):
        assert len(conflict["sentences"]) == 2 and all(s["text"] for s in conflict["sentences"])
        assert conflict["surfaces"], "a conflict names the turns where it happens"


def test_run_is_stored_by_text_hash_and_reused():
    db = _Session()
    try:
        first, _ = prompt_health.run_check(db, trigger="manual")
        again, previous = prompt_health.run_check(db, trigger="manual")
        assert again.id == first.id and previous.id == first.id
        assert first.counts["total"] == len(first.findings)
        with _Edit(db, "config", "prompt_custom_unregistered", "Say hello."):
            changed, previous = prompt_health.run_check(db, trigger="save")
            assert changed.id != first.id and changed.texts_hash != first.texts_hash
            fresh = prompt_health.new_findings(changed, previous, "config:prompt_custom_unregistered")
            assert _codes(fresh) == {("unregistered_prompt", ("config:prompt_custom_unregistered",))}
    finally:
        db.close()


def test_dynamic_keys_are_registered_by_family():
    db = _Session()
    try:
        with _Edit(db, "config", "rag_chat_context_custom", "Context of a custom collection."), \
                _Edit(db, "config", "prompt_meta_QSA_sl-social__level_compact", "Short theory."), \
                _Edit(db, "config", "prompt_components_QSA_intro", "{}"):
            assert prompt_health._registration_findings(prompt_health.active_texts(db)) == []
    finally:
        db.close()


def test_prompts_that_never_arrive():
    db = _Session()
    try:
        with _Edit(db, "guided_step", "sl-social", ""):
            assert ("step_without_prompt", ("guided_step:sl-social",)) in _codes(prompt_health.check_prompt(db, "guided_step:sl-social"))
        with _Edit(db, "config", "directive_affirmative", ""):
            assert ("empty_prompt", ("config:directive_affirmative",)) in _codes(prompt_health.check_prompt(db, "config:directive_affirmative"))
        # Different from the factory and not marked as customised by an admin.
        with _Edit(db, "config", "prompt_meta_QSA", "Old theory text."):
            assert ("unmarked_difference", ("config:prompt_meta_QSA",)) in _codes(prompt_health.check_prompt(db, "config:prompt_meta_QSA"))
        # Customised by an admin: no drift warning, but the declared rules can no longer be verified.
        with _Edit(db, "config", "prompt_qpcc_summary", "Write a short summary.", admin=True):
            codes = _codes(prompt_health.check_prompt(db, "config:prompt_qpcc_summary"))
            assert ("rules_unverified", ("config:prompt_qpcc_summary",)) in codes
            assert not any(code == "unmarked_difference" for code, _ in codes)
    finally:
        db.close()


def test_wrong_references_in_a_customised_text():
    db = _Session()
    try:
        text = "Read C1 and C9 together, greet {student_name} and go back to sl-nonexistent."
        with _Edit(db, "guided_step", "sl-elaboration", text, admin=True):
            findings = prompt_health.check_prompt(db, "guided_step:sl-elaboration")
            by_code = {f["code"]: f for f in findings}
            assert by_code["unknown_placeholder"]["params"]["names"] == ["student_name"]
            assert by_code["unknown_factor"]["params"]["codes"] == ["C9"]
            assert by_code["unknown_step"]["params"]["steps"] == ["sl-nonexistent"]
    finally:
        db.close()


def test_conflict_shows_both_sentences_side_by_side():
    db = _Session()
    try:
        text = "Read C1 with the student. Close by asking exactly THREE open questions about study habits."
        with _Edit(db, "guided_step", "sl-elaboration", text, admin=True):
            findings = prompt_health.check_prompt(db, "guided_step:sl-elaboration")
        conflict = next(f for f in findings if f["code"] == "rule_conflict")
        assert conflict["params"]["field"] == "questions"
        sentences = {s["prompt"]: s["text"] for s in conflict["sentences"]}
        assert sentences["guided_step:sl-elaboration"] == "exactly THREE open questions"
        assert "code:turn_contract" in sentences
        assert any("sl-elaboration" in surface for surface in conflict["surfaces"])
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _restore_shared_app():
    """Leave the shared app as found: other suites install their overrides at import."""
    import backend.main as main_module
    from backend.routes import prompt_health as routes
    overrides = dict(main_module.app.dependency_overrides)
    hooks = (routes._rerun_after_save, routes._session_factory)
    yield
    main_module.app.dependency_overrides.clear()
    main_module.app.dependency_overrides.update(overrides)
    routes._rerun_after_save, routes._session_factory = hooks


def _client():
    import backend.main as main_module
    from backend.routes import prompt_health as routes

    def _override_get_db():
        db = _Session()
        try:
            yield db
        finally:
            db.close()

    def _fake_admin():
        return {"email": "admin@example.test", "username": "admin", "name": "Admin", "groups": ["admins"],
                "is_admin": True, "is_researcher": True, "authenticated": True}

    def _rerun():
        db = _Session()
        try:
            prompt_health.run_check(db, trigger="save")
        finally:
            db.close()

    routes._rerun_after_save = _rerun
    main_module.app.dependency_overrides[database.get_db] = _override_get_db
    main_module.app.dependency_overrides[auth.get_current_active_admin] = _fake_admin
    return TestClient(main_module.app)


def test_admin_api_lists_findings_and_never_blocks_a_save():
    client = _client()
    response = client.post("/admin/prompt-health/run")
    assert response.status_code == 200, response.text
    run = response.json()["run"]
    assert run["counts"]["total"] == len(run["findings"]) and run["current"] is True
    assert client.get("/admin/prompt-health").json()["run"]["id"] == run["id"]

    db = _Session()
    original = db.query(models.Config).filter(models.Config.key == "prompt_meta_QSA").first().value
    db.close()
    try:
        # Saving a prompt with a problem is accepted: the check only warns.
        saved = client.post("/admin/config", json={"key": "prompt_meta_QSA", "value": "Greet {student_name}.", "description": ""})
        assert saved.status_code == 200, saved.text
        assert client.get("/admin/prompt-health").json()["run"]["current"] is False
        checked = client.post("/admin/prompt-health/check-prompt", json={"prompt_id": "config:prompt_meta_QSA"})
        assert checked.status_code == 200, checked.text
        assert "unknown_placeholder" in {f["code"] for f in checked.json()["new"]}
        # The background run refreshed the stored result for the saved text.
        assert client.get("/admin/prompt-health").json()["run"]["current"] is True
        assert client.post("/admin/prompt-health/check-prompt", json={"prompt_id": "nope"}).status_code == 422
    finally:
        client.post("/admin/config", json={"key": "prompt_meta_QSA", "value": original, "description": ""})
        db = _Session()
        db.query(models.PromptRevision).filter(models.PromptRevision.target_key == "prompt_meta_QSA").delete()
        db.commit()
        db.close()



# --- Phase 2 (#761): positions, draft evaluation, acknowledgements, restore -------

def test_findings_carry_the_exact_position_of_each_sentence():
    db = _Session()
    try:
        text = "Read C1 with the student. Close by asking exactly THREE open questions about study habits."
        with _Edit(db, "guided_step", "sl-elaboration", text, admin=True):
            findings = prompt_health.check_prompt(db, "guided_step:sl-elaboration")
    finally:
        db.close()
    conflict = next(f for f in findings if f["code"] == "rule_conflict")
    own = next(s for s in conflict["sentences"] if s["prompt"] == "guided_step:sl-elaboration")
    assert text[own["start"]:own["end"]] == "exactly THREE open questions"
    contract = next(s for s in conflict["sentences"] if s["prompt"] == "code:turn_contract")
    assert contract["start"] is None, "code prompts have no editable text"
    assert conflict["editable"] == ["guided_step:sl-elaboration"]


def test_token_findings_point_at_the_wrong_tokens():
    db = _Session()
    try:
        text = "Read C1 and C9 together, greet {student_name}."
        with _Edit(db, "guided_step", "sl-elaboration", text, admin=True):
            by_code = {f["code"]: f for f in prompt_health.check_prompt(db, "guided_step:sl-elaboration")}
    finally:
        db.close()
    factor = by_code["unknown_factor"]["sentences"][0]
    assert text[factor["start"]:factor["end"]] == "C9"
    placeholder = by_code["unknown_placeholder"]["sentences"][0]
    assert text[placeholder["start"]:placeholder["end"]] == "{student_name}"


def test_draft_is_evaluated_without_saving_and_highlights_follow_the_draft():
    db = _Session()
    original = db.query(models.GuidedStep).filter(models.GuidedStep.id == "sl-elaboration").first().prompt
    revisions = db.query(models.PromptRevision).count()
    try:
        draft = "Read C1 with the student.\nClose by asking exactly THREE open questions."
        result = prompt_health.evaluate(db, drafts={"guided_step:sl-elaboration": draft},
                                        surface="QSA · sl-elaboration · entry")
        conflict = next(f for f in result["findings"] if f["code"] == "rule_conflict")
        own = next(s for s in conflict["sentences"] if s["prompt"] == "guided_step:sl-elaboration")
        assert draft[own["start"]:own["end"]] == "exactly THREE open questions"
        assert "exactly THREE open questions" in result["assembled"], "the turn is assembled with the draft"
        # A draft is never an unmarked difference: saving it makes it the admin's text.
        assert not any(f["code"] == "unmarked_difference" for f in result["findings"])
        # The factory text of the same prompt has no conflict on that turn.
        clean = prompt_health.evaluate(db, prompt_ids=["guided_step:sl-elaboration"], surface="QSA · sl-elaboration · entry")
        assert not any(f["code"] == "rule_conflict" for f in clean["findings"])
    finally:
        db.close()
    db = _Session()
    try:
        assert db.query(models.GuidedStep).filter(models.GuidedStep.id == "sl-elaboration").first().prompt == original
        assert db.query(models.PromptRevision).count() == revisions, "evaluation never writes"
    finally:
        db.close()


def test_turn_map_lists_steps_with_their_prompts_and_turns():
    db = _Session()
    try:
        paths = prompt_health.turn_map(db)
    finally:
        db.close()
    qsa = next(p for p in paths if p["instrument"] == "QSA")
    step = next(s for s in qsa["steps"] if s["id"] == "sl-elaboration")
    assert "guided_step:sl-elaboration" in step["prompts"]
    assert step["surfaces"] == ["QSA · sl-elaboration · entry", "QSA · sl-elaboration · follow_up",
                                "QSA · sl-elaboration · advice"]


@contextlib.contextmanager
def _synthetic_finding():
    """The factory texts have no findings left: an unregistered prompt gives the API tests one."""
    db = _Session()
    try:
        with _Edit(db, "config", "prompt_custom_unregistered", "Say hello."):
            yield
    finally:
        db.close()


def test_admin_api_compare_actions():
    with _synthetic_finding():
        _compare_actions()


def _compare_actions():
    client = _client()
    run = client.post("/admin/prompt-health/run").json()["run"]
    finding = run["findings"][0]
    total = run["counts"]["total"]

    # Mark as intended: excluded from the counter, note kept, can be undone.
    acked = client.post("/admin/prompt-health/acks", json={"finding_id": finding["id"], "note": "Voluto: il contratto prevale."})
    assert acked.status_code == 200, acked.text
    latest = client.get("/admin/prompt-health").json()["run"]
    assert latest["counts"]["total"] == total - 1 and latest["counts"]["acknowledged"] == 1
    marked = next(f for f in latest["findings"] if f["id"] == finding["id"])
    assert marked["ack"]["note"] == "Voluto: il contratto prevale."
    assert client.delete(f"/admin/prompt-health/acks/{finding['id']}").status_code == 200
    assert client.get("/admin/prompt-health").json()["run"]["counts"]["total"] == total

    # Prompt card: text, factory text, ownership status, findings, turns where it arrives.
    card = client.get("/admin/prompt-health/prompt", params={"id": "guided_step:savickas-intro"}).json()
    assert card["text"] == card["factory"] and card["differs_from_factory"] is False
    assert card["status"] == prompt_health.STATUS_FACTORY
    assert card["findings"] == []  # problem #2 fixed: the intro no longer states a wrong step count
    assert card["surfaces"] and card["editable"] is True

    # Draft evaluation, save (warn only) and restore of the factory text.
    draft = "Greet {student_name}."
    evaluated = client.post("/admin/prompt-health/evaluate", json={"drafts": {"config:prompt_meta_QSA": draft}})
    assert evaluated.status_code == 200, evaluated.text
    assert "unknown_placeholder" in {f["code"] for f in evaluated.json()["findings"]}
    saved = client.post("/admin/prompt-health/save", json={"prompt_id": "config:prompt_meta_QSA", "text": draft})
    assert saved.status_code == 200, saved.text
    assert "unknown_placeholder" in {f["code"] for f in saved.json()["findings"]}
    saved_card = client.get("/admin/prompt-health/prompt", params={"id": "config:prompt_meta_QSA"}).json()
    assert saved_card["text"] == draft and saved_card["status"] == prompt_health.STATUS_CUSTOMISED
    restored = client.post("/admin/prompt-health/restore-factory", json={"prompt_id": "config:prompt_meta_QSA"})
    assert restored.status_code == 200, restored.text
    card = client.get("/admin/prompt-health/prompt", params={"id": "config:prompt_meta_QSA"}).json()
    assert card["text"] == card["factory"] and card["customised"] is False
    assert card["status"] == prompt_health.STATUS_FACTORY
    assert client.post("/admin/prompt-health/save", json={"prompt_id": "code:turn_contract", "text": "x"}).status_code == 422
    map_payload = client.get("/admin/prompt-health/map").json()
    assert map_payload["paths"]
    assert map_payload["prompt_statuses"]["config:prompt_meta_QSA"] == prompt_health.STATUS_FACTORY
    db = _Session()
    db.query(models.PromptRevision).filter(models.PromptRevision.target_key == "prompt_meta_QSA").delete()
    db.commit()
    db.close()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


# --- Problem history: unique numbers, never reused --------------------------------

def _synthetic(ident, severity="medium"):
    return {"id": ident, "code": "rule_conflict", "severity": severity, "prompts": ["guided_step:fixture"],
            "surfaces": [], "sentences": [{"prompt": "guided_step:fixture", "text": f"Synthetic {ident}."}], "params": {}}


def test_problem_history_numbers_each_problem_once_and_tracks_resolution():
    db = _Session()
    try:
        db.query(models.PromptHealthProblem).delete()
        db.commit()
        first = prompt_health.track_problems(db, [_synthetic("hist-a"), _synthetic("hist-b")], "static")
        assert sorted(first.values()) == [first["hist-a"], first["hist-a"] + 1]
        llm = prompt_health.track_problems(db, [_synthetic("hist-llm", "high")], "llm")
        # A complete static result without hist-b resolves it and leaves the other source alone.
        again = prompt_health.track_problems(db, [_synthetic("hist-a", "high")], "static")
        assert again == {"hist-a": first["hist-a"]}
        rows = {row["id"]: row for row in prompt_health.problem_history(db, {})}
        assert rows["hist-b"]["status"] == "resolved" and rows["hist-b"]["resolved_at"]
        assert rows["hist-a"]["status"] == "open" and rows["hist-a"]["severity"] == "high"
        assert rows["hist-llm"]["status"] == "open" and rows["hist-llm"]["number"] == llm["hist-llm"]
        # A problem that comes back reopens with its own number; numbers are never reused.
        back = prompt_health.track_problems(db, [_synthetic("hist-a"), _synthetic("hist-b"), _synthetic("hist-c")], "static")
        assert back["hist-b"] == first["hist-b"] and back["hist-c"] > llm["hist-llm"]
        history = prompt_health.problem_history(db, {})
        assert [row["number"] for row in history] == sorted((row["number"] for row in history), reverse=True)
        assert {row["id"]: row["status"] for row in history}["hist-b"] == "open"
        assert history[0]["sentences"][0]["text"] == "Synthetic hist-c."
        assert prompt_health.problem_numbers(db, ["hist-a", "unknown"]) == {"hist-a": first["hist-a"]}
    finally:
        db.query(models.PromptHealthProblem).delete()
        db.commit()
        db.close()


def test_admin_api_numbers_findings_and_lists_the_history():
    with _synthetic_finding():
        _numbers_and_history()


def _numbers_and_history():
    client = _client()
    client.post("/admin/prompt-health/run")
    run = client.get("/admin/prompt-health").json()["run"]
    numbers = [finding["number"] for finding in run["findings"]]
    assert numbers and all(isinstance(number, int) for number in numbers) and len(set(numbers)) == len(numbers)
    assert client.get("/admin/prompt-health").json()["run"]["findings"][0]["number"] == numbers[0]
    history = client.get("/admin/prompt-health/problems").json()["problems"]
    listed = {row["number"]: row for row in history}
    assert all(listed[number]["status"] == "open" and listed[number]["source"] == "static" for number in numbers)


# --- Retired Objective steps (#1 in production) ------------------------------------

def test_retired_factory_steps_are_not_part_of_the_checked_path():
    """obbdocenza-patto/smart/sfida stay in old databases but the path hides them while
    they keep factory text: the step count, the turns and the map follow the real path."""
    retired = {"patto": 0, "smart": 3, "sfida": 4}
    db = _Session()
    try:
        for suffix, order in retired.items():
            step_id = f"obbdocenza-{suffix}"
            db.add(models.GuidedStep(id=step_id, questionnaire_type="OBIETTIVO_DOCENZA", sort_order=order,
                                     label=suffix, prompt=f"Previous factory text of {suffix}.",
                                     system_prompt_mode="obiettivo-interview", color_theme="blue"))
            db.flush()
            prompt_revisions.record(db, "guided_step", step_id, f"Previous factory text of {suffix}.",
                                    prompt_revisions.ORIGIN_SEED)
        db.commit()
        intro = ("number_mismatch", ("guided_step:obbdocenza-intro",))
        assert intro not in _codes(prompt_health.compute_findings(db))
        mapped = {step["id"] for path in prompt_health.turn_map(db) for step in path["steps"]}
        turns = {payload.get("phase") for _, payload in prompt_health._all_turns(db)}
        assert not {f"obbdocenza-{suffix}" for suffix in retired} & (mapped | turns)

        # An administrator's step stays in the path, so it counts again.
        prompt_revisions.record(db, "guided_step", "obbdocenza-smart", "Previous factory text of smart.",
                                prompt_revisions.ORIGIN_ADMIN, author="admin")
        db.commit()
        assert intro in _codes(prompt_health.compute_findings(db))
        assert "obbdocenza-smart" in {step["id"] for path in prompt_health.turn_map(db) for step in path["steps"]}
    finally:
        db.rollback()
        ids = [f"obbdocenza-{suffix}" for suffix in retired]
        db.query(models.PromptRevision).filter(models.PromptRevision.target_key.in_(ids)).delete(synchronize_session=False)
        db.query(models.GuidedStep).filter(models.GuidedStep.id.in_(ids)).delete(synchronize_session=False)
        db.commit()
        db.close()


def test_second_level_hypothesis_does_not_require_a_combination_in_single_factor_steps():
    """Problem #4: [SECOND-LEVEL METHOD] asked for a combination where [FACTOR INTERPLAY] forbids one."""
    from backend.prompt_config import SECOND_LEVEL_METHOD_TEXT
    assert "emerges from the combination of these factors" not in SECOND_LEVEL_METHOD_TEXT
    assert "from their combination only when the step has two or more factors" in SECOND_LEVEL_METHOD_TEXT
    assert "in a single-factor step" in SECOND_LEVEL_METHOD_TEXT and "without inventing relationships" in SECOND_LEVEL_METHOD_TEXT


def test_savickas_intro_names_its_questions_and_synthesis_in_english():
    """Problem #2: "in five steps" against six numbered steps plus the agreement."""
    from backend.prompt_config import _SAVICKAS_INTRO_FLOW, DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTRO, SAVICKAS_INTRO_STEP_PROMPT
    for text in (DEFAULT_SYSTEM_PROMPT_SAVICKAS_INTRO, SAVICKAS_INTRO_STEP_PROMPT):
        assert "in five steps" not in text
        assert "five questions, followed by a closing synthesis and action plan" in text
    for italian in ("non è", "senza giudizio", "risposte giuste", "ti faccio domande"):
        assert italian not in _SAVICKAS_INTRO_FLOW


def test_intro_invitation_never_adds_a_second_question():
    """Problem #3: "at most ONE question" vs an invitation to start that could become a second one."""
    from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS
    intro = {item["key"]: item["default"] for item in ALL_CONFIG_TEXT_DEFINITIONS}["prompt_intro"]
    assert "phrased as a statement and not as a question" in intro
    assert "the invitation must not add another" in intro


def test_qsa_second_level_steps_remove_the_ambiguities_found_by_the_model():
    """Problems #5-#9 (Nov 2026): verify-together is not a question, factor directions are explicit,
    the closing habit question is neither advice nor a temporal-situational question."""
    from backend.prompt_config import _text
    from backend.prompt_contract import _facilitation_contract
    assert "without adding a question for it" in _text("qsa_step_sl_elaboration")
    selfcontrol = _text("qsa_step_sl_selfcontrol")
    assert "C2 is read directly (a high score is a strength)" in selfcontrol
    assert "Respect the inverted direction of C3 and C6 (a high score is a growth area)" in selfcontrol
    assert "a reflective one and not a request for advice" in _text("qsa_step_sl_emotions")
    assert "is a question about habits, not a temporal-situational one" in _facilitation_contract("area")
