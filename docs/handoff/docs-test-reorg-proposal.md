# Handoff: riordino del sito test e dei test (direzione)

Milestone #59 «Riordino del sito test e dei test», issue madre #1204, compito Diario fd57c1df.
Proposta: `docs/proposte/riordino-test.md` (PR #1205).

## Stato

- Piano e raccomandazioni della sezione 6 approvati dall'utente l'11 dicembre 2026.
- Direzione: un direttore (non scrive codice) e costruttori Claude Opus su herdr, al massimo 2 insieme.

## Fatto

- Decisioni dell'utente annotate nella proposta (sezione 6); PR #1205 unita.
- Fetta 1, proposta al Timoniere: niente-rilancio archiviare; sintesi-copertura archiviare; sintesi-senza-domanda ripetere con più semi; tappe-a-scelta archiviare. In più: correggere `dove` in una-domanda.

## Fette

| # | Fetta | Issue | PR | Stato |
|---|---|---|---|---|
| 1 | Chiudere il v4 a mano | #1206 | — | proposta inviata al Timoniere; `esito` solo dopo l'ok dell'utente |
| 2 | Verdetto solo a blocchi finiti, stato unico | #1207 | — | costruttore `f2-verdetto` (pane w2:pX, worktree `counselorbot-sbs-f2`, compito 6d380186) |
| 3 | Procedura test → produzione | #1208 | — | costruttore `f3-prompt` (pane w2:pY, worktree `counselorbot-sbs-f3`, compito f227d2c7) |
| 4 | Gemelle fuori dalla matrice | — | — | in attesa |
| 5 | Stima di fine unica | — | — | in attesa |
| 6 | Dopo-lavoro leggero | — | — | in attesa |
| 7 | Criteri a tre esiti + ricalcolo | — | — | in attesa |
| 8 | Un comando per l'esperimento | — | — | in attesa (coda: solo a v5 finito) |
| 9 | Riordino delle pagine | — | — | in attesa |

## Verifiche

- Nessuna (solo documenti finora).

## Prossimi passi

1. Fetta 1: all'ok dell'utente scrivere `esito` nei 4 `esperimento.json` del worktree dati (lock, copia atomica, commit con percorsi espliciti).
2. Rivedere e unire le PR delle fette 2 e 3; dopo la 2 installare `experiment_rows.py` nel worktree dati e ricostruire l'istanza di test.
3. Poi fette 4-5-6, 7 (con ricalcolo), 8 e 9.

## Blocchi e rischi

- Worktree dati `conversation-sim`: runner ogni 5 minuti sotto lock `.convsim/scheduled.lock`; script nuovi solo dopo il merge, con lock e copia atomica.
- Formato di `queue.json` (fetta 8) solo a giro v5 finito.
- Mai produzione (DB, container, deploy) senza consenso dell'utente via Timoniere.
