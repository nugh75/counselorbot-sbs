# Fix CI baseline tests (job `tests (postgres)`)

## Stato
In corso — 4/6 test sistemati. Bloccato su 2 test forum_privacy (decisione privacy/prodotto).

## Fatto
- `test_forum_import_graph...`: aggiunto `backend.request_context` all'insieme atteso
  (contextvar stdlib introdotto con i tutor read-only in `group_visibility`).
- `test_institute_auth::test_admin_updates_role_and_deactivates` e
  `::test_change_password_revokes_other_sessions_but_keeps_current`: causa vera = httpx>=0.29
  non sostituisce più il cookie server (`testserver.local`) con `cookies.set`; aggiunto
  helper `_use_session` (clear + set). Codice di prodotto invariato.
- `test_smoke::test_idea_step_directive_reaches_the_turn_that_carries_its_label`: allineato
  al contratto #60 (direttiva nel system prompt, `[STEP TRANSITION]` nel turno utente),
  già coperto da `test_step_transition_60.py`.

## Verifiche
- Riprodotto in venv con le dipendenze CI (`fastapi==0.165.0`, sqlalchemy 2.0.59,
  starlette 1.10.0, httpx 0.29.0): i 2 test institute fallivano, ora passano.
- 4 test verdi (forum import graph, 2 institute, smoke) con Postgres usa-e-getta e venv CI.
- `make guidance-check` verde.

## Prossimi passi
- Decidere i 2 test forum_privacy (vedi Blocchi), poi completare e aprire PR.

## Blocchi e rischi
- `test_no_non_forum_consumer_can_read_forum_models_or_tables` e
  `test_forum_metadata_reader_is_isolated...`: `backend/resume.py` legge topic/post/read/mute
  del forum (titoli propri dello studente) e importa `path_step_types` (→ `forum_completion`).
  Il resume è voluto (docs/handoff/feature-primi-passi-filo.md) e alimenta ANCHE il prompt
  della chat di orientamento. Opzioni: (A) togliere il forum dal resume (aggiorna test_resume,
  regressione UX, richiede decoupling da `path_step_types`); (B) tenere il resume e aggiornare
  i gate di architettura (indebolisce l'isolamento del metadata reader da chat/RAG/PDF).
  Non scelto: decisione privacy/prodotto non ovvia.
