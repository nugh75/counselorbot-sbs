# Handoff — Blocchi di teoria rimossi per intero (#58)

## Stato
Lavoro completo sul branch `fix/compaction-theory-blocks-58`. Test nuovi e
famiglia prompt verdi; PR da aprire (non mergiare).

## Obiettivo
Con `compact=true` la teoria facoltativa viene eliminata per intero, senza
fermarsi all'intestazione interna (`[PELLEREY …]`, `[… FRAME]`). Mandato dello
step, evidenze personali, fonti certificate e contratti JSON restano.

## Modifiche principali
- `backend/model_context.py`: `_without_background` riceve il frammento `meta`
  e lo elimina per intero; fallback senza metadati salta l'intestazione che apre
  il blocco. Le due chiamate in `fit_context` passano `fragments["meta"]`.
- `backend/tests/test_compaction_theory_58.py`: 4 test (bug, blocchi protetti,
  fallback, parità chat/streaming/anteprima/Prompt Lab). Tutti fallivano su
  `origin/main`, ora verdi.
- `docs/prompting/compaction-theory-58.md`: confronto statico 12 strumenti × 6
  lingue. Teoria rimossa per intero 12 → 81 turni per lingua; residuo 69 → 0;
  −4,51% token sui 101 turni d'ingresso (≈ −29.3k per lingua).
- `docs-counselorbot/funzionalita-counselorbot.md`: nota sul comportamento
  compatto visibile in Generale → Contesto per modello.

## Test
- `test_compaction_theory_58.py`: 4 passed.
- Famiglia prompt + contesto/chat preparation (313 passed, 2 skipped). Unico
  fallimento: `test_live_audit_fallback_receives_original_history`, già noto e
  dovuto al modello PII locale non disponibile (riprodotto su `origin/main` in
  #57).
- `python3 scripts/check-platform-guidance.py --base origin/main`: passato.
- Postgres effimero `s11-58-pg` (porta 127.0.0.1:55460), rimosso a fine lavoro.

## Testi personalizzati
Nessun testo DB toccato; i default di fabbrica non cambiano, quindi #776 non
serve.

## Prossimo passo
Aprire PR «fix: remove complete optional theory blocks during compaction»
(Closes #58), project 5. Nessun sudo, nessun deploy.
