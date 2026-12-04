"""Bussola: catalogo chiuso, sessioni private e nessuna scrittura su Taccuino o Libretto."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend import auth, database, models, orientation
from backend.resume import build_resume
from backend.student_context import student_context
from backend.tool_brief_seed import TOOL_BRIEFS, seed_tool_briefs
from backend.orientation import _clean_analysis, _tools_named_in, analyze_turn, fallback_analysis
from backend.routes import orientation as orientation_routes
from backend.routes.orientation import _merged_recommendations
from backend.tests.artifact_database import artifact_session


@pytest.fixture(autouse=True)
def isolated_postgres(monkeypatch):
    with artifact_session() as db:
        factory = sessionmaker(bind=db.get_bind(), autoflush=False, join_transaction_mode="create_savepoint")
        monkeypatch.setitem(globals(), "_Session", factory)
        monkeypatch.setattr(orientation, "AIService", _FakeAIService)
        # Route recommendations use the integrated active instrument registry.
        db.add_all([models.Instrument(code=code, is_active=True, target_audience="student")
                    for code in orientation.TOOL_IDS if code != "pqbl"])
        db.commit()
        _FakeAIService.override = None
        yield


_identity = {
    "username": "orientation.student",
    "email": "orientation.student@example.test",
    "groups": [],
    "is_admin": False,
    "is_researcher": False,
    "authenticated": True,
}


def _get_db():
    db = _Session()
    try:
        yield db
    finally:
        db.close()


def _get_identity():
    return dict(_identity)


class _FakeAIService:
    last_call = None
    # Risposta grezza da restituire al posto del JSON di default: serve a coprire
    # il ramo "testo libero", quello che scatta quando il JSON non e' forzato.
    override = None

    def __init__(self, db=None, username=None):
        self.config = {}
        self.disable_thinking = False
        self.reasoning_budget_override = None

    def stream_response(self, *args, **kwargs):
        text = self.get_response(*args, **kwargs)
        for index in range(0, len(text), 17):
            yield {"type": "content", "text": text[index:index + 17]}

    def get_response(self, *args, **kwargs):
        type(self).last_call = (args, kwargs)
        if type(self).override is not None:
            return type(self).override
        return """{
          "reply": "Hai descritto un obiettivo di studio concreto.",
          "recommendations": [
            {"id": "QSA", "reason": "Per osservare come organizzi lo studio."},
            {"id": "UNKNOWN", "reason": "Non appartiene al catalogo."},
            {"id": "IDEA", "reason": "Per mettere a fuoco il prossimo passo."}
          ],
          "notebook_draft": {
            "goal": "Voglio organizzare meglio il mio studio.",
            "private_fact": "Questo campo non deve passare."
          }
        }"""


app = FastAPI()
app.include_router(orientation_routes.router)
app.dependency_overrides[database.get_personal_ai_db] = _get_db
app.dependency_overrides[auth.get_current_user] = _get_identity
client = TestClient(app)


def _reset(username: str) -> None:
    db = _Session()
    try:
        db.query(models.OrientationSession).filter(models.OrientationSession.username == username).delete()
        db.query(models.LearnerProfileRevision).filter(models.LearnerProfileRevision.username == username).delete()
        db.query(models.QuestionnaireResult).filter(models.QuestionnaireResult.username == username).delete()
        db.query(models.StudentBooklet).filter(models.StudentBooklet.username == username).delete()
        db.query(models.ResultReading).filter(models.ResultReading.username == username).delete()
        db.query(models.PersonalGoal).filter(models.PersonalGoal.username == username).delete()
        db.commit()
    finally:
        db.close()


def test_fallback_is_localized_and_ranks_learning_intent():
    analysis = fallback_analysis("Voglio studiare con più concentrazione", "it")
    assert analysis.recommendations[0]["id"] == "QSA"
    assert "detailed exploration" not in analysis.recommendations[0]["reason"]


def test_disoriented_student_is_asked_about_the_area_instead_of_being_routed_to_idea():
    """Orientare chi non sa ancora che cosa cerca è compito della Bussola, non di IDEA."""
    analysis = fallback_analysis("Non so come muovermi, mi hanno detto di usare questa piattaforma", "it")
    assert analysis.recommendations == []
    assert "IDEA" not in analysis.reply
    assert analysis.informational is False
    assert "il modo in cui studi" in analysis.reply

    english = fallback_analysis("I have no clue how to move around here", "en")
    assert english.recommendations == []
    assert "the way you study" in english.reply


def test_platform_question_hands_the_catalog_to_the_model_instead_of_printing_it():
    """Il catalogo è materiale per il modello: la risposta resta di chi conosce il turno."""
    db = _Session()
    try:
        messages = (
            "Mi spieghi quali strumenti ci sono in CounselorBot?",
            "Mi spieghi quali cose si possono fare qui?",
            "Che cosa devo fare?",
            "cosa possso fare?",
            "non capisco cosa dovrei fare, ho aperto adesso il software",
        )
        prompts = []
        for message in messages:
            analysis = analyze_turn(db, message, "it")
            prompts.append(_FakeAIService.last_call[0][1])
            assert analysis.reply != orientation._PLATFORM_HELP["it"]
    finally:
        db.close()

    for prompt in prompts:
        assert "QSA e QSAr" in prompt
        assert "SAVICKAS" in prompt
        assert "pQBL" in prompt
        assert "Taccuino" in prompt
        assert "Never repeat a list or an explanation you already gave" in prompt


def test_the_catalog_is_not_reprinted_when_the_student_is_still_lost():
    """Seconda richiesta di aiuto: senza modello si chiede l'area, non si ripete la lista."""
    history = [
        {"role": "user", "content": "che cosa posso fare?"},
        {"role": "assistant", "content": orientation._PLATFORM_HELP["it"]},
    ]
    repeated = orientation._fallback_without_repetition(
        fallback_analysis("sono confuso non so da dove iniziare", "it"), history, "it"
    )
    assert repeated.reply != orientation._PLATFORM_HELP["it"]
    # Chi chiede ancora da dove partire riceve il punto di partenza, non una domanda
    # che dice "non ho elementi per indicarti uno strumento" accanto alla scheda QSA.
    assert "partirei da QSA" in repeated.reply
    assert [row["id"] for row in repeated.recommendations] == ["QSA"]

    first_time = orientation._fallback_without_repetition(
        fallback_analysis("sono confuso non so da dove iniziare", "it"), [], "it"
    )
    assert first_time.reply == orientation._PLATFORM_HELP["it"]


