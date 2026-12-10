# Handoff — fix/round-history-all-rounds (#1187)

## Stato
Lavoro completo: implementazione, test, docs. Pronto per PR.

## Fatto
- `scripts/experiment_rows.py`: `storia_giri` non è più fissata a v1/v2. Rileva ogni giro dalle
  cartelle con `giro()` di `leaderboard_rows.py` (riuso di #1181); un gradino per giro, confrontato
  col precedente sulle chat comuni delle varianti condivise. Giro senza chat comuni → `chat_comuni`
  0 e valori nulli, senza eccezioni. Per i giri con gemelle sperimentali (v4) si usa la cartella
  `-x-vN` o `-x-vN-base`, così base e nofollowup non vengono contate due volte.
- Ogni gradino elenca `modifiche` (id, titolo, verdetto, esito) al posto di `modifiche_promosse`.
  Giro di una modifica: campo `giro`, poi suffisso `-x-vN` delle coppie `dopo`, poi primo giro con
  data >= data della modifica. `main` passa le modifiche già misurate (verdetto incluso).
- Frontend: tipi `RoundHistoryStep`/`RoundHistoryChange` a N giri (`punteggi` per giro);
  `RoundHistoryPanel` mostra le modifiche sotto ogni gradino con `StateBadge` (semaforo di
  `value-scale.ts`) e l'esito. Nuove chiavi i18n it/en.
- Docs: `docs-counselorbot/funzionalita-counselorbot.md` e `docs/operations/conversation-simulation.md`.

## Verifiche
- `python3 scripts/experiment_rows.py --self-test` ok.
- `pytest backend/tests/test_research_round_history.py backend/tests/test_research_rounds.py` (Postgres usa e getta) 5 passed.
- Frontend: `npm test` 1064 passed; `npx tsc --noEmit` ok; `npm run lint` 0 errori.
- `make guidance-check` ok.
- Dati reali (sola lettura, output in `/tmp/round-history-real.json`): gradini v1, v2, v3,
  v3-ripresa, v4 con chat comuni 35/35/4/38/42.

## Prossimi passi
- PR non in bozza verso main, milestone «Tappe a scelta e niente rilancio», progetto 5.

## Blocchi e rischi
- `next-env.d.ts` è gitignored e assente nel worktree: per `tsc` serve `npx next typegen` (fatto,
  file non tracciato). Senza, tsc segnala i png delle guide come moduli mancanti (preesistente).
