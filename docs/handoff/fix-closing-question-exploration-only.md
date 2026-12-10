# Handoff — closing_question solo sui turni di esplorazione (#1188)

## Stato
Lavoro completo: il criterio `closing_question` conta solo i turni non d'apertura delle tappe
`exploration`, come `no_follow_up`; mappa statica dei tipi di step, test di allineamento, misure
sui dati v4 reali, PR.

## Fatto
- `scripts/step_kinds.json` (nuovo): mappa versionata `step id → intro/exploration/advice`, letta
  da `experiment_rows.py`. Lo script gira sull'host (cron della simulazione) con il python di
  sistema senza sqlalchemy, quindi **non importa il backend**.
- `scripts/experiment_rows.py`, `QUOTE["closing_question"]`: la `keep` è `_exploration_reply`, che
  richiede `kind != "opening"` e tipo `exploration` dalla mappa; step assente dalla mappa →
  `exploration` (i passi personalizzati esplorano).
- `backend/tests/test_step_kinds_map.py` (nuovo): per tutti gli step del registry + alias di fase
  ricalcola con `backend.prompt_contract.step_kind` e fallisce se la mappa diverge.
- Self-test: turni `intro` / `sl-strategies` (advice) / `cognitive` (exploration) / `savickas-patto`.
- `docs-counselorbot/funzionalita-counselorbot.md`: precisata la popolazione del criterio.
- Tocca solo `QUOTE` e il suo self-test: `storia_giri` appartiene al branch s18.

## Verifiche
- `python3 -I scripts/experiment_rows.py --self-test` (fuori venv, senza sqlalchemy) → ok.
- `pytest backend/tests/test_step_kinds_map.py backend/tests/test_pedagogical_contract.py -q` →
  2 + 19 passati.
- `make guidance-check` → documentazione allineata.
- Dati reali 2026-12-09-niente-rilancio con `python3 -I` (sola lettura, output `/tmp`),
  `closing_question` prima → dopo (vecchia regola tra parentesi):
  - gemma4 e4b: 69% (222) → 70% (222) [vecchia 67% (252) → 67% (252)]
  - gemma4 12b: 90% (72) → 92% (72) [vecchia 91% (88) → 91% (88)]
  - qwen3.8 27B: 68% (224) → 65% (224) [vecchia 67% (256) → 64% (256)]

## Prossimi passi
- PR #1190 (stesso branch) aggiornata con l'approccio a mappa statica e le quote sopra.
- Merge dal proprietario; nessun deploy o step sudo richiesto.

## Blocchi e rischi
- Nessun blocco. La quota resta alta nei dati «dopo» raccolti: le chat no_follow_up sono ancora
  parziali (gemma4 12b: 4 chat) e il verdetto resta `in_misura`; il fix corregge il metro, non l'esito.
