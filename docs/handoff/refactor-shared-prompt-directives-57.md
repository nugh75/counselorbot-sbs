# Handoff — Direttive condivise una sola sede (#57)

## Stato
Lavoro completo sul branch `refactor/shared-prompt-directives-57`.
Test nuovi e pertinenti verdi; PR da aprire (non mergiare).

## Obiettivo
Regole comuni (una domanda, formato, spiegazioni, disclaimer, niente teoria non
richiesta) in una sola sede: il contratto di turno. I contratti di fase e la chat
libera non le ripetono più. Step invariati nei loro obiettivi/domande/fattori.
Testi personalizzati del DB mai riscritti: propagazione via #776.

## Modifiche principali
- `backend/prompt_contract.py`: costanti `ONE_OPEN_QUESTION`, `OPEN_PROMPTS`,
  `EXPLANATIONS_POLICY`, `NO_UNSOLICITED`, `NO_DISCLAIMERS`, `COMMON_RULES`;
  rimosse le copie dai contratti `_facilitation_contract`,
  `_self_questioning_contract`, `_objective_focus_contract`.
- `backend/prompt_registry.py`: evidenza della regola domanda aggiornata.
- `backend/prompts/default_system_prompt_free_chat.md`: tolte le regole già nel
  contratto di chat libera (primi 80 caratteri invariati).
- `backend/prompt_factory_legacy.json`: hash precedente del prompt chat libera.
- Test aggiornati: `test_prompt_one_question_format.py`,
  `test_lean_envelope_focus.py`, `test_facilitation_contract.py`,
  `test_prompt_usage.py`. Nuovo: `test_shared_directives_57.py`.
- Docs: `docs/prompting/shared-directives-57.md` (confronto statico token,
  12 strumenti × 6 lingue, per-step), guida funzionalità.

## Verifiche
- `PYTHONPATH=. python3 -m pytest backend/tests/test_shared_directives_57.py ...`
  (57 test nei file toccati/pertinenti: verdi).
- Token: −2,89% complessivo sui 101 turni d'ingresso × 6 lingue; −414 token per
  turno con contratto di fase, −129 per Obiettivo, −15 descrittivi, −116 chat libera.
- Fallimento preesistente (non causato): `test_live_audit_fallback_receives_original_history`
  riprodotto anche su `origin/main` in questo ambiente (PII locale non disponibile).

## Prossimo passo
Aprire PR «refactor: consolidate shared prompt directives» (Closes #57), project 5.
Dopo il merge, in deploy compariranno proposte #776 per la chat libera se
personalizzata.
