# Handoff: riordino del sito test e dei test (direzione)

Milestone #59, issue madre #1204, compito Diario fd57c1df. Proposta: `docs/proposte/riordino-test.md`.

## Stato

Tutte le fette di codice sono in main e sul sito di test. Restano due passi che aspettano altro.

| # | Fetta | Issue | PR | Stato |
|---|---|---|---|---|
| 1 | Chiudere il v4 a mano | #1206 | — | **in attesa dell'ok dell'utente**; `esito` non scritto |
| 2 | Verdetto solo a blocchi finiti, stato unico | #1207 | #1209 | fatto, installato |
| 3 | Procedura test → produzione | #1208 | #1210 | fatto; niente applicato a nessun database |
| 4 | Gemelle fuori dalla matrice | #1211 | #1213 | fatto, installato |
| 5 | Stima di fine unica | #1212 | #1214 | fatto, installato |
| 6 | Dopo-lavoro leggero | #1215 | #1217 | fatto, installato; risparmio vero circa 7%, non metà |
| 7 | Criteri a tre esiti + ricalcolo | #1216 | #1218 | fatto, installato |
| 8 | Un comando per l'esperimento | #1219 | #1223 | in main; **da installare a v5 finito** |
| 9 | Riordino delle pagine | #1220, #1222, #1225 | #1221, #1224, #1226 | fatto |

## Fatto fuori dalle PR (worktree dati, sotto lock, commit espliciti)

- Script installati: 8be196a10, 742fee49e, 2f44b9568, f45ab933c.
- 3d674f032: tolti `stato` e `scheda.decisione.stato` da 8 `esperimento.json`; corretto `dove` in una-domanda.
  Saltato `2026-12-06-prima-il-disagio` (formato del file non riproducibile): i campi restano, ma non sono più letti.

## Verifiche

- Per ogni PR: test del costruttore (self-test degli script, pytest, `node --test`, eslint, tsc, guidance-check) e controlli rapidi della CI verdi.
- Sui dati reali: v5 «in misura» con risultato provvisorio; v4 ricalcolato (niente-rilancio non funziona; gli altri tre da ripetere).
- Istanza di test ricostruita su main: `/ricerca`, `/ricerca/modifiche`, `/ricerca/classifica` e backend rispondono 200.
- Non fatto: nessuna prova nel browser delle pagine nuove.

## Prossimi passi

1. Fetta 1, all'ok dell'utente (proposta: archiviare niente-rilancio, sintesi-copertura, tappe-a-scelta; ripetere
   sintesi-senza-domanda): `scripts/esperimento.py chiudi <id> --esito … --motivo …`, poi chiudere #1206.
2. Fetta 8, solo con 0 blocchi pending/running: passi nel corpo della PR #1223 (copia degli script con lock,
   `archivia --dry-run`, `archivia`, rigenerare le righe), poi commit con percorsi espliciti.
3. Chiudere #1204 e la milestone quando 1 e 2 sono fatti.

## Blocchi e rischi

- Le notifiche al Timoniere sono rimaste in coda (`recipient_not_ready`): l'ok sulla fetta 1 non è arrivato.
- Ogni rebuild dell'istanza di test tiene il lock del runner: quattro rebuild sono costati al v5 circa 30 minuti.
- I numeri delle etichette nelle pagine arrivano ogni 8 blocchi (`CONVSIM_POST_WORK_EVERY`).
- Il giro v5 non compare nella matrice Modelli (ha solo cartelle gemelle): si legge in Modifiche.
