"""The guard reports facts about a finished turn, or it reports nothing."""
import json

import pytest

from backend import thread_guard


def _raw(*, on_thread=True, question_fit=True, advice=True, interpretation_open=True,
         on_thread_note=None, question_note=None, advice_note=None, interpretation_note=None) -> str:
    return json.dumps({
        "on_thread": {"ok": on_thread, "note": on_thread_note},
        "question_fit": {"ok": question_fit, "note": question_note},
        "advice_grounded": {"ok": advice, "note": advice_note},
        "interpretation_open": {"ok": interpretation_open, "note": interpretation_note},
    })


def test_a_healthy_turn_says_nothing():
    verdict = thread_guard.parse(_raw())
    assert thread_guard.render(thread_guard.notes(verdict)) == ""


def test_two_failing_checks_are_both_reported():
    verdict = thread_guard.parse(_raw(
        question_fit=False, question_note="Asked about exam anxiety; this step is about planning time.",
        advice=False, advice_note="The strategy does not follow from anything the student said.",
    ))
    block = thread_guard.render(thread_guard.notes(verdict))
    assert "planning time" in block and "does not follow" in block


def test_only_the_two_most_severe_survive():
    verdict = thread_guard.parse(_raw(
        on_thread=False, on_thread_note="Left the subject the student raised.",
        question_fit=False, question_note="Question belongs to another step.",
        advice=False, advice_note="Advice ungrounded.",
    ))
    lines = thread_guard.notes(verdict)
    assert lines == ["Advice ungrounded.", "Left the subject the student raised."]


def test_interpretation_open_severity():
    verdict = thread_guard.parse(_raw(
        on_thread=False, on_thread_note="Left the subject.",
        question_fit=False, question_note="Misplaced question.",
        advice=False, advice_note="Advice ungrounded.",
        interpretation_open=False, interpretation_note="Forced an interpretation on the student.",
    ))
    lines = thread_guard.notes(verdict)
    # Most severe two: advice_grounded and interpretation_open
    assert lines == ["Advice ungrounded.", "Forced an interpretation on the student."]


def test_the_model_judges_named_questions_and_never_a_general_one():
    # Una prima versione chiedeva al modello un booleano — "la domanda aperta e'
    # stata sviluppata?" — e su due giudici diversi rispondeva "no" quasi sempre,
    # qualunque cosa contenesse il turno: misurava il suo pregiudizio, non la
    # conversazione, e fu tolta. Torna in una forma diversa: non un giudizio in
    # astratto ma gli indici di domande che ha davanti elencate, con l'ordine di
    # lasciare la lista vuota nel dubbio, e non inietta un rimprovero ma chiude
    # una riga del registro.
    assert '"answered": []' in thread_guard.SYSTEM_PROMPT
    assert "whenever you are unsure" in thread_guard.SYSTEM_PROMPT
    assert thread_guard.Verdict.model_fields["answered"].default == []


def test_the_block_stays_within_its_budget():
    verdict = thread_guard.parse(_raw(
        on_thread=False, on_thread_note="x" * 400,
        question_fit=False, question_note="y" * 400,
        advice=False, advice_note="z" * 400,
    ))
    assert len(thread_guard.render(thread_guard.notes(verdict))) <= thread_guard.MAX_BLOCK_CHARS


def test_a_long_note_is_trimmed_at_a_word_boundary_not_dropped():
    sentence = "The counselor proposed a reading that nobody asked about and that "
    verdict = thread_guard.parse(_raw(advice=False, advice_note=sentence + "w" * 200))
    note = thread_guard.notes(verdict)[0]
    assert len(note) <= thread_guard.MAX_NOTE_CHARS
    assert note.startswith("The counselor proposed a reading")
    assert not note.endswith("w" * 10)


def test_only_the_first_sentence_of_a_rambling_note_is_kept():
    verdict = thread_guard.parse(_raw(
        on_thread=False,
        on_thread_note="The reply changed subject. I would suggest going back to the previous topic.",
    ))
    assert thread_guard.notes(verdict) == ["The reply changed subject."]


@pytest.mark.parametrize("note", [
    "Chiedi allo studente il suo metodo di studio.",
    "Riprendi la domanda rimasta aperta prima di procedere.",
    "Il counselor dovrebbe porre una domanda riflessiva.",
    "Pregunta al estudiante por su método de estudio.",
    "Demande à l'étudiant quelle est sa méthode.",
    "Der Counselor sollte eine Frage stellen.",
    "Fråga studenten om metoden.",
])
def test_an_order_is_refused_in_every_language(note):
    # The verdict is data. The notes come back in the conversation's language, so a
    # filter that only knows English lets an order through into the next prompt.
    verdict = thread_guard.parse(_raw(question_fit=False, question_note=note))
    assert thread_guard.notes(verdict) == []


def test_a_factual_note_in_italian_survives():
    verdict = thread_guard.parse(_raw(
        on_thread=False, on_thread_note="Il counselor ha lasciato il tema che lo studente aveva aperto."))
    assert thread_guard.notes(verdict) == [
        "Il counselor ha lasciato il tema che lo studente aveva aperto."]