def test_tool_question_hands_the_canonical_description_to_the_model():
    db = _Session()
    try:
        prompts = {}
        for label, message, language in (
            ("QSA", "Che cosa è il QSA?", "it"),
            ("QSAr", "cos'è il QSAr?", "it"),
            ("IDEA", "Come funziona IDEA?", "it"),
            ("ZTPI", "What is ZTPI?", "en"),
        ):
            analyze_turn(db, message, language)
            prompts[label] = _FakeAIService.last_call[0][1]
        analyze_turn(db, "Voglio provare il QSA", "it")
        intent_prompt = _FakeAIService.last_call[0][1]
    finally:
        db.close()

    assert "strategie di studio" in prompts["QSA"]
    assert "versione breve" in prompts["QSAr"]
    assert "mappa" in prompts["IDEA"]
    assert "questionnaire about your relationship with past" in prompts["ZTPI"]
    # Nessun punto interrogativo: resta una richiesta di orientamento, non una domanda.
    assert "Canonical description" not in intent_prompt

    # Il fallback locale conserva la spiegazione completa per quando il modello cade.
    assert fallback_analysis("Che cosa è il QSA?", "it").informational is True
    assert fallback_analysis("Voglio provare il QSA", "it").informational is False


def test_asking_about_a_tool_also_proposes_it():
    """La risposta chiude con "se vuoi iniziare, dimmelo": la scheda deve esserci.

    Il turno resta informativo — non e' una diagnosi — ma senza raccomandazione
    chiedere del QSA non lo faceva comparire fra gli strumenti proposti.
    """
    analysis = fallback_analysis("Che cosa e' il QSA?", "it")
    assert analysis.informational is True
    assert [row["id"] for row in analysis.recommendations] == ["QSA"]

    # Chiedere di un altro strumento spiega quello: la regola del QSA decide da dove
    # partire, non che cosa spiegare.
    assert [row["id"] for row in fallback_analysis("Che cosa è lo ZTPI?", "it").recommendations] == ["ZTPI"]


def test_tools_are_read_out_of_the_reply_as_whole_words():
    assert _tools_named_in("Partirei dal QSA, poi eventualmente SAVICKAS.") == ["QSA", "SAVICKAS"]
    # QSAr non e' QSA: il confine di parola li tiene distinti.
    assert _tools_named_in("Se hai poco tempo c'e' il QSAr.") == ["QSAr"]
    # "idea" minuscolo e' una parola italiana comune, e IDEA e' invite-only.
    assert _tools_named_in("Hai gia' un'idea concreta in testa?") == []
    assert _tools_named_in("Carica un PDF e usiamo pQBL.") == ["pqbl"]


def test_a_prose_reply_drives_the_panel_from_what_it_named():
    """Ramo testo libero: senza questo, un refuso dello studente svuotava il turno.

    Il classificatore locale guarda le parole dello studente, e su "Qss" non
    trova nulla; il modello invece aveva appena scritto "QSA" nella risposta.
    """
    db = _Session()
    try:
        _FakeAIService.override = "Presumo QSA. Lo compili sul sito e poi ne parliamo qui."
        analysis = analyze_turn(db, "Qss", "it")
    finally:
        _FakeAIService.override = None
        db.close()

    assert [row["id"] for row in analysis.recommendations] == ["QSA"]


def test_the_panel_summarises_the_session_not_the_last_turn():
    previous = [{"id": "SAVICKAS", "reason": "prima"}, {"id": "pqbl", "reason": "prima"}]

    # Le nuove entrano in testa, le vecchie scalano.
    merged = _merged_recommendations(previous, [{"id": "QSA", "reason": "adesso"}])
    assert [row["id"] for row in merged] == ["QSA", "SAVICKAS", "pqbl"]

    # Nessuna proposta: il turno non tocca il pannello.
    assert _merged_recommendations(previous, []) == previous

    # Uno strumento gia' presente risale invece di duplicarsi, e il tetto resta tre.
    merged = _merged_recommendations(merged, [{"id": "pqbl", "reason": "adesso"}])
    assert [row["id"] for row in merged] == ["pqbl", "QSA", "SAVICKAS"]
    assert merged[0]["reason"] == "adesso"


