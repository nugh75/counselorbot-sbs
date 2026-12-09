# Handoff — giro v4 chat simulate (#1167)

Agente: s11-giro-v4 · branch `test/round-v4` · task 9fb83dee

## Stato
Giro v4 avviato 2026-12-09 17:20: 1 blocco fatto, 191 in coda (~11 min/blocco), fine stimata 2026-12-11 ~04:30
(più i salti quando la produzione usa Ollama). Agente fermo: il Timoniere controlla il runner e riprende per i verdetti.

## Fatto
- Simulatore, runner, criterio `quota_max`: PR #1176 (non mergiata). Runner su script di `test/round-v4`
  (commit locali su `chore/conversation-simulation`), crontab invariato (backup `.convsim/crontab.backup-2026-12-09`).
- test-env = main 6c5b31c1 (F1-F6) + PR 1136/1137/1138/1147; backend e frontend di test ricostruiti, /health ok, chiavi riconosciute.
- Coda: gemelle nuove intercalate prima→dopo: v4-base/v4-nofollowup (48+48), v4-hold (24, prima = v4-base QSA/QPCC),
  v4-tappe/v4-sceltatappe (24+24), v4-copertura (24). Schede in `docs/audit/esperimenti/2026-12-09-*`, giro in `2026-12-09-giro-v4/` (`accoda.py`).

## Verifiche
- `pytest scripts/tests/` 28 ok; self-test simulatore ed experiment_rows ok.
- Blocco 1 (e4b, no_follow_up, QSA confuso): directive accesa nel DB di test, closing 12/18, ma sintesi 502
  `synthesis_context` (output_limit su e4b e 12b) → bug registrato nel diario (sospetto, media).

## Prossimi passi
1. Timoniere: seguire il runner; se il 502 di sintesi si ripete, valutare correzione prima delle coppie tappe.
2. Lettura verdetti in Ricerca → Modifiche; #1167 resta aperta; dopo il merge di #1176 riallineare il runner da main.

## Blocchi e rischi
- Controlli tappe a parole (`stage_announced` 2/72 sul v3): verifica umana a campione.
- Turni di trattenuta pochi per chat: verdetto hold da leggere col numero di turni.
