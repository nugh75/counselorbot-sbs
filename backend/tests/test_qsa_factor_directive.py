"""Regression test — direttiva QSA/QSAr a tabella per-fattore.

Blocca il bug per cui un modello piccolo leggeva un fattore INVERTITO ad alto
punteggio (es. A5=9) come "Forza" invece di "Area di crescita": la direttiva
ora pre-risolve l'inversione per fattore (ogni riga porta gia le bande giuste),
quindi il modello non deve piu decidere nulla.

Test PURO: nessuna rete, nessun DB. Esercita solo `_apply_qsa_factor_directive`,
una funzione senza I/O. L'import di `backend.chat_logic` tira pero le dipendenze
del modulo, quindi va eseguito nello stesso ambiente dell'app:

Eseguibile senza pytest:
    docker exec counselorbot_backend python -m backend.tests.test_qsa_factor_directive
Con pytest:
    pytest backend/tests/test_qsa_factor_directive.py
"""
import os
import re

# Stesse guardie dello smoke test: evitano side-effect (traduzioni async, sync
# admin->contatti) al semplice import del modulo applicativo.
os.environ.setdefault("COUNSELOR_TRANSLATE_DISABLED", "1")
os.environ.setdefault("ADMIN_SYNC_DISABLED", "1")

from backend.chat_logic import (
    apply_advice_retrieval_policy,
    _annotate_qsa_factor_codes,
    _apply_advice_distribution_directive,
    _apply_follow_up_advice_directive,
    _apply_current_step_score_profile_directive,
    _apply_qsa_factor_directive,
    _conversational_retrieval_tail,
    _default_certified_strategy_limit,
    _ensure_required_qsa_factor_codes,
    _extract_factor_codes,
    _is_conversational_mode,
    _sanitize_qsa_inverted_wording,
    _qsa_assessment_labels,
    _qsa_factor_names,
    _render_qsa_factor_labels,
    _student_visible_response,
    _step_allows_practical_advice,
    step_has_improvement_target,
    _QSA_INVERTED_CODES,
    _QSAR_INVERTED_CODES,
)
from backend.memory_service import session_memory
from backend.prompt_config import (
    DEFAULT_GUIDED_STEPS,
    DEFAULT_QSAR_GUIDED_STEPS,
    DEFAULT_SYSTEM_PROMPT_FACTOR_QA,
    DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR_QA,
    DEFAULT_SYSTEM_PROMPT_SECOND_LEVEL,
    DEFAULT_SYSTEM_PROMPT_QSAR_SECOND_LEVEL,
    FACTOR_INTERPLAY_SENTINEL,
    LEGACY_SECOND_LEVEL_METHOD,
    QA_DEPTH_SENTINEL,
    SECOND_LEVEL_METHOD_SENTINEL,
    SECOND_LEVEL_METHOD_TEXT,
    SYNTHESIS_ADVICE_SENTINEL,
)


def _row(code: str, name: str, lbl: dict, inverted: bool) -> str:
    if inverted:
        bands = f"1-3 = {lbl['strength']} · 4-6 = {lbl['normal']} · 7-9 = {lbl['growth']}"
    else:
        bands = f"1-3 = {lbl['growth']} · 4-6 = {lbl['adequate']} · 7-9 = {lbl['strength']}"
    return f"- {code} ({name}): {bands}"


def test_non_strategy_questionnaire_unchanged():
    assert _apply_qsa_factor_directive("BASE", "ZTPI", "it") == "BASE"
    assert _apply_qsa_factor_directive("BASE", "", "it") == "BASE"


def test_qsa_table_and_no_leak_markers():
    out = _apply_qsa_factor_directive("BASE", "QSA", "it")
    # Il system prompt originale e preservato e la sezione codice+nome resta.
    assert out.startswith("BASE")
    assert "[FACTOR LABELS]" in out
    # Nuova sezione tabellare; vecchia logica a liste e marker interno spariti.
    assert "[INTERPRETATION TABLE]" in out
    assert "[CURRENT FACTOR SCOPE]" in out
    assert "[INVERTED FACTORS]" not in out
    assert "[INVERTED]" not in out  # marker mai mostrato allo studente


def test_qsa_every_factor_has_correct_band_row():
    lbl = _qsa_assessment_labels("it")
    names = _qsa_factor_names("it", "QSA")
    out = _apply_qsa_factor_directive("BASE", "QSA", "it")
    for code, name in names.items():
        inverted = code in _QSA_INVERTED_CODES
        assert _row(code, name, lbl, inverted) in out, f"riga errata per {code}"


