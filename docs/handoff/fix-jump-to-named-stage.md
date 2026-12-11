# Handoff — fix/jump-to-named-stage (#1230)

## Stato
Implementazione completa, test verdi; PR verso main (non bozza), da far controllare e mergiare al Timoniere.

## Fatto
- `frontend/src/lib/guided-stage-request.ts`: funzione pura `stageRequest` — riconosce la tappa
  nominata (parole chiave per tappa in it/en/es/fr/de/sv + etichetta mostrata) e la richiesta di
  cambiare tappa. Esiti: `jump` (una tappa, richiesta esplicita o messaggio ≤4 parole), `choose`
  (richiesta con nome ambiguo/sconosciuto → tappe rimaste), `null` (comportamento di oggi;
  «avanti» senza nome resta in ordine).
- Vale da tappa libera e da tappa di apertura solo se l'apertura è tutta svolta; tappe saltate restano mancanti.
- `GuidedChatInterface.advancePhase`: `stageRequest` prima di `nextTargets`, solo con `stage_choice_ui` acceso.
- Percorso del segnale ADVANCE (non intervista, es. QSA): ora passa `userMessage` a `advancePhase`
  (prima `advancePhase()` senza testo).
- Doc: `docs-counselorbot/funzionalita-counselorbot.md` (tappe a scelta).

## Verifiche
- `npm test` 1106/1106; nuovo `guided-stage-request.test.ts` (12 casi, incluso controllo che ogni
  etichetta `label_i18n` + italiana del backend riconosca la propria tappa).
- `npm run lint`: 0 errori (55 warning preesistenti). `make guidance-check`: allineata.
- `npm run build`: compila, TypeScript ok, 79 pagine generate; exit 1 per l'avviso di sicurezza
  di Next.js (`SecurityFatalError`, versione 16.4.3) dopo la build — non legato al compito.

## Prossimi passi
- Accendere `stage_choice_ui` sul DB di test e far provare all'utente; produzione solo dopo ok.

## Blocchi e rischi
- Telegram (`backend/telegram_state.py::_advance_step`): stesso difetto — avanza solo da pulsante,
  dalle tappe di apertura va in ordine e non legge la tappa nominata nel testo. Fuori compito.
- Voce: con risposta vuota + salto, l'annuncio «Avanti: <tappa>» usa ancora la tappa in ordine (raro).
- Falsi positivi possibili solo se il modello chiude la tappa e il messaggio contiene verbo di
  cambio + nome di un'altra tappa.