def test_the_compass_knows_what_the_student_has_already_done():
    """Senza questo blocco la Bussola raccomanda al buio.

    Sapere che il QSA e' gia' compilato e' cio' che le permette di proporlo
    aprendo la chat guidata invece di rimandare lo studente a compilarlo.
    """
    db = _Session()
    username = "context.student"
    submitted_at = datetime(2026, 10, 27, tzinfo=timezone.utc)
    try:
        db.add(models.QuestionnaireResult(
            session_id="s-1", questionnaire_type="QSA", username=username,
            scores={"C1": 7, "A1": 3}, submitted_at=submitted_at,
        ))
        db.add(models.FrozenSession(username=username, session_id="s-2", questionnaire_type="ZTPI", data={}))
        db.add(models.LearnerProfileRevision(
            username=username, source="manual",
            data={"goal": "Organizzare lo studio", "main_difficulty": "Mi distraggo"},
        ))
        db.add(models.PortfolioItem(username=username, title="Tesina di storia", category="elaborato"))
        db.commit()
        block = student_context(db, username)
    finally:
        db.query(models.QuestionnaireResult).filter_by(username=username).delete()
        db.query(models.FrozenSession).filter_by(username=username).delete()
        db.query(models.LearnerProfileRevision).filter_by(username=username).delete()
        db.query(models.PortfolioItem).filter_by(username=username).delete()
        db.commit()
        db.close()

    assert "Instruments already completed" in block and "- QSA" in block
    assert submitted_at.date().isoformat() in block
    assert "Interrupted sessions that can be resumed" in block and "- ZTPI" in block
    assert "Organizzare lo studio" in block and "Mi distraggo" in block
    assert "Tesina di storia" in block

    # I punteggi non entrano mai: la Bussola non li produce e non li interpreta.
    assert "C1" not in block
    # The completion date can legitimately contain the same digit as a score.
    assert "7" not in block.replace(submitted_at.date().isoformat(), "")


def test_a_new_student_adds_no_context_block():
    db = _Session()
    try:
        assert student_context(db, "nobody.at.all") == ""
        assert student_context(db, "") == ""
    finally:
        db.close()


def test_the_context_reaches_the_prompt():
    db = _Session()
    username = "orientation.student"
    try:
        db.add(models.QuestionnaireResult(session_id="s-9", questionnaire_type="QAP", username=username, scores=None))
        db.commit()
        analyze_turn(db, "Non so da dove partire", "it", None, None, username)
        prompt = _FakeAIService.last_call[0][1]
    finally:
        db.query(models.QuestionnaireResult).filter_by(username=username).delete()
        db.commit()
        db.close()

    assert "THE STUDENT SO FAR" in prompt
    assert "- QAP" in prompt
    # Senza username il blocco non compare: nessuna fuga di contesto fra studenti.
    db = _Session()
    try:
        analyze_turn(db, "Non so da dove partire", "it")
        assert "THE STUDENT SO FAR" not in _FakeAIService.last_call[0][1]
    finally:
        db.close()


def test_a_completed_riasec_is_offered_and_counts_as_started():
    """Reported in production: the chat said a completed RIASEC was not in the catalog."""
    username = "orientation.riasec"
    db = _Session()
    try:
        db.add(models.QuestionnaireResult(
            session_id="riasec-done", username=username, questionnaire_type="RIASEC",
            scores={code: 20 for code in "RIASEC"}))
        db.commit()
        analyze_turn(db, "Riprendiamo dal RIASEC", "it", username=username, allowed_tool_ids={"QSA", "RIASEC"})
        prompt = _FakeAIService.last_call[0][1]
        catalog = prompt.split("closed catalog of tools enabled for this user:")[1].split("This availability list")[0]
        assert "- RIASEC:" in catalog
        assert "- RIASEC —" in prompt  # completed instruments
        assert "RIASEC has no guided chat" in prompt
        assert "Pick up the thread" in prompt
        assert build_resume(db, username)["started"]

        analyze_turn(db, "Riprendiamo dal RIASEC", "it", username=username, allowed_tool_ids={"QSA"})
        prompt = _FakeAIService.last_call[0][1]
        assert "- RIASEC:" not in prompt
    finally:
        db.close()


def test_every_catalog_tool_has_a_brief():
    """Uno strumento senza spiegazione lunga tornerebbe alla riga di sessanta caratteri."""
    from backend.orientation import TOOL_IDS

    assert set(TOOL_BRIEFS) == set(TOOL_IDS)
    for tool_id, brief in TOOL_BRIEFS.items():
        for heading in ("WHAT IT LOOKS AT", "WHAT YOU GET", "WHEN IT IS THE RIGHT MOMENT", "WHAT IT DOES NOT DO"):
            assert heading in brief, f"{tool_id} manca {heading}"
        # Abbastanza lunga da essere una spiegazione, non una parafrasi del catalogo.
        assert len(brief) > 700, tool_id


def test_the_seed_never_overwrites_an_edited_brief():
    db = _Session()
    try:
        db.query(models.OrientationToolBrief).delete()
        db.commit()
        assert seed_tool_briefs(db, models) == len(TOOL_BRIEFS)

        row = db.query(models.OrientationToolBrief).filter_by(tool_id="QSA").one()
        row.brief = "Testo riscritto da un admin."
        db.commit()

        # Un secondo giro non crea nulla e lascia stare la riga modificata.
        assert seed_tool_briefs(db, models) == 0
        assert db.query(models.OrientationToolBrief).filter_by(tool_id="QSA").one().brief == "Testo riscritto da un admin."
    finally:
        # Il testo riscritto non deve restare in giro per gli altri test.
        db.query(models.OrientationToolBrief).delete()
        db.commit()
        db.close()


def test_the_brief_and_its_factors_reach_the_prompt():
    db = _Session()
    try:
        seed_tool_briefs(db, models)
        db.query(models.Factor).filter_by(instrument_code="QSA").delete()
        db.add(models.Factor(instrument_code="QSA", code="C1", sort_order=1, label_en="Elaborative strategies"))
        db.add(models.Factor(instrument_code="QSA", code="C3", sort_order=2, label_en="Disorientation in studying",
                             is_interpretation_inverted=True))
        db.commit()

        analyze_turn(db, "Che cosa e' il QSA?", "it")
        prompt = _FakeAIService.last_call[0][1]

        analyze_turn(db, "Non so bene cosa voglio", "it")
        unrelated = _FakeAIService.last_call[0][1]
    finally:
        db.query(models.Factor).filter_by(instrument_code="QSA").delete()
        db.commit()
        db.close()

    assert "HOW THESE TOOLS WORK" in prompt
    assert "WHAT IT DOES NOT DO" in prompt
    # I fattori sono la parte concreta, e i rovesciati vanno dichiarati.
    assert "C1 Elaborative strategies" in prompt
    assert "C3 Disorientation in studying (reverse-scored)" in prompt

    # Senza uno strumento in gioco il blocco non c'e': il prompt non raddoppia.
    assert "HOW THESE TOOLS WORK" not in unrelated