def test_the_prompt_says_the_mandate_is_a_frame_not_a_checklist():
    # A judged turn answered the student's request for readings and was marked off
    # mandate for not asking the step's three reflective questions: the guard was
    # punishing the counselor for following the student.
    assert "not a checklist" in thread_guard.SYSTEM_PROMPT
    assert "explicitly asked" in thread_guard.SYSTEM_PROMPT


def test_an_imperative_note_is_refused():
    # The verdict is data. A note written as an order is not usable as data.
    verdict = thread_guard.parse(_raw(
        question_fit=False, question_note="Ask the student about their study method instead."))
    assert thread_guard.notes(verdict) == []


@pytest.mark.parametrize("raw", [
    "not json at all",
    "{}",
    json.dumps({"on_thread": {"ok": True}}),
    json.dumps({"on_thread": {"ok": "maybe"}, "question_fit": {"ok": True},
                "advice_grounded": {"ok": True}}),
])
def test_unusable_output_parses_to_nothing(raw):
    assert thread_guard.parse(raw) is None


def test_a_fenced_reply_is_still_read():
    verdict = thread_guard.parse("Here it is:\n```json\n"
                                 + _raw(on_thread=False, on_thread_note="Left the subject.")
                                 + "\n```\n")
    assert verdict is not None and verdict.on_thread.ok is False


def test_notes_of_nothing_render_nothing():
    assert thread_guard.render([]) == ""
    assert thread_guard.notes(None) == []


# --- storage and staleness ---
from backend import database, models, recommendation_blocks, recommendation_service  # noqa: E402
from backend.tests.artifact_database import artifact_session  # noqa: E402

SESSION = "guard-fixture"
STUDENT = "alice"


@pytest.fixture
def db():
    with artifact_session() as session:
        yield session


def _turn(db, *, student="mi distraggo", counselor="Capito."):
    db.add(models.Log(
        session_id=SESSION, username=STUDENT, action="chat_message", phase="cognitive",
        questionnaire_type="QSA",
        details={"user_input": student, "effective_user_input": student,
                 "bot_response": counselor},
    ))
    db.flush()
    return thread_guard.turn_hash(student, counselor)


def test_a_verdict_about_the_last_turn_is_pending(db):
    turn = _turn(db)
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=turn,
                       verdict=thread_guard.parse(_raw(on_thread=False,
                                                       on_thread_note="Left the subject.")))
    assert thread_guard.pending(db, session_id=SESSION) == ["Left the subject."]


def test_a_verdict_about_an_older_turn_is_not_injected(db):
    stale = _turn(db, student="prima", counselor="risposta")
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=stale,
                       verdict=thread_guard.parse(_raw(on_thread=False,
                                                       on_thread_note="Left the subject.")))
    _turn(db, student="poi", counselor="altra risposta")  # the guard has not caught up
    assert thread_guard.pending(db, session_id=SESSION) == []


def test_no_verdict_injects_nothing(db):
    _turn(db)
    assert thread_guard.pending(db, session_id=SESSION) == []


def test_an_unreadable_row_injects_nothing(db):
    turn = _turn(db)
    db.add(models.Log(session_id=SESSION, username=STUDENT, action="thread_guard",
                      details={"turn": turn, "notes": "not a list"}))
    db.flush()
    assert thread_guard.pending(db, session_id=SESSION) == []


def test_the_same_note_is_not_repeated_two_turns_running(db):
    note = "The reply left the subject the student had raised."
    first = _turn(db, student="uno", counselor="a")
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=first,
                       verdict=thread_guard.parse(_raw(on_thread=False, on_thread_note=note)))
    second = _turn(db, student="due", counselor="b")
    kept = thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=second,
                              verdict=thread_guard.parse(_raw(on_thread=False, on_thread_note=note)))
    assert kept == []
    third = _turn(db, student="tre", counselor="c")
    again = thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=third,
                               verdict=thread_guard.parse(_raw(on_thread=False, on_thread_note=note)))
    assert again == [note]  # suppressed once, not forever


# --- input builder ---
def _input(db, **kwargs):
    params = dict(session_id=SESSION, username=STUDENT, questionnaire_type="QSA",
                  step_id="cognitive", step_label="Strategie cognitive",
                  step_prompt="Analizza i fattori cognitivi uno per uno.",
                  language="it", advice_ids=[], candidate_ids=[])
    params.update(kwargs)
    return thread_guard.build_input(db, **params)


def test_the_mandate_names_the_step_without_quoting_its_script(db):
    # Given the step prompt verbatim, the judge ticked its instructions off and
    # condemned a turn that answered what the student had actually asked. The step
    # names the area under discussion; it is not the turn's checklist.
    _turn(db, student="a casa mi distraggo sempre", counselor="Capito. Che cosa ti aiuta?")
    text = _input(db)
    assert "Strategie cognitive" in text
    assert "Analizza i fattori cognitivi" not in text
    assert "mi distraggo sempre" in text
    assert "Che cosa ti aiuta?" in text


def test_the_guard_never_reads_its_own_earlier_notes(db, monkeypatch):
    from backend import session_ledger
    monkeypatch.setattr(session_ledger, "build", lambda *a, **k: {
        "answers": [{"step": "cognitive", "text": "mi distraggo"}],
        "questions": {"open": [], "answered_in_talk": [], "left_behind": []},
        "pending_actions": [], "proposed_action": "", "refused_actions": [],
        "verification_asked": False, "replayed_step": False,
        "guard_notes": ["The reply left the subject the student had raised."],
    })
    _turn(db)
    assert "left the subject" not in _input(db)


