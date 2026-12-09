# Handoff — feat/stage-choice (F5, issue #1163)

## Stato
Implementazione completa, test verdi. Chiave `stage_choice` spenta per default:
con la config vuota il contesto di percorso resta byte-identico a oggi.

## Fatto
- `backend/experimental_directives.py`: `stage_choice` aggiunta a `SWITCHES`
  (accende solo codice, nessun testo in coda al prompt).
- `backend/chat_logic.py`: `_guided_path_context(..., progress=...)`. Con la tappa
  corrente nel blocco libero, «Next guided step» lascia il posto al blocco
  `[STAGES]` (coperte, ancora aperte, poi la sintesi) e a un'istruzione che fa
  chiudere la tappa con `AVANZA_STEP` senza proporre né aprire una tappa.
  Etichette via `resolve_step_label` (lingua della risposta), senza id.
  `build_context_envelope` calcola il progresso solo se `stage_choice` è accesa
  e la tappa è libera; tappe fisse e percorsi lineari restano identici.
- `backend/tests/test_stage_choice_context.py`: 6 test (spenta identica e nessun
  testo aggiunto; blocco `[STAGES]` con etichette it/en e senza id; tappa fissa e
  lineare invariate; ultima libera nomina la sintesi; switch acceso/spento
  sull'envelope reale).
- Docs: paragrafo in `docs-counselorbot/funzionalita-counselorbot.md` e nota in
  `CONTEXT.md`.

## Verifiche
- `pytest backend/tests/test_stage_choice_context.py`: 6 passati.
- `pytest` su test_guided_choice, test_experimental_directives, test_stage_layout,
  test_hold_no_question, test_goal_phase_redesign, test_guided_path_steps:
  750 passati e 1 fallimento da ordine dei test (vedi rischi).
- `test_chat_preparation.py`: 15 passati, 1 fallimento ambientale
  (`test_live_audit_fallback_receives_original_history` per `OLLAMA_BASE_URL`
  remoto); passa togliendo le variabili OLLAMA.
- `make guidance-check`: allineato. `py_compile` sui file toccati: OK.

## Prossimi passi
- PR non in bozza verso `main`, milestone «Tappe a scelta e niente rilancio».
- Misura `stage_choice` nelle chat gemelle (non eseguita qui: serve l'istanza con
  i modelli locali).

## Blocchi e rischi
- Nessun blocco.
- Bug pre-esistente (non di F5): `test_smoke` sostituisce `chat_routes.AIService`
  all'import e rende `test_stage_layout.py::test_guided_ui_texts_marks_free_steps_and_reads_the_flag`
  dipendente dall'ordine (fallisce con `test_hold_no_question.py`). Confermato
  anche su `origin/main` senza le modifiche F5.