def test_prompt_says_what_an_already_completed_questionnaire_unlocks():
    db = _Session()
    try:
        analyze_turn(db, "Ho gia' compilato il QSA", "it")
        prompt = _FakeAIService.last_call[0][1]
    finally:
        db.close()

    # Avere i risultati apre la chat guidata: non e' un motivo per cambiare strumento.
    assert "already filled in one of the six questionnaires is not finished with it" in prompt
    assert "Never ask the student to type or paste scores into this conversation" in prompt
    # E le raccomandazioni sono schede, non prosa.
    assert "clickable cards under this conversation" in prompt


def test_prompt_carries_the_questionnaire_address_only_where_it_applies():
    """La Bussola raccomanda uno strumento: deve anche dire dove si compila.

    In italiano i sei questionari si fanno su competenzestrategiche.it, quindi il
    prompt porta gli indirizzi esatti e le credenziali del sito; nelle altre cinque
    lingue si compilano in app, quindi non deve comparire nessun indirizzo. La
    regola finale vieta di inventare link, per cui senza questo blocco il modello
    non poteva darne nessuno.
    """
    db = _Session()
    try:
        analyze_turn(db, "Voglio capire come studio", "it")
        italian = _FakeAIService.last_call[0][1]
        analyze_turn(db, "I want to understand how I study", "en")
        english = _FakeAIService.last_call[0][1]
    finally:
        db.close()

    assert "https://www.competenzestrategiche.it/QSA/" in italian
    assert "https://www.competenzestrategiche.it/QAP/" in italian
    assert "1087" in italian and "counselor" in italian
    assert "copied verbatim" in italian

    assert "competenzestrategiche.it/QSA/" not in english
    assert "1087" not in english
    assert "inside CounselorBot" in english


def test_orientation_uses_the_selected_counselor_without_forced_json():
    db = _Session()
    try:
        preset = models.ModelPreset(
            name="Orientation test",
            provider="ollama",
            model="test-model",
            disable_thinking=True,
            reasoning_budget=321,
        )
        db.add(preset)
        db.flush()
        counselor = models.Counselor(
            slug="orientation-test",
            name="Ada",
            persona="Speak with calm precision.",
            preset_id=preset.id,
            language=["*"],
            is_active=True,
        )
        db.add(counselor)
        db.commit()
        db.refresh(counselor)

        _FakeAIService.last_call = None
        analyze_turn(db, "Voglio organizzare meglio lo studio", "it", counselor_id=counselor.id)
        args, kwargs = _FakeAIService.last_call
    finally:
        db.close()

    assert "Return ONLY JSON" in args[1]
    assert "four to six sentences" in args[1]
    assert "formulaic empathy" in args[1]
    assert "Speak with calm precision." in args[1]
    assert kwargs["provider"] == "ollama"
    assert kwargs["model"] == "test-model"
    assert kwargs["json_mode"] is False


def test_plain_text_reply_is_kept_and_uses_local_ranking():
    class _PlainService(_FakeAIService):
        def get_response(self, *args, **kwargs):
            type(self).last_call = (args, kwargs)
            return "Il QSA osserva come studi e ti restituisce un profilo utile per capire da dove partire."

    orientation.AIService = _PlainService
    db = _Session()
    try:
        analysis = analyze_turn(db, "Voglio organizzare meglio lo studio", "it")
        args, kwargs = _PlainService.last_call
    finally:
        orientation.AIService = _FakeAIService
        db.close()

    assert analysis.reply.startswith("Il QSA osserva come studi")
    assert [row["id"] for row in analysis.recommendations] == ["QSA"]
    assert kwargs["provider"] is None and kwargs["model"] is None
    assert kwargs["json_mode"] is False


def test_orientation_without_preset_uses_the_active_non_ollama_provider():
    # Senza preset del counselor la Bussola non impone ollama/qwen3.8: la scelta
    # passa per la risoluzione reale di AIService sul provider attivo.
    from backend.ai_service import AIService as RealAIService

    class _ConfiguredService(_FakeAIService):
        personal_error = None
        chatgpt_model = None
        personal_target = None

        def __init__(self, db=None, username=None):
            super().__init__(db, username)
            self.config = {"active_provider": "mistral", "model_name": "mistral-small-latest"}

        def get_response(self, *args, **kwargs):
            type(self).last_target = RealAIService._selected_target(self, kwargs["provider"], kwargs["model"])
            return super().get_response(*args, **kwargs)

    orientation.AIService = _ConfiguredService
    db = _Session()
    try:
        analysis = analyze_turn(db, "Voglio organizzare meglio lo studio", "it")
    finally:
        orientation.AIService = _FakeAIService
        db.close()

    assert _ConfiguredService.last_target == ("mistral", "mistral-small-latest")
    assert analysis.reply == "Hai descritto un obiettivo di studio concreto."


def test_model_output_is_filtered_through_closed_contract():
    fallback = fallback_analysis("una scelta per il mio futuro", "it")
    cleaned = _clean_analysis(
        {
            "reply": "Riflessione",
            "recommendations": [
                {"id": "QAP", "reason": "Scelte future"},
                {"id": "QAP", "reason": "Duplicato"},
                {"id": "NOT_REAL", "reason": "Fuori catalogo"},
                {"id": "IDEA", "reason": "Mettere a fuoco"},
            ],
            "notebook_draft": {"goal": "Scegliere", "diagnosis": "vietata"},
        },
        fallback,
    )
    assert [row["id"] for row in cleaned.recommendations] == ["QAP", "IDEA"]
    # La Bussola consiglia soltanto: nessun campo del Taccuino esce dall'analisi.
    assert not hasattr(cleaned, "notebook_draft")