def test_qsa_factor_directive_scopes_rows_to_current_step():
    out = _apply_qsa_factor_directive("BASE", "QSA", "it", {"C1", "C2", "C3", "C4", "C5", "C6", "C7"})
    assert "C1 (Strategie elaborative)" in out
    assert "C7 (Autointerrogazione)" in out
    assert "A1 (Ansietà di base)" not in out
    assert "A7 (Interferenze emotive)" not in out
    # P1.1: con allowed_codes valorizzato, [CURRENT FACTOR SCOPE] sparisce;
    # lo scope è dichiarato una sola volta da [CURRENT STEP FACTORS].
    assert "[CURRENT FACTOR SCOPE]" not in out


def test_qsa_a5_is_growth_at_high_score():
    # Regressione esplicita del bug: A5=9 deve essere Area di crescita, non Forza.
    out = _apply_qsa_factor_directive("BASE", "QSA", "it")
    assert "- A5 (Mancanza di perseveranza): 1-3 = Forza · 4-6 = Normale · 7-9 = Area di crescita" in out
    assert "A5 (Mancanza di perseveranza): 1-3 = Area di crescita" not in out


def test_current_step_score_profile_marks_targets_and_resources():
    scores = "\n".join([
        "PROFILO QSA DELLO STUDENTE:",
        "- A2: 6/9",
        "- A5: 3/9",
        "- A6: 3/9",
    ])
    out = _apply_current_step_score_profile_directive("BASE", "QSA", "it", scores, {"A2", "A5", "A6"}, include_advice=True)
    assert "[CURRENT STEP SCORE PROFILE]" in out
    assert "A5 (Mancanza di perseveranza): 3/9 = Forza" in out
    assert "A6 (Percezione di competenza): 3/9 = Area di crescita" in out
    assert "Primary improvement targets: A6 (Percezione di competenza)" in out
    assert "Strength/resource factors: A5 (Mancanza di perseveranza)" in out
    assert "Azione prioritaria" in out


def test_qsar_inverted_codes_use_inverted_bands():
    lbl = _qsa_assessment_labels("it")
    names = _qsa_factor_names("it", "QSAR")
    out = _apply_qsa_factor_directive("BASE", "QSAR", "it")
    assert "[INTERPRETATION TABLE]" in out
    for code, name in names.items():
        inverted = code in _QSAR_INVERTED_CODES
        assert _row(code, name, lbl, inverted) in out, f"riga errata per {code}"


def test_annotate_does_not_duplicate_name():
    # Bug storico: il modello scrive "codice nome" senza parentesi e l'annotazione
    # ci infilava di nuovo il nome → "A6 (Percezione di competenza) Percezione di competenza".
    out = _annotate_qsa_factor_codes("C1 Strategie elaborative 7/9 Forza", "it")
    assert out.startswith("C1 (Strategie elaborative) 7/9"), out
    assert out.count("Strategie elaborative") == 1, out

    out = _annotate_qsa_factor_codes("A6: Percezione di competenza è bassa", "it")
    assert out.startswith("A6 (Percezione di competenza) è bassa"), out
    assert out.count("Percezione di competenza") == 1, out


def test_annotate_names_each_factor_once_per_reply():
    """Un messaggio di produzione arrivava a 42 nomi completi, lo stesso codice
    ripetuto per esteso dodici volte. Il nome serve al primo incontro; dopo, il
    codice basta e la risposta smette di sembrare un modulo."""
    out = _annotate_qsa_factor_codes("A5 a 9: A5 indebolisce A2, e A2 regge. A5 resta la leva.", "it")
    assert out.count("Mancanza di perseveranza") == 1, out
    assert out.count("Volizione") == 1, out
    assert out.startswith("A5 (Mancanza di perseveranza) a 9"), out
    assert out.endswith("A5 resta la leva."), out


def test_annotate_collapses_the_models_own_repetitions():
    out = _annotate_qsa_factor_codes(
        "C1 (Strategie elaborative) sostiene C1 (Strategie elaborative) e C1 (Strategie elaborative).", "it")
    assert out.count("Strategie elaborative") == 1, out
    assert out.count("C1") == 3, out


def test_annotate_collapses_model_side_duplication():
    # Il modello stesso ha gia prodotto "(nome) nome": va collassato.
    out = _annotate_qsa_factor_codes("C1 (Strategie elaborative) Strategie elaborative 7/9", "it")
    assert out.count("Strategie elaborative") == 1, out


def test_annotate_bare_code_still_annotated():
    out = _annotate_qsa_factor_codes("il C2 va bene", "it")
    assert out == "il C2 (Autoregolazione) va bene", out


def test_annotate_bare_factor_name_gets_first_code_for_coverage():
    out = _annotate_qsa_factor_codes("La Disponibilità alla collaborazione è una risorsa.", "it")
    assert "C4 (Disponibilità alla collaborazione)" in out, out
    assert out.count("C4 (Disponibilità alla collaborazione)") == 1, out


