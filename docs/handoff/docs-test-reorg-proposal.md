# Handoff: riordino del sito test e dei test (direzione)

Milestone #59 «Riordino del sito test e dei test», issue madre #1204, compito Diario fd57c1df.
Proposta: `docs/proposte/riordino-test.md` (PR #1205).

## Stato

- Piano e raccomandazioni della sezione 6 approvati dall'utente l'11 dicembre 2026.
- Direzione: un direttore (non scrive codice) e costruttori Claude Opus su herdr, al massimo 2 insieme.

## Fatto

- Decisioni dell'utente annotate nella proposta (sezione 6).

## Fette

| # | Fetta | Issue | PR | Stato |
|---|---|---|---|---|
| 1 | Chiudere il v4 a mano | — | — | da avviare (proposta di decisione al Timoniere) |
| 2 | Verdetto solo a blocchi finiti, stato unico | — | — | da avviare |
| 3 | Procedura test → produzione | — | — | in attesa |
| 4 | Gemelle fuori dalla matrice | — | — | in attesa |
| 5 | Stima di fine unica | — | — | in attesa |
| 6 | Dopo-lavoro leggero | — | — | in attesa |
| 7 | Criteri a tre esiti + ricalcolo | — | — | in attesa |
| 8 | Un comando per l'esperimento | — | — | in attesa (coda: solo a v5 finito) |
| 9 | Riordino delle pagine | — | — | in attesa |

## Verifiche

- Nessuna (solo documenti finora).

## Prossimi passi

1. Unire #1205.
2. Fetta 1: proposta di decisione sui 4 esperimenti v4, al Timoniere; `esito` solo dopo l'ok dell'utente.
3. Fetta 2: issue, compito, worktree, costruttore.

## Blocchi e rischi

- Worktree dati `conversation-sim`: runner ogni 5 minuti sotto lock `.convsim/scheduled.lock`; script nuovi solo dopo il merge, con lock e copia atomica.
- Formato di `queue.json` (fetta 8) solo a giro v5 finito.
- Mai produzione (DB, container, deploy) senza consenso dell'utente via Timoniere.