def test_the_input_stays_within_its_budget(db):
    for index in range(6):
        _turn(db, student="x" * 3000, counselor="y" * 3000)
    assert len(_input(db, step_prompt="z" * 4000)) <= thread_guard.MAX_INPUT_CHARS


def test_personal_data_does_not_reach_the_judge(db):
    _turn(db, student="scrivimi a mario.rossi@example.com", counselor="Va bene.")
    assert "mario.rossi@example.com" not in _input(db)


def test_for_idea_the_map_takes_the_place_of_the_step_prompt(db):
    from backend import idea_map
    from backend.diagram_render import DiagramEdge, DiagramNode, DiagramSpec
    spec = DiagramSpec(
        type="mindmap", title="Aprire uno studio di counseling",
        nodes=[DiagramNode(id="n0", label="Studio di counseling"),
               DiagramNode(id="n1", label="Trovare i primi clienti")],
        edges=[DiagramEdge(source="n0", target="n1")])
    db.add(models.IdeaMapRevision(session_id=SESSION, username=STUDENT,
                                  spec=spec.model_dump(mode="json")))
    db.flush()
    assert idea_map.current_map(db, STUDENT, SESSION) is not None
    _turn(db)
    text = _input(db, questionnaire_type="IDEA", step_id=None, step_prompt="")
    assert "Aprire uno studio di counseling" in text
    assert "Trovare i primi clienti" in text


def test_the_declared_advice_and_its_candidates_are_shown(db):
    _turn(db)
    text = _input(db, advice_ids=["C1"], candidate_ids=["C1", "A5"])
    assert "C1" in text and "A5" in text


# --- evaluation ---
def _config(db, key, value):
    db.add(models.Config(key=key, value=value))
    db.flush()


def _preset(db, **kwargs):
    fields = dict(name="guard", provider="ollama", model="qwen3.8:latest",
                  disable_thinking=True, is_active=True)
    fields.update(kwargs)
    row = models.ModelPreset(**fields)
    db.add(row)
    db.flush()
    return row


def _refuse(**kwargs):
    raise AssertionError("the model must not be called")


def _evaluate(db, call, **kwargs):
    params = dict(call=call, session_id=SESSION, username=STUDENT, questionnaire_type="QSA",
                  step_id="cognitive", step_label="Strategie cognitive",
                  step_prompt="Analizza i fattori.", language="it",
                  advice_ids=[], candidate_ids=[], turn=_turn(db))
    params.update(kwargs)
    return thread_guard.evaluate(db, **params)


def test_the_guard_is_off_until_it_is_turned_on(db):
    _preset(db)
    assert _evaluate(db, _refuse) == []


def test_without_a_preset_nothing_runs(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    assert _evaluate(db, _refuse) == []


def test_a_preset_pointing_nowhere_is_not_a_preset(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, "9999")
    assert _evaluate(db, _refuse) == []


def test_a_verdict_is_stored_and_returned(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, str(_preset(db).id))
    seen = {}

    def call(**kwargs):
        seen.update(kwargs)
        return _raw(question_fit=False, question_note="The question belonged to another step.")

    assert _evaluate(db, call) == ["The question belonged to another step."]
    assert seen["provider"] == "ollama" and seen["model"] == "qwen3.8:latest"
    assert "Strategie cognitive" in seen["user_message"]
    assert db.query(models.Log).filter(models.Log.action == thread_guard.ACTION).count() == 1


def _called():
    seen = {"n": 0}

    def call(**kwargs):
        seen["n"] += 1
        return _raw()

    return seen, call


def test_scope_defaults_to_every_step(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, str(_preset(db).id))
    seen, call = _called()
    assert thread_guard.scope(db) == {"mode": "always", "instruments": [], "steps": []}
    _evaluate(db, call)
    assert seen["n"] == 1


def test_scope_never_skips_the_call_without_touching_the_preset(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, str(_preset(db).id))
    _config(db, thread_guard.SCOPE_KEY, json.dumps({"mode": "never"}))
    assert _evaluate(db, _refuse) == []
    assert thread_guard.preset(db) is not None


def test_scope_selected_matches_instrument_or_step(db):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, str(_preset(db).id))
    _config(db, thread_guard.SCOPE_KEY, json.dumps({
        "mode": "selected", "instruments": ["ZTPI"], "steps": ["cognitive"],
    }))
    by_step = _called()
    _evaluate(db, by_step[1], questionnaire_type="QSA", step_id="cognitive")
    assert by_step[0]["n"] == 1
    assert _evaluate(db, _refuse, questionnaire_type="QSA", step_id="affective") == []
    by_instrument = _called()
    _evaluate(db, by_instrument[1], questionnaire_type="ztpi", step_id="ztpi-t1")
    assert by_instrument[0]["n"] == 1