def test_annotate_common_factor_alias_gets_code_for_coverage():
    out = _annotate_qsa_factor_codes("Il tuo livello di disponibilità a collaborare è adeguato.", "it")
    assert "C4 (Disponibilità alla collaborazione)" in out, out


def test_sanitize_inverted_wording_for_a5_strength_phrase():
    out = _sanitize_qsa_inverted_wording("La tua mancanza di perseveranza è una forza.", "it", "QSA")
    assert "buona tenuta" in out, out
    assert "mancanza di perseveranza è una forza" not in out.lower(), out
    out = _sanitize_qsa_inverted_wording("La mancanza di perseveranza è bassa.", "it", "QSA")
    assert "basso livello di mancanza di perseveranza indica una buona tenuta" in out, out


def test_ensure_required_factor_codes_adds_scope_prefix():
    out = _ensure_required_qsa_factor_codes(
        "La collaborazione può essere strutturata meglio.",
        "QSA",
        "it",
        {"C4"},
    )
    assert out.startswith("Fattori trattati: C4 (Disponibilità alla collaborazione)"), out


def test_annotate_idempotent_on_correct_form():
    out = _annotate_qsa_factor_codes("C1 (Strategie elaborative): 7/9", "it")
    assert out.count("Strategie elaborative") == 1, out
    assert "C1 (Strategie elaborative)" in out, out


def test_annotate_c5_canonical_name():
    out = _annotate_qsa_factor_codes("C5 7/9", "it")
    assert "C5 (Uso di organizzatori semantici)" in out, out


def test_second_level_defaults_require_factor_interplay():
    # I default di secondo livello devono imporre la sintesi tra fattori, non solo
    # l'analisi uno-per-uno (flag poca-connessione della batteria).
    for prompt in (DEFAULT_SYSTEM_PROMPT_SECOND_LEVEL, DEFAULT_SYSTEM_PROMPT_QSAR_SECOND_LEVEL):
        assert FACTOR_INTERPLAY_SENTINEL in prompt, prompt
        assert "influence each other" in prompt, prompt


def test_second_level_defaults_require_method_directive():
    # Il metodo di secondo livello: ipotesi interpretativa PRIMA dei consigli
    # pratici, su entrambi i default QSA/QSAr (fase 3 dell'audit).
    for prompt in (DEFAULT_SYSTEM_PROMPT_SECOND_LEVEL, DEFAULT_SYSTEM_PROMPT_QSAR_SECOND_LEVEL):
        assert SECOND_LEVEL_METHOD_SENTINEL in prompt, prompt
        assert "interpretive hypothesis" in prompt, prompt


def test_second_level_method_does_not_dictate_the_closing_formula():
    # La parte sulla domanda e' stata rimossa da [SECOND-LEVEL METHOD] ed e' ora
    # interamente governata dal contratto di facilitazione (fase 3).
    # Non contiene piu' divieti di value-check o formule stereotipate.
    assert "matches their experience" not in SECOND_LEVEL_METHOD_TEXT
    assert LEGACY_SECOND_LEVEL_METHOD not in SECOND_LEVEL_METHOD_TEXT
    assert "Do not ask the student to confirm" not in SECOND_LEVEL_METHOD_TEXT
    assert "when it shows up" not in SECOND_LEVEL_METHOD_TEXT
    assert "taken together" not in SECOND_LEVEL_METHOD_TEXT
    assert "not from a fixed set of openers" not in SECOND_LEVEL_METHOD_TEXT
    assert "never reuse the opening or the frame" not in SECOND_LEVEL_METHOD_TEXT
    # Lo snapshot legacy deve restare riconoscibile dalla migrazione one-off:
    # se qualcuno lo riformatta, le righe DB personalizzate non vengono piu' toccate.
    assert LEGACY_SECOND_LEVEL_METHOD.startswith(SECOND_LEVEL_METHOD_SENTINEL)
    assert "matches their experience" in LEGACY_SECOND_LEVEL_METHOD


def _default_step_prompts(steps):
    return {s["id"]: s["prompt"] for s in steps}


def test_synthesis_step_covers_all_qsa_factors():
    # Lo step di sintesi integrata deve vedere tutti i 14 fattori QSA:
    # lo scoping per step deriva i codici dal prompt (range espansi).
    prompt = _default_step_prompts(DEFAULT_GUIDED_STEPS)["sl-synthesis"]
    codes = _extract_factor_codes(prompt)
    assert {f"C{n}" for n in range(1, 8)} <= codes
    assert {f"A{n}" for n in range(1, 8)} <= codes


