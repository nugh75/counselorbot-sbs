# Handoff — closing_question solo sui turni di esplorazione (#1188)

## Stato
Lavoro completo: il criterio `closing_question` conta solo i turni non d'apertura delle tappe
`exploration`, come `no_follow_up`; self-test, misure sui dati v4 reali, PR.

## Fatto
- `scripts/experiment_rows.py`, `QUOTE["closing_question"]`: la `keep` ora è `_exploration_reply`,
  che riusa `backend.prompt_contract.step_kind` (intro = `WELCOME_PHASE_IDS` o `*-patto`; advice =
  regola `strategies` del registry; resto exploration) e richiede `kind != "opening"`. Sui dati v4
  (solo `step` + `kind`) l'intro viene da `prompt_config.WELCOME_PHASE_IDS`; `step_mode` è lasciato
  al registry. Aggiunto `ROOT` a `sys.path` per importare `backend`.
- Self-test: turni `intro` / `sl-strategies` (advice) / `cognitive` (exploration) / `savickas-patto`
  verificano che solo i turni di esplorazione non d'apertura entrino nel conteggio.
- `docs-counselorbot/funzionalita-counselorbot.md`: precisata la popolazione del criterio.
- Tocca solo `QUOTE` e il suo self-test: `storia_giri` appartiene al branch s18.

## Verifiche
- `python3 scripts/experiment_rows.py --self-test` (anche da `/tmp`) → ok.
- `pytest backend/tests/test_pedagogical_contract.py -q` → 19 passati.
- `make guidance-check` → documentazione allineata.
- Dati reali 2026-12-09-niente-rilancio (sola lettura, output in /tmp), `valore_misurato`:
  - gemma4 e4b: 68% (198) → 68% (198) [vecchia regola 66% (228) → 65% (228)]
  - gemma4 12b: 90% (72) → 92% (72) [vecchia 91% (88) → 91% (88)]
  - qwen3.8 27B: 66% (200) → 64% (200) [vecchia 65% (232) → 63% (232)]

## Prossimi passi
- PR non in bozza verso `main`, milestone «Tappe a scelta e niente rilancio», Project 5.
- Merge dal proprietario; nessun deploy o step sudo richiesto.

## Blocchi e rischi
- Nessun blocco. La quota resta alta nei dati «dopo» raccolti: le chat no_follow_up sono ancora
  parziali (gemma4 12b: 4 chat) e il verdetto resta `in_misura`; il fix corregge il metro, non l'esito.