def test_scope_is_saved_and_validated(db, monkeypatch):
    monkeypatch.setattr(thread_guard, "is_provider_active", lambda _db, p: p == "ollama")
    saved = thread_guard.save_guard_configuration(
        db, enabled=False, provider="ollama", model="qwen3.8:latest",
        scope={"mode": "selected", "instruments": ["QSA"], "steps": ["cognitive"]},
    )
    assert saved["scope"] == {"mode": "selected", "instruments": ["QSA"], "steps": ["cognitive"]}
    with pytest.raises(ValueError, match="Modalita"):
        thread_guard.save_guard_configuration(
            db, enabled=False, provider="ollama", model="qwen3.8:latest", scope={"mode": "bogus"},
        )
    with pytest.raises(ValueError, match="selected"):
        thread_guard.save_guard_configuration(
            db, enabled=False, provider="ollama", model="qwen3.8:latest",
            scope={"mode": "selected", "instruments": [], "steps": []},
        )
    # Senza `scope` la politica salvata resta quella.
    kept = thread_guard.save_guard_configuration(
        db, enabled=False, provider="ollama", model="qwen3.8:latest",
    )
    assert kept["scope"]["mode"] == "selected"


@pytest.mark.parametrize("failure", [
    lambda **kwargs: (_ for _ in ()).throw(TimeoutError("too slow")),
    lambda **kwargs: (_ for _ in ()).throw(RuntimeError("provider down")),
    lambda **kwargs: "the model felt chatty today",
])
def test_a_failing_judge_leaves_no_trace(db, failure):
    _config(db, thread_guard.ENABLED_KEY, "true")
    _config(db, thread_guard.PRESET_KEY, str(_preset(db).id))
    assert _evaluate(db, failure) == []
    assert db.query(models.Log).filter(models.Log.action == thread_guard.ACTION).count() == 0


# --- injection ---
def _prepared(db, **overrides):
    from backend.ai_service import AIService
    from backend.api_models import ChatRequest
    from backend.chat_preparation import prepare_chat_turn
    from backend.prompt_config import ALL_CONFIG_TEXT_DEFINITIONS

    for definition in ALL_CONFIG_TEXT_DEFINITIONS:
        if not db.query(models.Config).filter_by(key=definition["key"]).first():
            db.add(models.Config(key=definition["key"], value=definition["default"]))
    if not db.query(models.GuidedStep).filter_by(id="cognitive").first():
        db.add(models.GuidedStep(
            id="cognitive", sort_order=1, label="1. Fattori Cognitivi", questionnaire_type="QSA",
            prompt="Analyse the cognitive factors.", system_prompt_mode="factor", color_theme="blue",
        ))
    db.flush()
    ai = AIService(db)
    ai.config.update(active_provider="ollama", model_name="test-local")
    request = ChatRequest(**{
        "message": "", "mode": "factor", "phase": "cognitive", "questionnaire_type": "QSA",
        "use_phase_prompt": True, "language": "it", **overrides,
    })
    return prepare_chat_turn(db, ai, request, SESSION, {"username": STUDENT},
                             include_retrieval=False, create_anonymous_code=False)


NOTE = "The question belonged to another step."


def _verdict_on_the_last_turn(db):
    turn = _turn(db, student="a casa mi distraggo", counselor="Capito.")
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=turn,
                       verdict=thread_guard.parse(_raw(question_fit=False, question_note=NOTE)))


def test_a_free_turn_carries_the_thread_block(db):
    _verdict_on_the_last_turn(db)
    prepared = _prepared(db, use_phase_prompt=False, message="e quindi?")
    assert "[THREAD]" in prepared.system_prompt_final
    assert NOTE in prepared.system_prompt_final
    assert prepared.components["thread_guard"]


def test_at_step_entry_the_notes_travel_inside_the_ledger(db):
    _verdict_on_the_last_turn(db)
    prepared = _prepared(db)
    assert "[SESSION LEDGER]" in prepared.system_prompt_final
    assert NOTE in prepared.components["session_ledger"]
    assert "[THREAD]" not in prepared.system_prompt_final  # said once, not twice


def test_notes_reach_the_ledger_even_when_it_would_be_empty(db):
    turn = _turn(db, student="", counselor="Ecco i fattori.")
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn=turn,
                       verdict=thread_guard.parse(_raw(question_fit=False, question_note=NOTE)))
    prepared = _prepared(db)
    assert NOTE in prepared.system_prompt_final


def test_with_no_verdict_nothing_is_added(db):
    _turn(db, student="a casa mi distraggo", counselor="Capito.")
    prepared = _prepared(db, use_phase_prompt=False, message="e quindi?")
    assert "[THREAD]" not in prepared.system_prompt_final
    assert not prepared.components.get("thread_guard")


# --- seed ---
from backend.thread_guard_seed import seed_thread_guard  # noqa: E402


def _guard_preset(db):
    row = db.query(models.Config).filter(models.Config.key == thread_guard.PRESET_KEY).first()
    return db.query(models.ModelPreset).filter(
        models.ModelPreset.id == int(row.value)).first() if row and row.value else None


def test_the_seed_does_not_set_preset_when_ollama_is_inactive(db):
    assert seed_thread_guard(db, models) is True
    # Nessun preset rotto assegnato al guardiano se Ollama non e' attivo
    assert _guard_preset(db) is None
    assert db.query(models.Config).filter(
        models.Config.key == thread_guard.ENABLED_KEY).first().value == "false"
    # Una seconda esecuzione non modifica nulla
    assert seed_thread_guard(db, models) is False