def test_qsar_synthesis_step_covers_all_qsar_factors():
    # Il range regex non espande i codici con suffisso r: il prompt QSAr
    # deve elencarli esplicitamente, tutti e 8.
    prompt = _default_step_prompts(DEFAULT_QSAR_GUIDED_STEPS)["qsar-synthesis"]
    codes = _extract_factor_codes(prompt)
    assert {"C1R", "C2R", "C3R", "C4R", "A1R", "A2R", "A3R", "A4R"} <= codes


def test_synthesis_steps_do_not_introduce_new_advice():
    prompts = {
        **_default_step_prompts(DEFAULT_GUIDED_STEPS),
        **_default_step_prompts(DEFAULT_QSAR_GUIDED_STEPS),
    }
    for step_id in ("sl-synthesis", "qsar-synthesis"):
        # The veto is the turn contract's "Introduce no new practical action" (2026-12-04).
        assert SYNTHESIS_ADVICE_SENTINEL not in prompts[step_id]
        assert _step_allows_practical_advice("second-level", step_id) is False


def test_motivation_and_attribution_prompts_state_expected_patterns():
    # 3.3: simmetria attesa A2/A5; 3.5: aggancio locus of control <-> A6.
    prompts = _default_step_prompts(DEFAULT_GUIDED_STEPS)
    assert "symmetr" in prompts["sl-motivation"].lower()
    attribution = prompts["sl-attribution"]
    assert "A6" in attribution
    assert "locus of control" in attribution.lower()
    # A6 nel prompt allarga anche lo scope dello step (score profile incluso).
    assert "A6" in _extract_factor_codes(attribution)


def test_localization_uses_target_language_labels():
    # In spagnolo le bande devono uscire localizzate, non in italiano/inglese.
    lbl_es = _qsa_assessment_labels("es")
    out = _apply_qsa_factor_directive("BASE", "QSA", "es")
    assert lbl_es["growth"] in out  # "Área de mejora"
    assert "Area di crescita" not in out
    assert "Area for growth" not in out


# --- P0.1: gating consigli sugli step -------------------------------------

def test_step_allows_practical_advice():
    # factor / qsar-factor: interpretive-only, niente piano pratico
    assert _step_allows_practical_advice("factor") is False
    assert _step_allows_practical_advice("qsar-factor") is False
    assert _step_allows_practical_advice(None) is False
    assert _step_allows_practical_advice("") is False
    assert _step_allows_practical_advice("intro") is False
    # Passi di secondo livello e follow-up: analizzano; le strategie arrivano
    # nel passo «Strategie e consigli» (#749).
    assert _step_allows_practical_advice("second-level") is False
    assert _step_allows_practical_advice("qsar-second-level") is False
    assert _step_allows_practical_advice("factor-qa") is False
    assert _step_allows_practical_advice("qsar-factor-qa") is False
    # generic (chat libera e varianti qsar) e il passo strategie danno il piano pratico
    assert _step_allows_practical_advice("generic") is True
    assert _step_allows_practical_advice("qsar-generic") is True
    # case-insensitive + whitespace
    assert _step_allows_practical_advice("  Strategies  ") is True


def test_qa_defaults_require_depth_on_request():
    # I default QA devono imporre profondità su richiesta restando dentro le
    # regole di scope: scelta esplicita prima dell'approfondimento, un meccanismo
    # dal [KNOWLEDGE], un aspetto per volta e ritorno al percorso.
    # Le vecchie diciture "MECHANISM"/"example"/"micro-step" sono state
    # sostituite nella base dal testo attuale: l'aspettativa segue il prodotto.
    for prompt in (DEFAULT_SYSTEM_PROMPT_FACTOR_QA, DEFAULT_SYSTEM_PROMPT_QSAR_FACTOR_QA):
        assert QA_DEPTH_SENTINEL in prompt, prompt
        assert "one relevant mechanism from [KNOWLEDGE]" in prompt, prompt
        assert "let the student choose to stay with it or continue" in prompt, prompt
        assert "Explore one meaningful aspect at a time" in prompt, prompt
        assert "offer a return to the path" in prompt, prompt


def test_conversational_mode_detection():
    assert _is_conversational_mode("factor-qa") is True
    assert _is_conversational_mode(" QSAR-FACTOR-QA ") is True
    assert _is_conversational_mode("factor") is False
    assert _is_conversational_mode(None) is False


def test_certified_strategy_budget_is_distributed_across_steps():
    assert _default_certified_strategy_limit("second-level", "sl-motivation") == 0
    assert _default_certified_strategy_limit("qsar-second-level", "qsar-emotions") == 0
    assert _default_certified_strategy_limit("strategies", "sl-strategies") > 1
    assert _default_certified_strategy_limit("factor", "cognitive") == 0
    assert _default_certified_strategy_limit("factor-qa", "sl-motivation") == 0
    assert _default_certified_strategy_limit("second-level", "sl-synthesis") == 0