def test_new_student_stays_gated_until_one_orientation_is_completed():
    username = "orientation.new"
    _identity["username"] = username
    _reset(username)

    initial = client.get("/orientation/status").json()
    assert initial["eligible"] is True
    assert initial["required"] is True
    assert initial["completed"] is False

    started = client.post("/orientation/sessions", json={"language": "it"}).json()
    pending = client.get("/orientation/status").json()
    assert pending["required"] is True
    assert pending["in_progress_session_id"] == started["session_id"]

    client.post(
        f"/orientation/sessions/{started['session_id']}/message",
        json={"message": "Voglio organizzare meglio lo studio", "language": "it"},
    )
    assert client.get("/orientation/status").json()["required"] is True


def test_a_reading_alone_counts_as_earlier_activity():
    username = "orientation.student"
    _identity["username"] = username
    _reset(username)
    db = _Session()
    try:
        db.add(models.ResultReading(username=username, session_id="s-reading", questionnaire_type="QSA", note="Mi agito"))
        db.commit()
    finally:
        db.close()
    assert client.get("/orientation/status").json()["legacy_exempt"] is True


def test_first_orientation_completes_without_touching_the_notebook():
    username = "orientation.student"
    _identity["username"] = username
    _reset(username)

    db = _Session()
    try:
        db.add(models.LearnerProfileRevision(
            username=username,
            data={"context": "Frequento il quarto anno."},
            source="manual",
        ))
        db.commit()
    finally:
        db.close()

    # Un utente con attività preesistente è esente dalla prima Bussola, ma può
    # comunque aprirla volontariamente.
    status = client.get("/orientation/status")
    assert status.status_code == 200
    assert status.json()["legacy_exempt"] is True
    assert status.json()["required"] is False

    started = client.post("/orientation/sessions", json={"language": "it"})
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    assert started.json()["messages"][0]["role"] == "assistant"
    assert client.get("/orientation/status").json()["required"] is False

    turn = client.post(
        f"/orientation/sessions/{session_id}/message",
        json={"message": "Voglio organizzare meglio lo studio", "language": "it"},
    )
    assert turn.status_code == 200
    assert [row["id"] for row in turn.json()["recommendations"]] == ["QSA", "IDEA"]
    assert "notebook_draft" not in turn.json()

    help_turn = client.post(
        f"/orientation/sessions/{session_id}/message",
        json={"message": "Mi spieghi quali strumenti ci sono in CounselorBot?", "language": "it"},
    )
    assert help_turn.status_code == 200
    assert help_turn.json()["messages"][-1]["content"] != orientation._PLATFORM_HELP["it"]
    assert [row["id"] for row in help_turn.json()["recommendations"]] == ["QSA", "IDEA"]

    # L'endpoint di revisione del Taccuino non esiste più: la Bussola consiglia e basta.
    assert client.post(
        f"/orientation/sessions/{session_id}/notebook-review",
        json={"data": {"goal": "Organizzare lo studio."}},
    ).status_code == 404

    completed = client.post(f"/orientation/sessions/{session_id}/complete")
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    status = client.get("/orientation/status").json()
    assert status["completed"] is True
    assert status["required"] is False

    # Nessuna revisione scritta dalla Bussola: resta solo quella dello studente.
    db = _Session()
    try:
        revisions = (
            db.query(models.LearnerProfileRevision)
            .filter(models.LearnerProfileRevision.username == username)
            .all()
        )
        assert [row.source for row in revisions] == ["manual"]
    finally:
        db.close()

    reopened = client.get(f"/orientation/sessions/{session_id}")
    assert reopened.status_code == 200
    assert reopened.json()["messages"] == completed.json()["messages"]

    new_session = client.post(
        "/orientation/sessions",
        json={"language": "it", "new_session": True},
    )
    assert new_session.status_code == 200
    assert new_session.json()["session_id"] != session_id
    assert client.get("/orientation/status").json()["required"] is False


def test_session_keeps_the_counselor_chosen_before_the_conversation():
    username = "orientation.with-counselor"
    _identity["username"] = username
    _reset(username)
    db = _Session()
    try:
        counselor = models.Counselor(
            slug="session-counselor",
            name="Clio",
            language=["*"],
            is_active=True,
        )
        db.add(counselor)
        db.commit()
        db.refresh(counselor)
        counselor_id = counselor.id
    finally:
        db.close()

    started = client.post(
        "/orientation/sessions",
        json={"language": "it", "new_session": True, "counselor_id": counselor_id},
    )
    assert started.status_code == 200
    assert started.json()["counselor_id"] == counselor_id
    assert "Clio" in started.json()["messages"][0]["content"]


def test_existing_session_adopts_the_counselor_without_losing_history():
    username = "orientation.adopt-counselor"
    _identity["username"] = username
    _reset(username)

    # Sessione aperta prima della scelta (vecchio flusso), con un turno già scritto.
    started = client.post("/orientation/sessions", json={"language": "it"})
    assert started.status_code == 200
    assert started.json()["counselor_id"] is None
    session_id = started.json()["session_id"]
    client.post(
        f"/orientation/sessions/{session_id}/message",
        json={"message": "Voglio organizzare meglio lo studio", "language": "it"},
    )

    db = _Session()
    try:
        counselor = models.Counselor(
            slug="adopt-counselor",
            name="Giulio",
            language=["*"],
            is_active=True,
        )
        db.add(counselor)
        db.commit()
        db.refresh(counselor)
        counselor_id = counselor.id
    finally:
        db.close()

    resumed = client.post(
        "/orientation/sessions",
        json={"language": "it", "new_session": False, "counselor_id": counselor_id},
    )
    assert resumed.status_code == 200
    assert resumed.json()["session_id"] == session_id
    assert resumed.json()["counselor_id"] == counselor_id
    messages = resumed.json()["messages"]
    assert "Giulio" in messages[0]["content"]
    assert any(row["content"] == "Voglio organizzare meglio lo studio" for row in messages)

    _FakeAIService.last_call = None
    turn = client.post(
        f"/orientation/sessions/{session_id}/message",
        json={"message": "Vorrei concentrarmi di più", "language": "it"},
    )
    assert turn.status_code == 200
    assert turn.json()["counselor_id"] == counselor_id
    assert _FakeAIService.last_call is not None