def test_the_seed_creates_the_local_judge_when_ollama_is_active(db, monkeypatch):
    monkeypatch.setattr(thread_guard, "is_provider_active", lambda _db, p: p == "ollama")
    assert seed_thread_guard(db, models) is True
    chosen = _guard_preset(db)
    assert chosen is not None
    assert chosen.provider == "ollama" and chosen.model.startswith("qwen3.8")
    assert chosen.disable_thinking is True
    # Rieseguito non cambia nulla
    assert seed_thread_guard(db, models) is False
    assert _guard_preset(db).id == chosen.id


def test_the_seed_prefers_a_local_qwen_without_thinking(db, monkeypatch):
    monkeypatch.setattr(thread_guard, "is_provider_active", lambda _db, p: p == "ollama")
    _preset(db, name="Qwen 3.8 Reasoning", disable_thinking=False)
    wanted = _preset(db, name="Qwen 3.8B - no reasoning", disable_thinking=True)
    _preset(db, name="Gemini", provider="gemini", model="gemini-3.8-flash")
    assert seed_thread_guard(db, models) is True
    assert _guard_preset(db).id == wanted.id
    assert db.query(models.Config).filter(
        models.Config.key == thread_guard.ENABLED_KEY).first().value == "false"


def test_the_seed_never_overrules_the_admin(db):
    external = _preset(db, name="Deepseek", provider="deepseek", model="deepseek-v4-flash",
                       disable_thinking=False)
    _config(db, thread_guard.PRESET_KEY, str(external.id))
    _config(db, thread_guard.ENABLED_KEY, "true")
    assert seed_thread_guard(db, models) is False
    assert _guard_preset(db).id == external.id
    assert db.query(models.Config).filter(
        models.Config.key == thread_guard.ENABLED_KEY).first().value == "true"


def test_is_provider_active_checks(db, monkeypatch):
    # Provider locale non in ascolto
    assert thread_guard.is_provider_active(db, "ollama") is False

    # Provider con chiave API mancante
    assert thread_guard.is_provider_active(db, "openai") is False

    # Provider con chiave API presente
    from backend import api_secrets
    monkeypatch.setattr(
        api_secrets,
        "resolve_api_secret",
        lambda _db, provider: api_secrets.ResolvedAPISecret(provider, "test-key" if provider == "openrouter" else None, "environment"),
    )
    assert thread_guard.is_provider_active(db, "openrouter") is True
    assert thread_guard.is_provider_active(db, "gemini") is False

    active = thread_guard.active_providers(db)
    active_ids = [p["id"] for p in active]
    assert "openrouter" in active_ids
    assert "gemini" not in active_ids


def test_guard_configuration_save_and_validation(db, monkeypatch):
    monkeypatch.setattr(thread_guard, "is_provider_active", lambda _db, p: p in ("openrouter", "mistral"))

    # Tentativo di attivare con provider inattivo -> ValueError
    with pytest.raises(ValueError, match="non e' attivo"):
        thread_guard.save_guard_configuration(db, enabled=True, provider="ollama", model="qwen3.8:latest")

    # Tentativo di attivare senza provider/modello -> ValueError
    with pytest.raises(ValueError, match="senza aver selezionato"):
        thread_guard.save_guard_configuration(db, enabled=True, provider="", model="")

    # Salvataggio valido con provider attivo
    saved = thread_guard.save_guard_configuration(db, enabled=True, provider="openrouter", model="google/gemini-2.0-flash")
    assert saved["enabled"] is True
    assert saved["provider"] == "openrouter"
    assert saved["model"] == "google/gemini-2.0-flash"
    assert saved["is_provider_active"] is True
    assert saved["preset_id"] is not None

    # Verifica persistenza
    loaded = thread_guard.get_guard_configuration(db)
    assert loaded["enabled"] is True
    assert loaded["provider"] == "openrouter"
    assert loaded["model"] == "google/gemini-2.0-flash"
    assert loaded["preset_id"] == saved["preset_id"]

    # Disattivazione
    off = thread_guard.save_guard_configuration(db, enabled=False, provider="openrouter", model="google/gemini-2.0-flash")
    assert off["enabled"] is False
    assert thread_guard.enabled(db) is False


def test_thread_guard_api_endpoints(db, monkeypatch):
    from fastapi.testclient import TestClient
    from backend.main import app
    from backend import auth
    from backend.routes.chatgpt import browser_mutation

    # Mock admin user
    admin_user = models.User(id=1, username="test_admin", is_admin=True)
    app.dependency_overrides[auth.get_current_active_admin] = lambda: admin_user
    app.dependency_overrides[database.get_db] = lambda: db
    app.dependency_overrides[browser_mutation] = lambda: None

    monkeypatch.setattr(thread_guard, "is_provider_active", lambda _db, p: p in ("openrouter", "mistral"))

    client = TestClient(app)

    # GET configurazione
    res = client.get("/admin/thread-guard")
    assert res.status_code == 200
    data = res.json()
    assert "enabled" in data
    assert "active_providers" in data

    # PUT con provider non attivo -> 400
    res_bad = client.put("/admin/thread-guard", json={"enabled": True, "provider": "ollama", "model": "qwen"})
    assert res_bad.status_code == 400
    assert "non e' attivo" in res_bad.json()["detail"]

    # PUT con provider attivo -> 200
    res_ok = client.put("/admin/thread-guard", json={"enabled": True, "provider": "openrouter", "model": "test-model"})
    assert res_ok.status_code == 200
    assert res_ok.json()["enabled"] is True
    assert res_ok.json()["provider"] == "openrouter"

    # Test browser_mutation: senza header X-Requested-With -> 403 chatgpt.errors.signIn
    del app.dependency_overrides[browser_mutation]
    res_no_header = client.put("/admin/thread-guard", json={"enabled": True, "provider": "openrouter", "model": "test-model"})
    assert res_no_header.status_code == 403
    assert res_no_header.json()["detail"] == "chatgpt.errors.signIn"

    # Con header X-Requested-With: CounselorBot -> 200
    res_with_header = client.put(
        "/admin/thread-guard",
        json={"enabled": True, "provider": "openrouter", "model": "test-model"},
        headers={"X-Requested-With": "CounselorBot"},
    )
    assert res_with_header.status_code == 200

    app.dependency_overrides.clear()


