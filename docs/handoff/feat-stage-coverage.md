# Handoff — feat/stage-coverage (F6, issue #1164)

## Stato
Implementazione completa, test verdi. Chiave `stage_coverage` spenta per default:
con la config vuota sintesi, report e PDF restano identici a oggi.

## Fatto
- `backend/experimental_directives.py`: `stage_coverage` aggiunta a `SWITCHES`
  (accende solo codice, nessun testo in coda al prompt).
- `backend/stage_layout.py`: `stage_labels(db, ids, language)` risolve le etichette
  localizzate per id (id unici tra gli strumenti, nessun problema di casing QSAr).
- `backend/chat_preparation.py`: `stage_coverage_directive(...)` costruisce il blocco
  `[STAGE COVERAGE]` (coperte/mancanti per nome, senza id; vieta di attribuire
  contenuti alle tappe non svolte). In `prepare_chat_turn`, nel ramo `is_synthesis`,
  il blocco si aggiunge solo con la chiave accesa e percorso libero.
- `backend/routes/chat.py`: l'evento di log della sintesi porta `stage_coverage`
  (`covered`, `missing`) solo con la chiave accesa e percorso libero, sia sync sia
  stream.
- `backend/routes/survey.py`: `_stage_coverage_payload(...)` alimenta l'anteprima del
  riepilogo (`stage_coverage`) e il PDF.
- `backend/pdf_generator.py`: riga «Tappe svolte / non svolte» (6 lingue) solo se ci
  sono dati.
- `frontend/src/components/qsa/SessionReport.tsx`: riga tappe svolte/non svolte
  quando l'anteprima la fornisce.
- `backend/tests/test_stage_coverage.py`: 8 test (spenta nessun blocco; accesa sul
  percorso libero; 4 mancanti su 6; tutte coperte senza elenco mancanti; percorso
  lineare vuoto; PDF con/senza mancanti; payload report spento/acceso).
- Docs: paragrafo in `docs-counselorbot/funzionalita-counselorbot.md` e nota in
  `CONTEXT.md`.

## Verifiche
- `pytest backend/tests/test_stage_coverage.py`: 8 passati.
- `pytest` su test_stage_layout, test_stage_choice_context, test_experimental_directives,
  test_pdf_summary: 36 passati. test_hold_no_question: 14 passati.
- `test_chat_preparation.py`: 8 passati, 1 fallimento ambientale noto
  (`test_live_audit_fallback_receives_original_history` per `OLLAMA_BASE_URL` remoto);
  passa togliendo le variabili OLLAMA.
- Frontend: `npx tsc --noEmit` senza errori introdotti (restano i moduli immagine
  `public/guide/sv/*.png` mancanti gia' su `main`); `npm run lint` 0 errori (55
  warning preesistenti); `npm test` 1058 passati.
- `make guidance-check`: allineato.

## Prossimi passi
- PR #1175 non in bozza verso `main` (milestone «Tappe a scelta e niente rilancio»);
  riconciliata con `origin/main` (merge di #1172) senza conflitti residui.
- Misura `stage_coverage` nelle chat gemelle (serve l'istanza con i modelli locali).
- L'utente deve approvare il testo inglese del blocco `[STAGE COVERAGE]` (corpo PR)
  prima di accenderlo.

## Blocchi e rischi
- Nessun blocco. La PR #1172 (`prompt_contract.py`, `chat_preparation.py`) tocca lo
  stesso file: qui e' stato modificato solo il punto della sintesi.
