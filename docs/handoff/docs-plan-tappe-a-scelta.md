# Handoff docs-plan-tappe-a-scelta (branch docs/plan-tappe-a-scelta)

## Stato
Documento di progetto completo: `docs/plans/2026-12-09-tappe-a-scelta-e-rilancio.md`.
In attesa delle decisioni dell'utente (§11, D1-D10). Issue NON create.

## Fatto
- Studio del codice su `main` 122b2cbf (interruttore letto dal ramo
  `feat/experimental-directives`, PR #1146 in bozza; simulatore e terzo giro in sola lettura).
- Fonti del rilancio (7, con file:riga); principale `prompt_contract.py:47-56`.
- Classificazione: tappe libere = QSA, QSAr, ZTPI, QPCC, QAP, QPCS (blocco centrale);
  lineari = Savickas, Evento, Pensare al futuro, Obiettivo, RIASEC, essenziali; Idea fuori.
- Il web ha già pannello «Percorso» con tappe cliccabili e `visited/completed` nello
  snapshot; mancano distinzione libero/lineare, selettore a fine tappa, progresso lato
  server, Telegram, sintesi consapevole, simulatore.
- Piano F0-F9, quattro chiavi (`no_follow_up`, `hold_no_question`, `stage_choice`,
  `stage_coverage`), nessuna migrazione nel disegno raccomandato.
- Bug registrati nel Diario (locali): contraddizione sintesi/pausa nell'envelope (media);
  Telegram senza `active_guided_steps` (bassa, sospetto).

## Verifiche
Solo lettura del codice; riferimenti file:riga principali ricontrollati con grep.
Esplorazione interrotta dal Timoniere: PDF/report, statistiche e dettagli del simulatore
sono da verificare in fase di build. Nessun test, Docker, dev env, browser, DB di produzione.

## Prossimi passi
1. Utente: rispondere a D1-D10.
2. Timoniere: issue per F0-F7 (F8 dopo i verdetti, F9 solo se D8=b).
3. In parallelo: F1 (misura nel simulatore) e F4 (selettore web); F0 = chiudere #1146.

## Blocchi e rischi
- F2/F3/F5/F6 dipendono dalla PR #1146 (in bozza).
- Simulatore sul ramo `chore/conversation-simulation` (worktree Orca: non chiudere).
- Soglie §8 proposte, da tarare sulla base reale (F1).
- Documento più lungo delle ~200 righe chieste (scritto prima dello stop).

## Bug non registrati
Nessuno.