def test_thread_guard_failing_provider_does_not_raise(db, monkeypatch):
    monkeypatch.setattr(thread_guard, "enabled", lambda _db: True)
    monkeypatch.setattr(thread_guard, "preset", lambda _db: ("broken_provider", "broken_model", True))

    def _broken_call(**_kwargs):
        raise RuntimeError("Connection dropped to AI provider")

    # evaluate deve catturare l'errore del provider e restituire [] senza sollevare eccezioni
    notes = thread_guard.evaluate(
        db,
        call=_broken_call,
        session_id=SESSION,
        username=STUDENT,
        questionnaire_type="QSA",
        step_id="cognitive",
        step_label="Cognitivo",
        step_prompt="prompt",
        language="it",
        advice_ids=[],
        candidate_ids=[],
        turn="some_turn_hash",
    )
    assert notes == []


# --- la domanda aperta resta al ledger, e solo a ingresso step ---------------
def test_a_free_turn_is_not_told_to_re_ask_its_own_question(db):
    # At preparation time the student's message is not logged yet, so the ledger's
    # "nobody answered it" is true of every question just asked. Carried onto a free
    # turn it made the counselor press its own question every turn instead of
    # letting an answer form.
    _turn(db, student="dimmi di più",
          counselor="Riconosci questo schema: perdi il filo dopo dieci minuti?")
    prepared = _prepared(db, use_phase_prompt=False, message="e quindi?")
    assert "perdi il filo dopo dieci minuti" not in prepared.system_prompt_final


def test_at_step_entry_the_ledger_says_it_once(db):
    # La domanda aperta vive nel registro, non nel testo dell'ultima risposta:
    # quello che si verifica qui e' che l'envelope la nomini una volta sola.
    from backend import recommendation_service

    _turn(db, student="dimmi di più",
          counselor="Riconosci questo schema: perdi il filo dopo dieci minuti?")
    recommendation_service.record(
        db, session_id=SESSION, username=STUDENT, recommendation_type="advice",
        payloads=[{"slug": "q-open", "name": "Riconosci questo schema: perdi il filo dopo dieci minuti?",
                   "kind": "question", "step_id": "cognitive", "step_order": 1}],
        turn_index=1,
    )
    prepared = _prepared(db)
    assert prepared.system_prompt_final.count("perdi il filo dopo dieci minuti") == 1


def test_the_judge_never_spends_its_budget_on_a_reasoning_trace(db):
    # The verdict is a small JSON object. With thinking on, the larger judge timed
    # out on one turn and returned an unreadable verdict on another.
    _preset(db, name="nemotron", model="nemotron-cascade-2:latest", disable_thinking=False)
    _config(db, thread_guard.PRESET_KEY, str(
        db.query(models.ModelPreset).order_by(models.ModelPreset.id.desc()).first().id))
    service = thread_guard.judge_service(db)
    assert service.disable_thinking is True
    assert service.temperature == thread_guard.JUDGE_TEMPERATURE
    assert service.config["ai_timeout_seconds"] == str(thread_guard.TIMEOUT_SECONDS)
    assert thread_guard.TIMEOUT_SECONDS >= 45


def test_a_hidden_step_directive_is_not_the_student_speaking(db):
    # On a step entry `user_input` is empty and the directive travels in
    # `effective_user_input`. Shown as the student's words it told the judge the
    # student had asked for "exactly three open reflective questions", and the judge
    # duly condemned a counselor who had answered what the student really asked.
    # It is also the step script the mandate deliberately stops quoting.
    db.add(models.Log(
        session_id=SESSION, username=STUDENT, action="chat_message", phase="cognitive",
        questionnaire_type="QSA",
        details={"user_input": "", "bot_response": "Ecco i fattori.",
                 "effective_user_input": "Ask the student exactly three open reflective questions."},
    ))
    db.flush()
    _turn(db, student="mi suggerisci delle letture?", counselor="Due letture sul tuo nodo.")
    text = _input(db)
    assert "three open reflective questions" not in text
    assert "mi suggerisci delle letture?" in text


# --- il giudice chiude cio' a cui lo studente ha risposto parlando ------------
def _question_row(db, slug, text, *, step_id='cognitive', step_order=1, turn=1):
    recommendation_service.record(
        db, session_id=SESSION, username=STUDENT, recommendation_type='advice',
        payloads=[{'slug': slug, 'name': text, 'kind': 'question',
                   'step_id': step_id, 'step_order': step_order}], turn_index=turn)