def test_non_advice_steps_disable_strategy_sources():
    enabled = {"approved_strategies": True, "certified_strategies": True, "knowledge": True}
    factor = apply_advice_retrieval_policy(enabled, "factor", "cognitive")
    follow_up = apply_advice_retrieval_policy(enabled, "factor-qa", "sl-motivation")
    thematic = apply_advice_retrieval_policy(enabled, "second-level", "sl-motivation")
    strategies = apply_advice_retrieval_policy(enabled, "strategies", "sl-strategies")
    assert factor["approved_strategies"] is False and factor["certified_strategies"] is False
    assert follow_up["approved_strategies"] is False and follow_up["certified_strategies"] is False
    assert thematic["approved_strategies"] is False and thematic["certified_strategies"] is False
    assert strategies["approved_strategies"] is True and strategies["certified_strategies"] is True


def test_advice_distribution_directive_is_binding_and_idempotent():
    out = _apply_advice_distribution_directive("BASE")
    assert "no fixed number per reply" in out
    assert "one concrete action for each factor" in out
    assert _apply_advice_distribution_directive(out) == out


def test_follow_up_cannot_introduce_another_recommendation():
    out = _apply_follow_up_advice_directive("BASE")
    assert "only practical recommendations already discussed" in out
    assert "Do not introduce a new strategy" in out
    assert _apply_follow_up_advice_directive(out) == out


def test_advice_requires_an_actual_improvement_target():
    assert step_has_improvement_target(
        "- C2: 2/9\n- C3: 2/9", "QSA", "it", {"C2", "C3"}
    ) is True
    assert step_has_improvement_target(
        "- C2: 6/9\n- C3: 2/9", "QSA", "it", {"C2", "C3"}
    ) is False


def test_conversational_retrieval_tail_uses_last_assistant_turn():
    session_id = "test-qa-tail-session"
    session_memory.clear(session_id)
    try:
        session_memory.record_interaction(
            session_id,
            user_message="analizza i miei fattori",
            transcript_user="analizza i miei fattori",
            bot_response="C6 (Difficoltà di concentrazione) alto: le distrazioni interrompono lo studio.",
            questionnaire_type="QSA",
        )
        tail = _conversational_retrieval_tail(session_id)
        assert "concentrazione" in tail.lower()
        # La coda è limitata: query di retrieval, non un secondo transcript.
        assert len(_conversational_retrieval_tail(session_id, max_chars=20)) <= 20
    finally:
        session_memory.clear(session_id)
    assert _conversational_retrieval_tail("") == ""


def _scores_for_profile():
    return "\n".join([
        "PROFILO QSA DELLO STUDENTE:",
        "- A2: 6/9",
        "- A5: 3/9",
        "- A6: 3/9",
    ])


def test_score_profile_factor_step_omits_advice_tail():
    # step factor: bande risolte SI, coda consiglio + heading rule NO
    out = _apply_current_step_score_profile_directive(
        "BASE", "QSA", "it", _scores_for_profile(), {"A2", "A5", "A6"}, include_advice=False
    )
    assert "[CURRENT STEP SCORE PROFILE]" in out
    assert "A5 (Mancanza di perseveranza): 3/9 = Forza" in out
    assert "A6 (Percezione di competenza): 3/9 = Area di crescita" in out
    # niente coda consiglio (era la contraddizione con il SECTION "advice deferred")
    assert "Practical advice must focus" not in out
    assert "Primary improvement targets" not in out
    assert "Azione da fare oggi" not in out


def test_score_profile_second_level_step_keeps_advice_tail():
    # step sl-*: coda consiglio + heading rule SI (regressione P0.1)
    out = _apply_current_step_score_profile_directive(
        "BASE", "QSA", "it", _scores_for_profile(), {"A2", "A5", "A6"}, include_advice=True
    )
    assert "[CURRENT STEP SCORE PROFILE]" in out
    assert "Primary improvement targets: A6 (Percezione di competenza)" in out
    assert "Practical advice must focus" in out
    assert "Azione prioritaria" in out
    assert "Azione da fare oggi" not in out
    assert "Azione da fare questa settimana" not in out


# --- P0.2: certified-advice fallback --------------------------------------

