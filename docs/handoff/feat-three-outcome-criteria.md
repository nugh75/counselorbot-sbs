# Handoff: feat/three-outcome-criteria (fetta 7, #1216)

## Stato
PR aperta verso main, da rivedere dal Timoniere. Script nuovi da installare nel worktree dati dopo il merge.

## Fatto
- `scripts/experiment_rows.py`: criteri a tre esiti sull'intervallo (`outcome`, Newcombe per differenze di
  quote, Wilson vs 50% per il confronto diretto), `ruolo` principale/sicurezza, `riduzione_min`,
  `campione_minimo`, verdetto `da_ripetere`, `coppie_valide`/`coppie_totali`, ricalcolo marcato
  (`verdetto_originale`, `ricalcolato`) per gli esperimenti senza `metodo: "v2"`. `fase` e stima di fine invariate.
- `scripts/label_decisions.py`: la chiave delle situazioni include il seme (`chat_seed`, suffisso `-s<seme>`).
- Sito (Modifiche): esito a tre valori con intervallo in parole, `da_ripetere` giallo, «ricalcolato» +
  «verdetto originale», coppie valide; regge file vecchi.
- Doc: conversation-simulation.md, guida funzionalità.

## Verifiche
- `python3 scripts/experiment_rows.py --self-test` ok; `python3 scripts/label_decisions.py --self-test` ok.
- `npm test` (frontend) 1076 pass; eslint file toccati ok; `npm run i18n:check` ok; tsc ok (solo errori .png
  preesistenti per `next-env.d.ts` assente nel worktree); `make guidance-check` ok.
- Tabella v4/v5 calcolata in sola lettura in una cartella temporanea (nel corpo della PR).

## Prossimi passi
- Dopo il merge: installare i due script nel worktree dati; rigenerare modifiche.json.
- Fetta 8: per più semi il simulatore deve scrivere `-s<seme>` nel nome (oggi `done.exists()` salterebbe
  il secondo seme nella stessa cartella) e conviene salvare `seed` nella chat.

## Blocchi e rischi
- Da confermare: unità di `riduzione_min` (frazione come `valore`), principale che migliora meno di
  `riduzione_min` = `non_funziona`, esperimenti senza principali (basta un criterio che migliora).
- test_research_round_history (fallimento già su main dopo #1207): test allineato alla riga nuova, 3 passed.