def _verdict(answered=None):
    payload = ('{"on_thread": {"ok": true, "note": null},'
               ' "question_fit": {"ok": true, "note": null},'
               ' "advice_grounded": {"ok": true, "note": null}')
    if answered is not None:
        payload += f', "answered": {answered}'
    return thread_guard.parse(payload + '}')


def _advice(db):
    return recommendation_service.list_for_session(
        db, session_id=SESSION, username=STUDENT)['advice'][0]


def test_a_verdict_without_answered_still_parses():
    # I modelli che non conoscono il campo non devono produrre verdetti illeggibili.
    verdict = _verdict()
    assert verdict is not None and verdict.answered == []


def test_the_judge_closes_the_question_answered_while_talking(db):
    _question_row(db, 'q-1', 'Ti pesa il tempo o il metodo?')
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=_verdict('[1]'),
                       open_questions=[{'slug': 'q-1', 'text': 'Ti pesa il tempo o il metodo?',
                                        'step_order': 1}])
    item = _advice(db)
    assert item['status'] == 'closed' and item['closed_by'] == 'conversation'


def test_an_index_outside_the_list_closes_nothing(db):
    # Gli indici arrivano da un modello: fuori intervallo non devono chiudere la
    # domanda sbagliata, e nemmeno sollevare.
    _question_row(db, 'q-1', 'Ti pesa il tempo o il metodo?')
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t',
                       verdict=_verdict('[7, 0, -1]'),
                       open_questions=[{'slug': 'q-1', 'text': 'x', 'step_order': 1}])
    assert _advice(db)['status'] == 'proposed'


def test_the_open_questions_reach_the_judge_numbered_with_their_step():
    rendered = thread_guard._open_questions_section([
        {'slug': 'q-1', 'text': 'Ti pesa il tempo o il metodo?', 'step_order': 2},
    ])
    assert '1. (step 2) "Ti pesa il tempo o il metodo?"' in rendered
    assert thread_guard._open_questions_section([]) == ''


def test_only_the_questions_of_this_step_are_offered_for_closing(db):
    _question_row(db, 'q-here', 'Aperta qui?', step_id='cognitive')
    _question_row(db, 'q-elsewhere', 'Aperta altrove?', step_id='affective', step_order=2)
    asked = thread_guard.open_questions(db, session_id=SESSION, username=STUDENT,
                                        step_id='cognitive')
    assert [item['slug'] for item in asked] == ['q-here']


# --- il giudice valuta l'esito delle ipotesi (confirmed / corrected / rejected) ---
def _hypothesis_row(db, slug, text, *, step_id='cognitive', step_order=1, turn=1,
                    status='proposed', closed_by=None):
    recommendation_service.record(
        db, session_id=SESSION, username=STUDENT, recommendation_type='advice',
        payloads=[{'slug': slug, 'name': text, 'kind': 'hypothesis',
                   'step_id': step_id, 'step_order': step_order}], turn_index=turn)
    if status != 'proposed' or closed_by:
        recommendation_service.set_state(
            db, session_id=SESSION, username=STUDENT, recommendation_type='advice',
            slug=slug, status=status, closed_by=closed_by,
        )


def _verdict_with_hypos(hypotheses=None):
    payload = ('{"on_thread": {"ok": true, "note": null},'
               ' "question_fit": {"ok": true, "note": null},'
               ' "advice_grounded": {"ok": true, "note": null},'
               ' "interpretation_open": {"ok": true, "note": null}')
    if hypotheses is not None:
        payload += f', "hypotheses": {hypotheses}'
    return thread_guard.parse(payload + '}')


def test_the_model_judges_interpretation_open_and_hypotheses():
    assert '"interpretation_open": {"ok": true, "note": null}' in thread_guard.SYSTEM_PROMPT
    assert '"hypotheses": []' in thread_guard.SYSTEM_PROMPT
    assert thread_guard.Verdict.model_fields["interpretation_open"].default == thread_guard.Check(ok=True)
    assert thread_guard.Verdict.model_fields["hypotheses"].default == []


def test_the_judge_updates_hypothesis_outcome(db):
    _hypothesis_row(db, 'h-1', 'Forse tendi a rimandare l inizio')
    verdict = _verdict_with_hypos('[{"index": 1, "outcome": "confirmed"}]')
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=verdict,
                       open_hypotheses=[{'slug': 'h-1', 'text': 'Forse tendi a rimandare', 'step_order': 1}])
    item = _advice(db)
    assert item['status'] == 'confirmed'
    assert item['outcome'] == 'confirmed'
    assert item['closed_by'] == 'conversation'


def test_the_judge_does_not_overwrite_student_closed_hypothesis(db):
    _hypothesis_row(db, 'h-1', 'Forse tendi a rimandare l inizio', status='rejected', closed_by='student')
    verdict = _verdict_with_hypos('[{"index": 1, "outcome": "confirmed"}]')
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=verdict,
                       open_hypotheses=[{'slug': 'h-1', 'text': 'Forse tendi a rimandare', 'step_order': 1}])
    item = _advice(db)
    # Lo studente l'aveva rifiutata: il guardiano NON deve sovrascrivere
    assert item['status'] == 'rejected'
    assert item['closed_by'] == 'student'


