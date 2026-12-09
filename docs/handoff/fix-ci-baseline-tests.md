# Fix CI baseline tests (job `tests (postgres)`)

## Stato
Completato — 6/6 test del compito verdi (decisione utente C sui forum_privacy).

## Fatto
- `test_forum_import_graph…`: aggiunto `backend.request_context` all'insieme atteso
  (contextvar stdlib introdotta dai tutor read-only via `group_visibility`).
- `test_institute_auth::test_admin_updates_role_and_deactivates` e
  `::test_change_password_revokes_other_sessions_but_keeps_current`: causa vera = httpx>=0.29
  non sostituisce più il cookie server (`testserver.local`) con `cookies.set`; helper
  `_use_session` (clear + set). Codice di prodotto invariato.
- `test_smoke::test_idea_step_directive…`: allineato al contratto #60 (direttiva nel
  system prompt, `[STEP TRANSITION]` nel turno utente), già coperto da
  `test_step_transition_60.py`.
- Decisione C (forum): separata UI da prompt. `backend/orientation.py` non importa più
  `resume`; la route calcola `build_resume` e lo passa (`resume_overview`).
  `_resume_prompt` scarta le schede `kind="forum"`, quindi titoli/post/letture del forum
  non entrano nel prompt né in contesti IA/RAG/PDF/export. Le schede forum restano in UI.
- Gate stretti: `test_forum_privacy` ammette solo `resume.py` come lettore dei metadati
  (oltre ai moduli forum/noticing già previsti), aggiorna l'insieme `reach` con
  `resume` + `routes.orientation` (chat/AI/RAG/PDF restano in `forbidden`), e aggiunge
  `test_resume_keeps_forum_in_the_ui_but_never_in_the_ai_prompt`.
- Guida `docs-counselorbot/funzionalita-counselorbot.md`: una riga «il forum non arriva all'IA».

## Verifiche (venv con dipendenze CI: fastapi 0.165.0, httpx 0.29, sqlalchemy 2.0.59)
- 6 test del compito + `test_resume.py` + nuovo test forum: verdi.
- `test_orientation.py`, `test_local_channel_budget.py`, `test_step_transition_60.py`,
  `test_platform_guidance.py`, `test_prompt_ownership_775.py`: verdi.
- `make guidance-check` verde.

## Prossimi passi
- Nessuno: PR aperta per la review/merge dell'utente.

## Blocchi e rischi
- Nessun blocco. Il decoupling route↔resume è il punto delicato: `prepare_turn`/
  `analyze_turn` ricevono ora `resume_overview` dal chiamante (default vuoto).
