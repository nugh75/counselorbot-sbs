# Handoff — fix/local-reasoning-budget

## Stato
PR aperta verso main, da mergiare. Nessun passo manuale (nessun sudo, nessuna migrazione).

## Fatto
- Bug prod 2026-12-04 (log 13858/13860): `ollama/qwen4:latest`, QSA `cognitive`,
  reasoning legacy 6000 + risposta 4000 su finestra 16384 → input disponibile 6128
  < input essenziale ~7500 → `ContextCapacityError` prima dell'invio, anche sul
  ripiego qwen3.8; lo studente riceveva la risposta di ripiego.
- `backend/model_context.py`: `fit_planned_context()` (validazione output + fit).
  Canale locale con finestra nota e reasoning acceso: riserva = min(pianificata,
  `local_reasoning_max_tokens` [default 2048, 0–32768], finestra − 256 − risposta
  − input adattato); sotto 512 → reasoning spento (enabled False, budget 0).
  Storico vecchio e sfondo cedono prima al reasoning; solo se l'essenziale non
  entra la riserva si riduce. Errore solo se non entra nemmeno senza reasoning.
- Report: `context_budget.local_reasoning` (status, riserva pianificata/effettiva,
  tetto, spazio, motivo) e `reasoning_plan.warnings` con
  `local_reasoning_reduced` / `local_reasoning_disabled`.
- Chiamanti: `ai_service._attempt_input` (salva il piano effettivo → Ollama
  `think`/`num_predict` coerenti) e `prompt_audit` (anteprima, warning con testo).
- Canale grande: invariato (test di non regressione).
- Config `local_reasoning_max_tokens` seed in `main.py`, validata in
  `validate_routing_config`. Doc: `docs/operations/model-context-levels.md`, guida.

## Verifiche
- `backend/tests/test_local_reasoning_budget.py` (10 test): il caso reale fallisce
  su main (stesso messaggio «6128 disponibili»), passa col fix.
- Suite mirate contesto/reasoning/ollama: 169 passed.
- Suite completa (Postgres counselorbot_test, env da .env senza dev-backend.sh):
  6281 passed, 93 failed, 22 errors. Rilanciati i 28 file falliti su branch e su
  origin/main: stesso insieme (111) su entrambi → preesistenti/ambientali (schema
  test senza `institutions.created_by`, URL DB/Ollama attesi, graphviz assente).
  Unica differenza: `test_qsa_prompt_battery_static`, test live contro la
  produzione :8088 (codice main) che segnala proprio questo bug su qwen3.8;
  rilanciato passa.
- `make guidance-check`: ok.

## Prossimi passi
- Dopo il deploy, controllare nei log `context_budget.local_reasoning` su Luz.
- Valutare un profilo `model_context_profiles` esplicito per `ollama/qwen4:latest`.

## Blocchi e rischi
- Un modello locale che impone il reasoning riceve comunque `think: false` quando
  la riserva si spegne; potrebbe ragionare dentro la risposta.
- `local_reasoning_max_tokens` è validata solo dal salvataggio admin.
