# Handoff — una domanda per tappa, all'apertura (#1201)

## Stato
In corso: codice, testi di fabbrica, script di allineamento e test pronti.
Manca la PR e l'applicazione sul DB reale (la fa il Timoniere).

## Fatto
- Codice: `prompt_contract.py` usa sempre `EXPLAIN_NO_CHECK` per l'esplorazione;
  `qsa_essential.py` non chiede più una domanda a ogni turno; `prompt_registry.py`
  aggiornato per Savickas, QPCC e Futuro.
- Testi di fabbrica: prompt config Savickas/QPCC/Futuro e passi Savickas/QPCC/
  Futuro; QSA e QPCC chiudono la lettura fattori con il nuovo `[ANCHOR]`.
- Script `scripts/single_question_prompts.py`: tabella A+B, dry-run di default,
  `--apply` in una transazione, stop su frase MANCANTE, revisioni con nota
  `#1201`, idempotente. Riconosce la variante reale «…produces; explore other
  aspects…» con il punto e virgola.
- Test: aggiornati quelli sui vecchi testi; nuovo test dello script su Postgres
  usa e getta.

## Verifiche
- `DATABASE_URL=…/counselorbot_test pytest` su prompt, contratto, registro,
  script e prompt health/usage/alignment: verdi.
- `make guidance-check`: documentazione allineata.
- `frontend npm run lint`: 0 errori (solo warning preesistenti).
- `frontend npx tsc --noEmit`: fallisce per asset `public/guide/sv/*.png`
  mancanti, non toccati da questa modifica.

## Prossimi passi
- Eseguire `make guidance-check`, lint/tsc frontend (nessuna modifica frontend).
- Commit atomici e PR non in bozza; aggiungere la PR al project board.
- Il Timoniere applica il piano `scripts/prompt_changes/2026-12-11-una-domanda.json`
  (ex `single_question_prompts.py`, #1208) con `docs/operations/prompt-promotion.md`.

## Blocchi e rischi
- `legacy_italian_prompts.py` è uno snapshot storico per il matching della
  migrazione italiano→inglese, non un default attivo: non va riscritto o la
  migrazione smette di riconoscere le righe vecchie.
- I prompt di passo personalizzati nel DB non vengono riscritti se manca la
  frase: lo script si ferma e lo segnala, come richiesto.
