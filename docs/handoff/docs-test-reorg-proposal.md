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
| 4 | Gemelle fuori dalla matrice | #1211 | #1213 unita | fatto; installato nel worktree dati (742fee49e) |
| 5 | Stima di fine unica | #1212 | #1214 unita | fatto; installato nel worktree dati (742fee49e) |
| 6 | Dopo-lavoro leggero | #1215 | #1217 unita | fatto; runner installato (2f44b9568). Risparmio vero circa 7%, non metà; recupero ogni 8 blocchi |
| 7 | Criteri a tre esiti + ricalcolo | #1216 | #1218 unita | fatto; installato (f45ab933c); v4: 1 non funziona, 3 da ripetere |
| 8 | Un comando per l'esperimento | #1219 | — | costruttore `f8-comando` (pane w2:p13, compito a1fe8ab7); installazione e `archivia` solo a v5 finito |
| 9 | Riordino delle pagine (3 PR) | #1220 (9a) | — | 9a «Oggi» + menu: costruttore `f9a-oggi` (pane w2:p14, compito 1c617440); poi 9b Modifiche a schede, 9c Modelli snella |

## Verifiche

- #1209: self-test di `experiment_rows.py` rieseguito da me; sui dati reali il v5 risulta «in misura» con risultato provvisorio, i 4 esperimenti v4 «misurata».
- #1210: 11 test pytest del costruttore su Postgres usa e getta; letto lo script `prompt-change.sh`.
- Istanza di test: primo rebuild fatto su `test-env` vecchio (sync fallito per 4 `graph.html` generati modificati); ripristinati quei file, sync + rebuild rilanciati.

## Prossimi passi

1. Fetta 1: all'ok dell'utente scrivere `esito` nei 4 `esperimento.json` del worktree dati (lock, copia atomica, commit con percorsi espliciti).
2. Rivedere e unire le PR delle fette 8 e 9a; rebuild dell'istanza di test dopo ogni fetta del sito.
3. Fetta 8: installare gli script e lanciare `archivia` SOLO con 0 blocchi pending/running (all'ultimo controllo: 21 pending).
4. Poi 9b e 9c, una alla volta (stesse pagine).
5. Dopo la fetta 1: togliere `stato` e `scheda.decisione.stato` dagli `esperimento.json` (non più letti).

## Blocchi e rischi

- Le notifiche al Timoniere rispondono `recipient_not_ready` (restano in coda): l'ok sulla fetta 1 non è ancora arrivato.
- Helper di lancio dei costruttori: solo nello scratchpad della sessione, non nel repo; i comandi sono nel compito.
- Worktree dati `conversation-sim`: runner ogni 5 minuti sotto lock `.convsim/scheduled.lock`; script nuovi solo dopo il merge, con lock e copia atomica.
- Formato di `queue.json` (fetta 8) solo a giro v5 finito.
- Mai produzione (DB, container, deploy) senza consenso dell'utente via Timoniere.
