# Handoff — «Pensare il futuro» core (compito 1/3)

Stato: backend completo e testato; l'interfaccia a card/chip/pannello è il
compito 2/3. Nome corretto: **«Pensare il futuro»**, codice `FUTURO`.

## Per il compito 2/3

- Passi: `futuro-patto, -accende, -sguardo, -riconosco, -mondo, -scenari, -passo`.
  Le risposte chat espongono `futuro_cards`, `futuro_scenarios`, `goal_draft`
  oltre a `response` e `control_signals`.
- Card (passo 3), recinto ` ```futuro_cards `:
  `{"cards":[{"text","kind":"real|near|opposite|distractor","note"}]}` → `futuro_cards`.
- Scenari (passo 5), recinto ` ```futuro_scenarios `:
  `{"scenarios":[{"title","story","steps":[]}]}` (max 3) → `futuro_scenarios`.
- Obiettivo (passo 6), recinto ` ```goal ` riusato da `goal_draft.py` → `goal_draft`;
  salvataggio solo con `POST /user/goals` su azione esplicita.
- Notice: `GET /user/futuro-notice` e
  `/admin/groups/{group_id}/students/{username}/futuro-notice`; POST con
  `?chunk=HASH` per generare un blocco. Risposta: `status` (empty/missing/stale/ready),
  `sections` (motivation, future_attitude, self_perception, values_themes,
  scenario_first_step), `section_titles`, `conversation_prompts`, `notes`,
  `pending_chunks`, `fingerprint`.
- Note: `GET/POST .../futuro-notice/notes` con `{"text": "..."}`; ruoli
  `student` o `teacher`, append-only. Studente solo il proprio; docente della
  classe; altro docente 403.
- Frontend minimo fatto: catalogo (`tool-catalog.ts`, `questionnaires.ts`),
  `interview-path.ts` (`futuro-patto`/`futuro-passo`), illustrazione, i18n 6 lingue.

## File chiave

`backend/futuro_blocks.py`, `backend/futuro_notice.py`, `backend/prompts/futuro_*`,
`backend/routes/futuro.py`, `backend/tests/test_futuro.py`,
`docs/operations/pensare-il-futuro.md`.

## Verifica

`DATABASE_URL=<postgres test> PYTHONPATH=. python3 -m pytest backend/tests/test_futuro.py`
(più `test_prompt_registry`, `test_prompt_health`, `test_prompt_factory_alignment`).
Nessuna chiamata LLM reale.
