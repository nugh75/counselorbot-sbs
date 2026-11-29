# Handoff — #60 segnale di transizione step

Branch `refactor/step-transition-reinforcement-60` (da `origin/main` con #57‑#59). PR da aprire, non mergiata.

## Stato

- [x] Prove A/B con Ollama locale: QPCS e IDEA, `it`/`en`/`sv`, contesto con e senza cronologia, `qwen3.8:latest` + `gemma4-12b:latest`, 48 chiamate sequenziali.
- [x] B implementato come default: mandato completo una volta nel system, `STEP_TRANSITION_SIGNAL` nel turno utente. Toggle `step_transition_signal=full` ripristina A.
- [x] Test `backend/tests/test_step_transition_60.py` (5 passed) + suite prompt pertinenti (307 passed).
- [x] Report `docs/prompting/step-transition-60.md`; output grezzi in `/tmp/s18-runs/`.
- [ ] Commit, PR REST, `gh project item-add 5`, notifica Diario, auto-chiusura task.

## Esito prove

- QPCS: A 12/12, B 12/12.
- IDEA: A 10/12 (2 aperture sbagliate nel contesto freddo), B 12/12.
- Token ingresso medi: QPCS −228 (−3,0%), IDEA −90 (−1,6%).
- Latenza locale secondaria: QPCS ~1,9→~1,5 s, IDEA ~2,2→~1,9 s.

## Verifiche

Postgres effimero `s18-pg` (porta 5437), `env -u OLLAMA_BASE_URL` (l'env host
puntava a un Ollama non locale e faceva scattare il filtro PII nei test):

```sh
PYTHONPATH=. python3 -m pytest backend/tests/test_step_transition_60.py \
  backend/tests/test_chat_preparation.py backend/tests/test_step_personalization_followup.py \
  backend/tests/test_shared_directives_57.py backend/tests/test_compaction_theory_58.py \
  backend/tests/test_auxiliary_calls_59.py backend/tests/test_questionnaire_description.py \
  backend/tests/test_prompt_variants.py
```

Contenitore `s18-pg` da rimuovere prima di chiudere. Deploy e prompt operativi restano separati.
