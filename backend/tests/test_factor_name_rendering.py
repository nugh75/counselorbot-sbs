"""Nomi dei fattori nel testo che lo studente legge (chat simulate 2026-12-06).

- «Nome (Nome)»: il modello scrive «Nome (A1)», l'annotazione mette il nome nella
  parentesi e il render sostituisce il codice → nome ripetuto (27% delle risposte).
- QPCS/QPCC/QAP: sigle come «S1» o «AD3» restavano a vista (nessun render).
"""
from backend.ai_service import AIError, failure_kind
from backend.chat_logic import (
    _annotate_qsa_factor_codes,
    _render_qsa_factor_labels,
    _student_visible_response,
    reflective_empty_fallback,
    render_factor_names,
)


def visible_qsa(text: str) -> str:
    return _render_qsa_factor_labels(_annotate_qsa_factor_codes(text, "it"), "it")


def test_name_followed_by_code_is_not_doubled():
    assert visible_qsa("Ansietà di base (A1): 7/9") == "Ansietà di base: 7/9"
    assert visible_qsa("La tua **Ansietà di base** (A1) è alta.") == "La tua **Ansietà di base** è alta."


def test_code_with_name_still_becomes_the_name():
    assert visible_qsa("A1 (Ansietà di base) alta") == "Ansietà di base alta"
    assert visible_qsa("il motore della tua Ansietà di base") == "il motore della tua Ansietà di base"


def test_doubled_name_written_by_the_model_collapses():
    assert render_factor_names("Volizione (Volizione) bassa", {"C6": "Volizione"}) == "Volizione bassa"


QPCS = {"S1": "Gestire le emozioni", "S2": "Competenza comunicativa"}
QAP = {"AD1": "Orientamento al futuro", "A1": "Altro"}


def test_competence_codes_become_names():
    assert render_factor_names("| S1 | 3/9 |", QPCS) == "| Gestire le emozioni | 3/9 |"
    assert render_factor_names("La tua autovalutazione (S1: 3/9)", QPCS) == "La tua autovalutazione (Gestire le emozioni: 3/9)"
    assert render_factor_names("Gestire le emozioni (S1) è un'area", QPCS) == "Gestire le emozioni è un'area"


def test_longer_codes_first():
    assert render_factor_names("AD1 e A1", QAP) == "Orientamento al futuro e Altro"


def test_codes_inside_words_stay():
    assert render_factor_names("S12 e AS1", QPCS) == "S12 e AS1"


def test_student_visible_response_renders_competence_names_only_when_given():
    assert _student_visible_response("Partiamo da S1.", "QPCS", "it", False, factor_names=QPCS) == "Partiamo da Gestire le emozioni."
    assert _student_visible_response("Partiamo da S1.", "QPCS", "it", False) == "Partiamo da S1."
    assert _student_visible_response("Partiamo da S1.", "RIASEC", "it", False, factor_names=QPCS) == "Partiamo da S1."


def test_fallback_names_the_step_without_ordinal_or_double_dot():
    text = reflective_empty_fallback("3. Elaborazione e Org.", "it", is_entry=True)
    assert "su Elaborazione e Org." in text
    assert "3." not in text and ".." not in text
    assert reflective_empty_fallback("0. Patto di collaborazione", "it", is_entry=True).startswith("Benvenuto/a.")


class ReadTimeout(Exception):
    pass


class Upstream(Exception):
    status_code = 502


def test_failure_kind_is_a_fixed_category():
    assert failure_kind(AIError("Il modello ha restituito una risposta vuota")) == "empty"
    assert failure_kind(AIError("The model reached its output token limit before completing the response.")) == "output_limit"
    try:
        try:
            raise ReadTimeout("contenuto riservato")
        except ReadTimeout as exc:
            raise AIError("Errore AI (ollama/x): ReadTimeout") from exc
    except AIError as wrapped:
        assert failure_kind(wrapped) == "timeout"
    try:
        try:
            raise Upstream("dati")
        except Upstream as exc:
            raise AIError("x") from exc
    except AIError as wrapped:
        assert failure_kind(wrapped) == "http_502"
