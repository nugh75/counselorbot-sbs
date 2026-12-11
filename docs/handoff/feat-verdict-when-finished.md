# Handoff — feat/verdict-when-finished (#1207, fetta 2 riordino test)

## Stato
Codice, test e documentazione fatti; PR aperta verso main, da rivedere (non unita).

## Fatto
- `scripts/experiment_rows.py`: `verdetto` null finché un blocco delle cartelle della modifica
  (prima + dopo di ogni coppia) è pending/running/hold; intanto `risultato_provvisorio`,
  `blocchi_fatti`, `blocchi_totali`. Senza blocchi in attesa (vecchie modifiche): verdetto come prima.
- Campo `fase` (in_coda, in_misura, misurata, decisa, in_produzione); `esito.stato` ammette
  `da_ripetere` (valori ignoti → `avvisi`); `stato` e `scheda.decisione.stato` non copiati in output.
- `storia_giri.modifiche[]` porta anche `risultato_provvisorio` e `fase`.
- Sito: badge neutro «Risultato provvisorio (N blocchi su M)», `PhaseBadge`, «da decidere»,
  decisione + motivo solo a modifica decisa; nessun rosso su coppie/criteri finché provvisorio;
  home Ricerca usa lo stesso badge; `da_ripetere` resta fuori dalla base attuale.
- Compatibilità: `changePhase` ricava la fase da esito/verdetto per i `modifiche.json` vecchi.
- Docs: `docs/operations/conversation-simulation.md`, `docs-counselorbot/funzionalita-counselorbot.md`.

## Verifiche
- `python3 scripts/experiment_rows.py --self-test` → ok (casi nuovi: in misura, finita, vecchia,
  decisa, in produzione, in coda, stati a mano tolti, esito non ammesso).
- `node --test --experimental-strip-types src/lib/research-*.test.ts` → 45/45.
- `tsc --noEmit` → solo errori PNG da `next-env.d.ts` non generato (worktree senza build).
- `npm run i18n:check`, eslint sui file toccati, `make guidance-check` → ok.
- Non eseguiti: `npm run build`, test backend (backend non toccato), run su dati reali.

## Scelte da confermare
- I blocchi `hold` contano come in attesa (come in `queue_state`).
- `blocchi_totali` = fatti + in attesa su tutte le cartelle (prima incluse, una volta sola):
  «Una domanda per tappa» mostrerà ~68 su 96, non 20 su 48.
- `esito.motivo` si mostra solo a modifica decisa (i motivi «in prova» erano spesso vecchi).

## Prossimi passi
- Dopo il merge: installare lo script nel worktree dati, rigenerare `modifiche.json`.
- Togliere a mano `stato` e `scheda.decisione.stato` dagli `esperimento.json`.
