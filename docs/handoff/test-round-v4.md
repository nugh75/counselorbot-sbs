# Handoff — giro v4 chat simulate (#1167)

Agente: s11-giro-v4 · branch `test/round-v4` · task 9fb83dee

## Stato
In corso: rebuild istanza di test, poi accodamento dei 144 blocchi v4.

## Fatto
- Simulatore (PR da `test/round-v4`): `--stage-order shuffled`, `--free-stages N` per QSA/QSAr;
  controlli `stage_announced`, `missing_stage_content`; runner accende `stage_choice_ui` con `stage_choice`;
  criterio `quota_max` in `experiment_rows.py`.
- Runner (`chore/conversation-simulation`, worktree conversation-sim): script e `backend/control_markers.py`
  presi da `test/round-v4` (commit locali, sotto flock). Crontab invariato, backup in `.convsim/crontab.backup-2026-12-09`.
- `scripts/test-instance.sh sync`: test-env = main (6c5b31c1, F1-F6) + PR 1136/1137/1138/1147.

## Verifiche
- `pytest scripts/tests/` 28 ok; self-test simulatore e experiment_rows ok.
- Base v3 ricalcolata: closing 64-86% per modello, hold 50-63%, stage_announced 2/72.

## Prossimi passi
1. Fine rebuild → /health, chiavi nel DB di test.
2. `accoda.py` + schede `esperimento.json` (attivo_dal = fine rebuild), commit locale nel runner.
3. Primo blocco v4 → controllo log e trascrizione → notify.
4. Timoniere: lettura verdetti in Ricerca → Modifiche; issue #1167 resta aperta.

## Blocchi e rischi
- Gemelle «prima» di no_follow_up/hold = terzo giro (risparmio ~8 h); confondente: altre modifiche di main.
- Controlli tappe a parole: verifica umana a campione.
- Runner su script del branch PR: dopo il merge della PR riallineare da main (contenuto identico).