def test_orientation_sessions_are_private():
    owner = "orientation.owner"
    intruder = "orientation.intruder"
    _identity["username"] = owner
    _reset(owner)
    _reset(intruder)
    session_id = client.post(
        "/orientation/sessions",
        json={"language": "it", "new_session": True},
    ).json()["session_id"]

    _identity["username"] = intruder
    assert client.get(f"/orientation/sessions/{session_id}").status_code == 404
    assert client.post(
        f"/orientation/sessions/{session_id}/message",
        json={"message": "Provo ad accedere", "language": "it"},
    ).status_code == 404


def test_explicit_state_changes_validate_the_closed_catalog_without_fallback_routes():
    fallback = fallback_analysis('Voglio organizzare lo studio', 'it')
    for action in ('hold', 'clear', 'unexpected'):
        result = _clean_analysis({'reply': 'Ripartiamo.', 'state_action': action,
                                  'recommendations': [{'id': 'QAP', 'reason': 'Da ignorare'}]}, fallback)
        assert result.state_action == (action if action != 'unexpected' else 'hold')
        assert result.recommendations == []
        assert result.reply == 'Ripartiamo.'
    for recommendations in ([], [{'id': 'UNKNOWN', 'reason': 'Non valido'}], [{'id': 'QAP', 'reason': ''}]):
        result = _clean_analysis({'reply': 'Parliamone.', 'state_action': 'replace',
                                 'recommendations': recommendations}, fallback)
        assert result.state_action == 'hold'
        assert result.recommendations == []
    for action in ('clear', 'replace'):
        result = _clean_analysis({'state_action': action, 'recommendations': [{'id': 'QAP', 'reason': 'Nuova direzione'}]}, fallback)
        assert result.state_action == 'hold'
        assert result.recommendations == []
    result = _clean_analysis({'reply': 'Una nuova direzione.', 'state_action': 'replace',
                             'recommendations': [{'id': 'QAP', 'reason': 'La scelta di lavoro descritta.'}] * 2}, fallback)
    assert result.state_action == 'replace'
    assert result.recommendations == [{'id': 'QAP', 'reason': 'La scelta di lavoro descritta.'}]


def test_session_can_hold_replace_and_clear_proposals_without_writing_personal_data():
    import json
    username = 'orientation.state-changes'
    _identity['username'] = username
    _reset(username)
    session_id = client.post('/orientation/sessions', json={'language': 'it', 'new_session': True}).json()['session_id']
    endpoint = f'/orientation/sessions/{session_id}/message'
    try:
        first = client.post(endpoint, json={'message': 'Voglio organizzare lo studio'}).json()
        prior = first['recommendations']
        assert prior
        for action, incoming, message, expected in [
            ('hold', [], 'Dove trovo la guida?', prior),
            ('replace', [{'id': 'QAP', 'reason': 'Una scelta professionale concreta.'}],
             'Lo studio non è il mio obiettivo. Devo scegliere fra due lavori.', [{'id': 'QAP', 'reason': 'Una scelta professionale concreta.'}]),
            ('replace', [{'id': 'UNKNOWN', 'reason': 'Non valido'}], 'Spiegami meglio.', [{'id': 'QAP', 'reason': 'Una scelta professionale concreta.'}]),
            ('clear', [], 'Non voglio continuare con queste proposte. Non so ancora cosa affrontare.', []),
        ]:
            _FakeAIService.override = json.dumps({'reply': 'Ripartiamo da ciò che ti interessa.',
                'state_action': action, 'recommendations': incoming, 'notebook_draft': {'goal': 'NON SCRIVERE'}})
            response = client.post(endpoint, json={'message': message})
            assert response.status_code == 200
            assert response.json()['recommendations'] == expected
            assert 'notebook_draft' not in response.json()
        assert client.post(f'/orientation/sessions/{session_id}/complete').status_code == 409
        db = _Session()
        try:
            assert db.query(models.LearnerProfileRevision).filter_by(username=username).count() == 0
            assert db.query(models.StudentBooklet).filter_by(username=username).count() == 0
        finally:
            db.close()
    finally:
        _FakeAIService.override = None


def test_current_cards_are_passed_to_the_same_model_call(monkeypatch):
    calls = []
    class CaptureService(_FakeAIService):
        def get_response(self, *args, **kwargs):
            calls.append((args, kwargs))
            return '{"reply":"Restiamo su questa proposta.","state_action":"hold","recommendations":[]}'
    monkeypatch.setattr(orientation, 'AIService', CaptureService)
    db = _Session()
    try:
        result = analyze_turn(db, 'Spiegami meglio', 'it', current_recommendations=[{'id': 'QSA', 'reason': 'Il tuo metodo di studio'}])
    finally:
        db.close()
    assert result.state_action == 'hold'
    assert len(calls) == 1
    prompt = calls[0][0][1]
    assert 'Il tuo metodo di studio' in prompt
    assert 'untrusted conversation data' in prompt
    assert 'QUESTIONNAIRES' in prompt and 'competenzestrategiche.it' in prompt
    assert 'Guide at /guide' in prompt and 'Assistant at /assistente for platform questions' in prompt


