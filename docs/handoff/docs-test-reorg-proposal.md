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
| 2 | Verdetto solo a blocchi finiti, stato unico | #1207 | #1209 unita | fatto; script installato nel worktree dati (commit 8be196a10) |
| 3 | Procedura test → produzione | #1208 | #1210 unita | fatto; niente applicato a nessun database |
| 4 | Gemelle fuori dalla matrice | #1211 | — | costruttore `f4-gemelle` (pane w2:pZ, worktree `counselorbot-sbs-f4-gemelle`, compito f1c94bd9) |
| 5 | Stima di fine unica | #1212 | — | costruttore `f5-stima` (pane w2:p0, worktree `counselorbot-sbs-f5-stima`, compito 6f28f988) |
| 6 | Dopo-lavoro leggero | — | — | in attesa |
| 7 | Criteri a tre esiti + ricalcolo | — | — | in attesa |
| 8 | Un comando per l'esperimento | — | — | in attesa (coda: solo a v5 finito) |
| 9 | Riordino delle pagine | — | — | in attesa |

## Verifiche

- #1209: self-test di `experiment_rows.py` rieseguito da me; sui dati reali il v5 risulta «in misura» con risultato provvisorio, i 4 esperimenti v4 «misurata».
- #1210: 11 test pytest del costruttore su Postgres usa e getta; letto lo script `prompt-change.sh`.
- Istanza di test: primo rebuild fatto su `test-env` vecchio (sync fallito per 4 `graph.html` generati modificati); ripristinati quei file, sync + rebuild rilanciati.

## Prossimi passi

1. Fetta 1: all'ok dell'utente scrivere `esito` nei 4 `esperimento.json` del worktree dati (lock, copia atomica, commit con percorsi espliciti).
2. Rivedere e unire le PR delle fette 4 e 5; installare gli script nel worktree dati (lock, cp + mv, commit esplicito); rebuild dell'istanza di test.
3. Poi fetta 6, 7 (con ricalcolo), 8 (coda solo a v5 finito) e 9.
4. Dopo la fetta 1: togliere `stato` e `scheda.decisione.stato` dagli `esperimento.json` (non più letti).

## Blocchi e rischi

- Le notifiche al Timoniere rispondono `recipient_not_ready` (restano in coda): l'ok sulla fetta 1 non è ancora arrivato.
- Helper di lancio dei costruttori: solo nello scratchpad della sessione, non nel repo; i comandi sono nel compito.
- Worktree dati `conversation-sim`: runner ogni 5 minuti sotto lock `.convsim/scheduled.lock`; script nuovi solo dopo il merge, con lock e copia atomica.
- Formato di `queue.json` (fetta 8) solo a giro v5 finito.
- Mai produzione (DB, container, deploy) senza consenso dell'utente via Timoniere.