def test_certified_advice_fallback_to_approved_support_strategies():
    from backend.chat_logic import _apply_certified_advice_directive
    out = _apply_certified_advice_directive("BASE", "QSA")
    # il vecchio bavaglio "keep interpretive and omit" non deve esserci
    assert "keep the response interpretive and omit the practical plan" not in out
    # nuovo fallback: attingere dalle strategie di supporto approvate in KNOWLEDGE
    assert "approved support strategies in [KNOWLEDGE]" in out
    # resta il fallback chiuso: interpretive solo se manca anche quello
    assert "stay interpretive only if neither is available" in out
    # P1.1: bullet "keep advice scoped" rimosso (scope già dichiarato da [CURRENT STEP FACTORS])
    assert "keep advice scoped" not in out
    # Il vecchio schema oggi/settimana non deve riapparire: moltiplicava le azioni.
    assert "Azione da fare oggi" not in out
    assert "Azione da fare questa settimana" not in out


# --- P1.3: gestione invertiti, niente testo morto -------------------------

def test_factor_directive_footer_inverted_removed():
    # P1.3: il footer ridondante "For some factors a high score..." rimosso
    # (la risoluzione per-riga + "inversion already resolved" bastano)
    out = _apply_qsa_factor_directive("BASE", "QSA", "it", {"A2", "A5", "A6"})
    assert "For some factors a high score" not in out
    assert "never read 'high = strength' automatically" not in out


def test_score_profile_inverted_note_conditional_on_scope():
    scores = _scores_for_profile()  # A2, A5, A6 — A5 e' invertito
    # scope con A5 → nota invertiti presente, esempio A5 presente
    out_a5 = _apply_current_step_score_profile_directive(
        "BASE", "QSA", "it", scores, {"A2", "A5", "A6"}, include_advice=True
    )
    assert "For inverted factors" in out_a5
    assert "lack of perseverance is a strength" in out_a5
    # scope senza A5 (solo fattori non invertiti) → nota assente, niente testo morto
    scores_no_a5 = "\n".join([
        "PROFILO QSA DELLO STUDENTE:",
        "- A2: 6/9",
        "- A6: 3/9",
    ])
    out_no_a5 = _apply_current_step_score_profile_directive(
        "BASE", "QSA", "it", scores_no_a5, {"A2", "A6"}, include_advice=True
    )
    assert "For inverted factors" not in out_no_a5
    assert "lack of perseverance is a strength" not in out_no_a5


def test_ztpi_score_profile_resolves_zone():
    scores = "PROFILO ZTPI DELLO STUDENTE:\n- T1: 7/9"
    out = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", scores, {"T1"}, include_advice=False)
    assert "[CURRENT STEP SCORE PROFILE]" in out
    assert "T1 (Passato Negativo): 7/9 = Area di crescita" in out
    assert "non-dramatising" in out
    # Zone: 3 = in linea (ideale 2-4), 5 = vicino (near 1-5)
    out_in = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "- T1: 3/9", {"T1"}, include_advice=False)
    assert "T1 (Passato Negativo): 3/9 = In linea con il profilo equilibrato" in out_in
    out_close = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "- T1: 5/9", {"T1"}, include_advice=False)
    assert "T1 (Passato Negativo): 5/9 = Vicino al profilo equilibrato" in out_close


def test_competence_score_profile_resolves_labels_in_the_answer_language():
    # QPCS/QPCC/QAP non ricevevano nessun blocco punteggi: le etichette le
    # dettava il prompt, in inglese, e uscivano cosi' dentro risposte italiane.
    from backend.chat_logic import _COMPETENCE_IT_FACTOR_NAMES, _apply_competence_step_profile_directive

    scores = "PROFILO QPCS DELLO STUDENTE:\n- S1: 2/9\n- S2: 5/9\n- S5: 8/9"
    out = _apply_competence_step_profile_directive(
        "BASE", "QPCS", "it", scores, set(), _COMPETENCE_IT_FACTOR_NAMES["QPCS"])
    assert "- S1 (Gestione delle emozioni): 2/9 = Un fattore su cui lavorare" in out
    # I nomi sono testo che lo studente legge: accenti veri, non apostrofi.
    assert _COMPETENCE_IT_FACTOR_NAMES["QPCS"]["S3"] == "Volontà e perseveranza"
    assert "- S2 (Competenza comunicativa): 5/9 = Buono" in out
    assert "- S5 (Fiducia e progetto di vita): 8/9 = Un tuo punto di forza" in out
    # Le etichette QSA restano fuori: questi strumenti le vietano da sempre.
    assert "Adeguato" not in out and "Forza:" not in out

    english = _apply_competence_step_profile_directive(
        "BASE", "QAP", "en", "- AD1: 7/9", set(), {"AD1": "Concern"})
    assert "- AD1 (Concern): 7/9 = Your strength" in english

    # Fuori dai tre strumenti il blocco non si aggiunge.
    assert _apply_competence_step_profile_directive("BASE", "QSA", "it", "- C1: 5/9", set(), {}) == "BASE"