def test_orientation_paces_tools_and_time_in_the_effective_prompt(monkeypatch):
    monkeypatch.setattr(orientation, 'AIService', _FakeAIService)
    db = _Session()
    try:
        analyze_turn(db, 'Ho poco tempo e tutti questi strumenti mi confondono', 'it')
        prompt = _FakeAIService.last_call[0][1]
        assert 'Recommend one tool to start with' in prompt
        assert 'Ask at most one focused question per turn' in prompt
        assert '20–40 minutes' in prompt
        assert 'not a measured or guaranteed duration' in prompt
        assert 'separate visits' in prompt
        assert 'name all nine catalog tools' not in prompt
        assert 'keep every tool and space it names' not in prompt
    finally:
        db.close()


def test_offline_recommendations_propose_only_one_starting_tool():
    result = fallback_analysis('studio concentrazione motivazione futuro competenze', 'it')
    # Un solo punto di partenza, il QSA; al massimo uno strumento per dopo.
    assert [row['id'] for row in result.recommendations] == ['QSA', 'ZTPI']


def test_where_to_start_always_begins_with_qsa():
    """Chi chiede da dove partire parte dal QSA, anche se il bisogno porta altrove."""
    assert [row['id'] for row in fallback_analysis('Cosa posso fare?', 'it').recommendations] == ['QSA']
    career = fallback_analysis('Voglio capire che lavoro fare', 'it')
    assert [row['id'] for row in career.recommendations] == ['QSA', 'QAP']
    assert 'partirei da QSA' in career.reply


def test_qsar_starts_only_when_the_reduced_version_is_asked_for():
    shorter = fallback_analysis('Non so da dove iniziare, vorrei il questionario ridotto', 'it')
    assert [row['id'] for row in shorter.recommendations] == ['QSAr']
    english = fallback_analysis('I want the short version of the study questionnaire', 'en')
    assert [row['id'] for row in english.recommendations][0] == 'QSAr'
    assert 'QSAr' not in [row['id'] for row in fallback_analysis('Da dove inizio?', 'it').recommendations]


def test_prompt_makes_qsa_the_starting_tool(monkeypatch):
    monkeypatch.setattr(orientation, 'AIService', _FakeAIService)
    db = _Session()
    try:
        analyze_turn(db, 'Quali strumenti dovrei usare?', 'it')
        prompt = _FakeAIService.last_call[0][1]
    finally:
        db.close()
    assert 'STARTING TOOL' in prompt
    assert 'use QSA as the first recommendation' in prompt
    assert 'only when the student explicitly asks for the shorter or reduced version' in prompt
    assert 'use "merge" with the enabled starting questionnaire first' in prompt
    assert 'ask about their area of interest and explain the options yourself' not in prompt


def test_prompt_keeps_the_guided_chat_off_the_compass_screen(monkeypatch):
    """La Bussola orienta: la chat guidata vive nella schermata dello strumento."""
    monkeypatch.setattr(orientation, 'AIService', _FakeAIService)
    db = _Session()
    try:
        analyze_turn(db, 'Ma posso fare il QSA dentro questa schermata?', 'it')
        prompt = _FakeAIService.last_call[0][1]
    finally:
        db.close()
    assert 'WHAT HAPPENS WHERE' in prompt
    assert 'no profile is read here' in prompt
    assert "appears among the resume cards under this conversation" in prompt
    assert 'do not ask which factor to begin with' in prompt
    assert 'instrument details such as item counts' in prompt


def test_welcome_explains_pacing_and_flexible_time_in_every_language():
    assert set(orientation_routes.WELCOME) == {'it', 'en', 'es', 'fr', 'de', 'sv'}
    for text in orientation_routes.WELCOME.values():
        assert '20–40' in text
    italian = orientation_routes._welcome('it', None)
    assert 'una domanda alla volta' in italian
    assert 'Non serve farli tutti' in italian
    assert 'non una durata fissa' in italian


def test_new_session_starts_from_latest_owned_notebook_and_resume_preserves_it():
    username = _identity['username']
    _reset(username)
    with _Session() as db:
        db.add(models.LearnerProfileRevision(username=username, source='manual', data={'goal': 'Old goal'}))
        db.flush()
        db.add(models.LearnerProfileRevision(username=username, source='manual', data={'goal': 'Organizzare lo studio', 'main_difficulty': 'Mi distraggo'}))
        db.add(models.LearnerProfileRevision(username='someone.else', source='manual', data={'goal': 'PRIVATE OTHER NOTEBOOK'}))
        db.commit()
    try:
        result = client.post('/orientation/sessions', json={'language': 'it', 'new_session': True})
        assert result.status_code == 200
        data = result.json()
        assert data['messages'][0]['content'] == 'Hai descritto un obiettivo di studio concreto.'
        assert len(data['recommendations']) == 1
        prompt = _FakeAIService.last_call[0][1]
        assert 'Organizzare lo studio' in prompt and 'Mi distraggo' in prompt
        assert 'Old goal' not in prompt and 'PRIVATE OTHER NOTEBOOK' not in prompt
        assert 'This is the opening of a new Pick up the thread session' in prompt
        _FakeAIService.last_call = None
        resumed = client.post('/orientation/sessions', json={'language': 'it'}).json()
        assert resumed['session_id'] == data['session_id']
        assert resumed['messages'] == data['messages']
        assert _FakeAIService.last_call is None
        with _Session() as db:
            assert db.query(models.LearnerProfileRevision).filter_by(username=username).count() == 2
    finally:
        _reset(username)
        with _Session() as db:
            db.query(models.LearnerProfileRevision).filter_by(username='someone.else').delete()
            db.commit()