def test_open_hypotheses_filtering(db):
    _hypothesis_row(db, 'h-here', 'Ipotesi qui?', step_id='cognitive')
    _hypothesis_row(db, 'h-elsewhere', 'Ipotesi altrove?', step_id='affective', step_order=2)
    _hypothesis_row(db, 'h-student', 'Ipotesi studente?', step_id='cognitive', status='confirmed', closed_by='student')
    hypos = thread_guard.open_hypotheses(db, session_id=SESSION, username=STUDENT, step_id='cognitive')
    assert [item['slug'] for item in hypos] == ['h-here']


def test_open_hypotheses_section_rendering():
    rendered = thread_guard._open_hypotheses_section([
        {'slug': 'h-1', 'text': 'Forse tendi a rimandare l inizio', 'step_order': 2},
    ])
    assert '1. (step 2) "Forse tendi a rimandare l inizio"' in rendered
    assert thread_guard._open_hypotheses_section([]) == ''



# --- le richieste dello studente da riprendere alla fine ---------------------------
def _requests_verdict(requests=None, status=None):
    return thread_guard.parse(json.dumps({
        "on_thread": {"ok": True, "note": None}, "question_fit": {"ok": True, "note": None},
        "advice_grounded": {"ok": True, "note": None},
        "requests": requests or [], "request_status": status or [],
    }))


def _requests(db):
    return {item['name']: item for item in recommendation_service.list_for_session(
        db, session_id=SESSION, username=STUDENT)['request']}


def test_the_judge_adds_a_request_without_question_mark_only_if_it_is_verbatim(db):
    message = 'Vorrei una strategia per concentrarmi meglio. Grazie'
    verdict = _requests_verdict([
        {'text': 'Vorrei una strategia per concentrarmi meglio.', 'kind': 'advice', 'answered': False},
        {'text': 'Mi spieghi il punteggio di C3?', 'kind': 'question', 'answered': False},
    ])
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=verdict,
                       open_requests=[], student_message=message, step_id='sl-selfcontrol')
    items = _requests(db)
    assert set(items) == {'Vorrei una strategia per concentrarmi meglio.'}
    item = items['Vorrei una strategia per concentrarmi meglio.']
    assert item['request_kind'] == 'advice' and item['status'] == 'proposed'
    assert item['step_id'] == 'sl-selfcontrol'


def test_the_judge_classifies_and_closes_listed_requests(db):
    recommendation_service.add_request(db, session_id=SESSION, username=STUDENT, text='Quanto dura il percorso?')
    recommendation_service.add_request(db, session_id=SESSION, username=STUDENT, text='Mi dai un metodo?')
    # One outer transaction gives both rows the same created_at: fix the order the judge saw.
    by_name = {item['name']: item for item in recommendation_service.open_requests(db, session_id=SESSION, username=STUDENT)}
    listed = [by_name['Quanto dura il percorso?'], by_name['Mi dai un metodo?']]
    verdict = _requests_verdict(status=[
        {'index': 1, 'kind': 'question', 'addressed': True},
        {'index': 2, 'kind': 'advice', 'addressed': False},
        {'index': 9, 'kind': 'advice', 'addressed': True},
    ])
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=verdict,
                       open_requests=listed, student_message='')
    items = _requests(db)
    assert items['Quanto dura il percorso?']['status'] == 'closed'
    assert items['Quanto dura il percorso?']['closed_by'] == 'conversation'
    assert items['Mi dai un metodo?']['status'] == 'proposed'
    assert items['Mi dai un metodo?']['request_kind'] == 'advice'
    assert items['Mi dai un metodo?']['source'] == 'student'


def test_a_request_already_listed_by_the_net_is_only_classified(db):
    recommendation_service.record(db, session_id=SESSION, username=STUDENT, recommendation_type='request',
                                  payloads=[{'slug': recommendation_blocks.request_slug('Come mi concentro?'),
                                             'name': 'Come mi concentro?', 'kind': 'request', 'source': 'counselor'}])
    verdict = _requests_verdict([{'text': 'Come mi concentro?', 'kind': 'advice', 'answered': False}])
    thread_guard.store(db, session_id=SESSION, username=STUDENT, turn='t', verdict=verdict,
                       open_requests=[], student_message='Come mi concentro?')
    items = _requests(db)
    assert list(items) == ['Come mi concentro?'] and items['Come mi concentro?']['request_kind'] == 'advice'


def test_the_judge_sees_the_full_student_message_and_the_numbered_requests():
    text = 'parola ' * 60 + 'Mi dai una strategia?'
    assert 'Mi dai una strategia?' in thread_guard._student_message_section(text)
    rendered = thread_guard._open_requests_section([
        {'slug': 'r', 'name': 'Quanto dura?', 'request_kind': None},
        {'slug': 's', 'name': 'Un metodo?', 'request_kind': 'advice'},
    ])
    assert '1. (kind unknown) "Quanto dura?"' in rendered and '2. (kind advice) "Un metodo?"' in rendered
    assert thread_guard._student_message_section('') == '' and thread_guard._open_requests_section([]) == ''
    assert '"request_status"' in thread_guard.SYSTEM_PROMPT and 'copied verbatim' in thread_guard.SYSTEM_PROMPT