def test_competence_factor_names_fall_back_to_the_catalog_for_other_languages():
    # L'italiano non esiste nel catalogo (gli originali stanno sul sito esterno):
    # viene dalla mappa in codice, il resto dalle righe `factors`.
    from backend.chat_logic import competence_factor_names

    class _Factor:
        def __init__(self, code, labels):
            self.code = code
            self.label_i18n = labels

    class _Query:
        def __init__(self, rows): self.rows = rows
        def filter(self, *a, **k): return self
        def order_by(self, *a, **k): return self
        def all(self): return self.rows

    class _Db:
        def __init__(self, rows): self.rows = rows
        def query(self, *a, **k): return _Query(self.rows)

    db = _Db([_Factor("S1", {"en": "Managing emotions", "fr": "Gestion des émotions"})])
    assert competence_factor_names(db, "QPCS", "it")["S1"] == "Gestione delle emozioni"
    assert competence_factor_names(db, "QPCS", "fr")["S1"] == "Gestion des émotions"
    # Lingua senza etichetta: resta il codice, mai un misto di lingue.
    assert competence_factor_names(db, "QPCS", "sv")["S1"] == "S1"
    assert competence_factor_names(db, "QSA", "it") == {}


def test_ztpi_score_profile_marks_the_side_of_the_balanced_range():
    # Lo step finale deve dire se un fattore sta sotto o sopra il profilo
    # equilibrato: la direzione arriva risolta, cosi' i prompt non devono
    # portarsi dietro le bande numeriche per farla ricalcolare al modello.
    above = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "- T1: 7/9", {"T1"}, include_advice=False)
    assert "7/9 = Area di crescita [internal: above the balanced range]" in above
    below = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "- T5: 2/9", {"T5"}, include_advice=False)
    assert "2/9 = Area di crescita [internal: below the balanced range]" in below
    inside = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "- T1: 3/9", {"T1"}, include_advice=False)
    assert "[internal: inside the balanced range]" in inside
    # La direzione e' materiale interno: il blocco deve dirlo.
    assert "do not repeat it, and never name ranges" in above


def test_ztpi_prompts_do_not_carry_the_bands_any_more():
    # Le bande vivono in _ZTPI_BANDS e arrivano risolte nel blocco iniettato:
    # ripeterle nei prompt significava dare al modello di che contraddirle.
    from backend.prompt_config import (
        DEFAULT_SYSTEM_PROMPT_ZTPI_BTP,
        DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR,
        DEFAULT_ZTPI_GUIDED_STEPS,
    )

    texts = [DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR, DEFAULT_SYSTEM_PROMPT_ZTPI_BTP]
    texts += [step["prompt"] for step in DEFAULT_ZTPI_GUIDED_STEPS]
    for text in texts:
        assert "ideal 2-4" not in text, text[:80]
        assert "DBTP references" not in text, text[:80]
        assert "proportional conversion" not in text, text[:80]
    assert "[CURRENT STEP SCORE PROFILE]" in DEFAULT_SYSTEM_PROMPT_ZTPI_FACTOR
    assert "[CURRENT STEP SCORE PROFILE]" in DEFAULT_SYSTEM_PROMPT_ZTPI_BTP


def test_ztpi_score_profile_scopes_to_allowed_codes():
    scores = "- T1: 7/9\n- T2: 6/9\n- T4: 2/9"
    out = _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", scores, {"T4"}, include_advice=False)
    assert "T4 (Presente Fatalistico): 2/9 = In linea con il profilo equilibrato" in out
    assert "T1" not in out
    # Nessun punteggio in scope -> prompt invariato
    assert _apply_current_step_score_profile_directive("BASE", "ZTPI", "it", "", {"T1"}, include_advice=False) == "BASE"


def test_rag_filter_drops_other_instrument_chunks():
    from backend.chat_logic import _filter_rag_results_by_instrument

    results = [
        {"title": "QPCS it", "source": "questionari/strumenti/QPCS_it.pdf", "text": "1 2 3 4"},
        {"title": "Guida 2019", "source": "fonti/Guida_2019.pdf", "text": "I sette fattori affettivi del QSA sono A1..A7."},
        {"title": "Guida 2019", "source": "fonti/Guida_2019.pdf", "text": "Le competenze strategiche aiutano lo studio."},
        {"title": "Guida 2019", "source": "fonti/Guida_2019.pdf", "text": "Il QSA e il QPCS condividono la scala stanine."},
    ]
    # Step QSA: cade solo il chunk QPCS-only; il misto QSA+QPCS resta.
    kept = _filter_rag_results_by_instrument(results, "QSA")
    assert [r["title"] for r in kept] == ["Guida 2019", "Guida 2019", "Guida 2019"]
    # Step QPCC: cadono i chunk QPCS-only, QSA-only e misto QSA+QPCS; resta il generico.
    kept = _filter_rag_results_by_instrument(results, "QPCC")
    assert len(kept) == 1 and "competenze strategiche" in kept[0]["text"]
    # QSAr appartiene alla famiglia QSA.
    assert len(_filter_rag_results_by_instrument(results, "QSAr")) == 3
    # Strumento sconosciuto o vuoto: nessun filtro.
    assert _filter_rag_results_by_instrument(results, "") == results