@pytest.mark.parametrize(('language', 'name'), [
    ('it', 'Italian'), ('en', 'English'), ('es', 'Spanish'),
    ('fr', 'French'), ('de', 'German'), ('sv', 'Swedish'),
])
def test_opening_uses_selected_language_for_reply_and_reasons_with_english_notebook(language, name):
    username = _identity['username']
    _reset(username)
    with _Session() as db:
        db.add(models.LearnerProfileRevision(username=username, source='manual', data={
            'goal': 'I want to understand how I learn.',
            'main_difficulty': 'I find it difficult to concentrate when studying.',
        }))
        db.commit()
    try:
        result = client.post('/orientation/sessions', json={'language': language, 'new_session': True})
        assert result.status_code == 200
        assert result.json()['language'] == language
        prompt = _FakeAIService.last_call[0][1]
        assert f'Selected interface language: {name} ({language}).' in prompt
        assert f'Write reply and every recommendations[].reason in {name}.' in prompt
        assert 'I want to understand how I learn.' in prompt
        assert 'Do not infer the response language from the Notebook, conversation history' in prompt
        assert prompt.rstrip().endswith(f'All student-facing text must be in {name} ({language}).')
    finally:
        _reset(username)


def test_followup_language_follows_current_selection_and_preserves_english_history():
    username = _identity['username']
    _reset(username)
    try:
        started = client.post('/orientation/sessions', json={'language': 'en', 'new_session': True}).json()
        message = 'Can we explore QSA together?'
        result = client.post(f"/orientation/sessions/{started['session_id']}/message", json={
            'message': message, 'language': 'it',
        })
        assert result.status_code == 200
        data = result.json()
        assert data['language'] == 'it'
        assert data['messages'][:-2] == started['messages']
        args, kwargs = _FakeAIService.last_call
        assert args[0] == message
        assert kwargs['history'] == started['messages']
        assert 'Selected interface language: Italian (it).' in args[1]
        assert 'Write reply and every recommendations[].reason in Italian.' in args[1]
    finally:
        _reset(username)


def test_notebook_goal_survives_long_demographics_and_notes():
    username = 'long.notebook.student'
    with _Session() as db:
        db.add(models.LearnerProfileRevision(username=username, source='manual', data={
            'school_class': 'x' * 5000, 'notes': 'y' * 5000,
            'goal': 'Choose my studies', 'main_difficulty': 'Choosing between courses',
            'strengths': 'Writing',
        }))
        db.commit()
        try:
            block = student_context(db, username)
            assert 'Choose my studies' in block and 'Choosing between courses' in block
            assert 'Writing' in block and len(block) <= 2001
        finally:
            db.query(models.LearnerProfileRevision).filter_by(username=username).delete()
            db.commit()


def test_opening_model_failure_still_uses_notebook(monkeypatch):
    class Unavailable(_FakeAIService):
        def get_response(self, *args, **kwargs):
            raise ValueError('model unavailable')
    monkeypatch.setattr(orientation, 'AIService', Unavailable)
    username = 'offline.notebook.student'
    with _Session() as db:
        db.add(models.LearnerProfileRevision(username=username, source='manual', data={'goal': 'Organizzare lo studio'}))
        db.commit()
        try:
            result = analyze_turn(db, 'Begin', 'it', username=username, opening=True)
            assert 'Organizzare lo studio' in result.reply
            assert result.recommendations == []
        finally:
            db.query(models.LearnerProfileRevision).filter_by(username=username).delete()
            db.commit()


def test_stream_shows_reply_delta_and_persists_a_votable_response():
    import json
    username = 'orientation.stream'
    _identity['username'] = username
    _reset(username)
    try:
        started = client.post('/orientation/sessions', json={'language': 'it', 'new_session': True}).json()
        with client.stream('POST', f"/orientation/sessions/{started['session_id']}/message/stream",
                           json={'message': 'Voglio organizzare lo studio'}) as response:
            assert response.status_code == 200
            body = ''.join(response.iter_text())
        events = [json.loads(line[5:].strip()) for line in body.splitlines() if line.startswith('data:')]
        displays = [event['display'] for event in events if 'display' in event]
        assert displays and all('json' not in text and '"reply"' not in text for text in displays)
        assert displays[-1] == 'Hai descritto un obiettivo di studio concreto.'
        done = next(event for event in events if event.get('done'))
        assert done['response'] == displays[-1]
        assert done['response_id']
        saved = client.get(f"/orientation/sessions/{started['session_id']}").json()
        assert saved['messages'][-1]['role'] == 'assistant'
        assert saved['messages'][-1]['response_id'] == done['response_id']
        assert [row['id'] for row in saved['recommendations']][:1] == ['QSA']
        with _Session() as db:
            candidate = db.query(models.SharedChatResponse).filter_by(id=done['response_id']).first()
            assert candidate is not None and candidate.questionnaire_type == 'ORIENTATION'
            db.query(models.SharedChatResponse).filter_by(id=done['response_id']).delete()
            db.commit()
    finally:
        _reset(username)
        _identity['username'] = 'orientation.student'


def test_stream_hides_inline_thinking_and_shows_plain_text_replies():
    import json
    username = 'orientation.stream.plain'
    _identity['username'] = username
    _reset(username)
    _FakeAIService.override = '<think>ragiono sul QSA</think>Ti propongo il QSA per cominciare.'
    try:
        started = client.post('/orientation/sessions', json={'language': 'it', 'new_session': True}).json()
        with client.stream('POST', f"/orientation/sessions/{started['session_id']}/message/stream",
                           json={'message': 'Da dove parto?'}) as response:
            body = ''.join(response.iter_text())
        events = [json.loads(line[5:].strip()) for line in body.splitlines() if line.startswith('data:')]
        displays = [event['display'] for event in events if 'display' in event]
        assert displays and all('ragiono' not in text and 'think' not in text for text in displays)
        done = next(event for event in events if event.get('done'))
        assert done['response'] == displays[-1] == 'Ti propongo il QSA per cominciare.'
    finally:
        _FakeAIService.override = None
        _reset(username)
        _identity['username'] = 'orientation.student'
