# Handoff — feat/playground-model-switch (#1234)

## Stato
PR aperta verso main, da controllare e mergiare dal Timoniere.

## Fatto
- Cambio di rotta dell'utente: niente preset qualsiasi, solo le configurazioni degli
  esperimenti. Header unico `X-Research-Config` (JSON `{model?, directives}`).
- Backend `backend/research_playground.py`: elenco da `RESEARCH_DOCS_DIR`
  (`conversazioni-simulate/queue.json` + `queue-archivio.json`, `esperimenti/modifiche.json`,
  in cache per mtime); dipendenza `session_config` (solo RESEARCH_PAGES + RESEARCH_ONLY +
  staff, header non valido ignorato per intero); `apply_config` sul dict config della
  richiesta (`experimental_directives` + `stage_choice_ui`), mai nel DB.
- Modello: `_resolve_counselor(..., research)` usa provider/model/disable_thinking scelti,
  budget/effort restano del preset del counselor (come il runner sul preset 17).
- Rotte coperte: `/chat`, `/chat/stream`, `/qsa/guided-ui-texts`, `/diagram/from-message`.
  `GET /research/playground` (sola lettura, router research).
- Frontend: `lib/research-playground.ts` (segno + scelta in sessionStorage, header in
  `withViewAsHeaders` → apiFetch, chat stream, patch globale di fetch; proxy SSE lo inoltra);
  pagina `/ricerca/prova` con esperimento/lato, modello, istruzioni; barra
  `ResearchPlaygroundBar` in cima al main sulle rotte della chat.

## Verifiche
- pytest `test_research_playground.py` 31/31 (senza DB; identità risolta solo con header e istanza di test). Suite vicine: unici fallimenti
  `KeyError: DATABASE_URL` (test con DB, non girati: serve `.env`, vietato).
- `npm test` 1117/1117, `npm run lint` 0 errori, `npm run build` ok, `make guidance-check` ok.

## Limiti
- Non coperti: variante «lettura» (modello decisionale), report PDF (`survey.py`
  stage_coverage legge il DB), Telegram, tavolo/pqbl.
- Nome del counselor nella barra = istantanea alla partenza: se lo si cambia da /counselor
  la barra resta col vecchio nome finché non si ripassa da Prova chat.

## Prossimi passi
- Rebuild dell'istanza di test dopo il merge; prova a mano prima/dopo su un esperimento.
