# Handoff — fix/filo-tool-catalog-parity

## Stato
Completato: PR non in bozza verso main (non mergiata).

## Fatto
- Causa: `backend/orientation.py` aveva un catalogo scritto a mano senza RIASEC.
- RIASEC aggiunto a gruppi, descrizioni, parole chiave, testi in sei lingue, scheda
  (`tool_brief_seed.py`, seminata se manca), regole «dove si compila / niente chat guidata».
- Secondo buco trovato dal test: `_TOOL_INFO` senza OBIETTIVO_STUDIO/DOCENZA (KeyError).
- /filo: RIASEC in `STARTING_ORDER`, `q.RIASEC.fullName/description` in sei lingue;
  pillole e «Da riprendere» lo coprivano già (solo test).
- Parità: `backend/tests/test_orientation_catalog_parity.py` (eccezioni motivate:
  `pqbl` solo orientamento; RIASEC senza pagina su competenzestrategiche.it).
- Fuori catalogo per scelta: `tavolo` (spazio personale); strumenti dinamici creati da admin.

## Verifiche
- Frontend 1002/1002, `npm run build` ok, `make guidance-check` ok.
- Backend (Postgres effimero): file orientamento 167/167; altri file collegati con 4
  fallimenti identici su origin/main (3 in `test_forum_privacy.py`,
  `test_smoke.py::test_idea_step_directive_reaches_the_turn_that_carries_its_label`).

## Prossimi passi
- Merge, poi rebuild backend e frontend.

## Blocchi e rischi
- Nessun blocco. RIASEC non ha illustrazione propria (usa quella di categoria).