def test_render_replaces_every_code_with_its_label():
    # Nella chat "C7" non dice niente a chi legge: l'etichetta si, e a ogni
    # menzione, non solo alla prima.
    out = _render_qsa_factor_labels(
        "C7 (Autointerrogazione) sostiene A2, e A2 regge C7.", "it")
    assert out == "Autointerrogazione sostiene Volizione, e Volizione regge Autointerrogazione.", out


def test_render_leaves_qsar_codes_intact_for_qsa_names():
    # I codici QSAr finiscono per "r": il render del QSA non deve toccarli.
    out = _render_qsa_factor_labels("C1r resta, C1 no.", "it")
    assert out == "C1r resta, Strategie elaborative no.", out
    out = _render_qsa_factor_labels("C1r a 7/9", "it", "QSAR")
    assert out.startswith("Strategie elaborative per comprendere e ricordare"), out


def test_render_is_idempotent():
    once = _render_qsa_factor_labels("A5 e A5 (Mancanza di perseveranza)", "it")
    assert _render_qsa_factor_labels(once, "it") == once, once


def test_student_reply_carries_labels_and_no_codes():
    out = _student_visible_response("A5 a 9: A5 indebolisce A2.", "QSA", "it", False)
    assert "Mancanza di perseveranza a 9" in out, out
    assert "Volizione" in out, out
    assert not re.search(r"\b(?:A|C)\d\b", out), out


def test_student_reply_scope_prefix_is_named_too():
    # La riga di scope si scrive per codici, ma allo studente arriva per nomi:
    # sarebbe rimasta l'unica sigla della risposta.
    out = _student_visible_response(
        "La collaborazione può essere strutturata meglio.", "QSA", "it", False,
        required_codes={"C4"},
    )
    assert out.startswith("Fattori trattati: Disponibilità alla collaborazione"), out
    assert "C4" not in out, out


def test_non_strategy_reply_untouched_by_the_label_render():
    assert _student_visible_response("T4 resta T4.", "ZTPI", "it", False) == "T4 resta T4."


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"ok   {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {t.__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)


def test_the_single_factor_rule_appears_only_in_single_factor_steps():
    # Prompt health #53: the rule for a one-factor step was injected into three-factor steps.
    from backend.chat_logic import _apply_current_step_factor_scope_directive
    many = _apply_current_step_factor_scope_directive("Base.", "QSA", {"C1", "C5", "C7"})
    one = _apply_current_step_factor_scope_directive("Base.", "QSA", {"A5"})
    assert "Allowed factor codes for this answer: C1, C5, C7." in many
    assert "factor interplay" not in many
    assert "explain the single factor" in one


def test_the_factor_reference_is_not_called_mandatory():
    # Prompt health #51: "Mandatory reference" read as an order to cite every listed factor.
    text = _apply_qsa_factor_directive("BASE", "QSA", "it")
    assert "Code and name reference:" in text and "Mandatory reference" not in text


def test_an_explicit_request_to_move_on_ends_the_depth_choice():
    # Prompt health #32: "advance on request" against "no marker while exploring".
    from backend.prompt_config import GUIDED_CHOICE_DIRECTIVE
    assert "unless the person explicitly asks to move on: that request is their choice." in GUIDED_CHOICE_DIRECTIVE


def test_the_step_scope_names_what_to_use_rather_than_banning_any_other():
    # Prompt health #58/#59: "do not mention any other factor" was read as "mention no factor",
    # clashing with the rule that names each factor with its code on first mention.
    from backend.chat_logic import _apply_current_step_factor_scope_directive
    text = _apply_current_step_factor_scope_directive("Base.", "QSA", {"C1", "C2"})
    assert "Mention, analyse and use only the factors in this list" in text
    assert "any other QSA/QSAr factor" not in text


def test_follow_up_improvement_areas_keep_to_a_single_factor_step():
    # Prompt health #61.
    from backend.prompt_config import _text
    assert "in a single-factor step, keep to that factor." in _text("default_system_prompt_factor_qa")
