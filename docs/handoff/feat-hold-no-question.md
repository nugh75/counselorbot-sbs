# Handoff — feat/hold-no-question (F3, issue #1161)

## Stato
Implementazione completa, test verdi. Interruttore `hold_no_question` spento per
default: con la config vuota il comportamento resta identico.

## Fatto
- `backend/experimental_directives.py`: `SWITCHES` per chiavi che accendono solo
  codice (nessun testo nel prompt), `is_enabled()`; `apply()` salta le chiavi senza
  testo. `hold_no_question` è l'unica switch.
- `backend/chat_logic.py`: `strip_closing_question()` toglie l'ultima frase solo se
  interrogativa, mai l'unica; ignora `?` dentro virgolette e `¿…?` a metà testo;
  una riga vuota separa le frasi, un semplice a capo no.
- `backend/routes/chat.py`: filtro su `/chat` e `/chat/stream` (anche ramo retry)
  quando `hold_step` (sintesi/pausa) e chiave accesa; il frame `done` dello
  streaming porta il testo già pulito. Punto accanto a `control_signals = []`.
- `backend/tests/test_hold_no_question.py`: 16 test (funzione pura + rotte, stream
  e sync, chiave accesa/spenta).
- Docs: `docs-counselorbot/funzionalita-counselorbot.md` e nota in `CONTEXT.md`.

## Verifiche
- `pytest backend/tests/test_hold_no_question.py backend/tests/test_experimental_directives.py`: 16 passati.
- `pytest` su control_markers, chat_continuation, event_booklet_chat, session_notes_chat: 129 passati.
- `pytest test_chat_preparation.py test_guided_choice.py`: 708 passati, 1 fallimento
  ambientale (`test_live_audit_fallback_receives_original_history`) dovuto a
  `OLLAMA_BASE_URL` remoto nell'ambiente; passa togliendo quella variabile.
- `make guidance-check`: allineato. `py_compile` sui file toccati: OK.

## Prossimi passi
- PR non in bozza verso `main`, milestone «Tappe a scelta e niente rilancio».
- Misura `hold_closing_question` = 0 nel giro di misura (non eseguita qui: serve
  l'istanza con i modelli locali).

## Blocchi e rischi
- Nessun blocco. Rischio noto: in streaming la domanda può apparire nei frame
  `display` prima di sparire nel frame `done` (accettato dal piano, opzione C).
