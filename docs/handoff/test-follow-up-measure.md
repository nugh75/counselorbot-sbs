# Handoff — test/follow-up-measure

Subagente `s5-misura-rilancio`. Issue #1159 (F1 del piano tappe a scelta / niente rilancio).
Worktree `/home/nugh75/counselorbot-sbs-follow-up-measure`, branch `test/follow-up-measure`.

## Stato

F1 implementato e testato; misura di base del terzo giro calcolata in sola lettura.
Nessun cambio di prodotto (solo simulatore e documentazione). Pronto per PR.

## Fatto

- `scripts/simulate_conversations.py`: `ends_with_question`; `turn_checks` registra
  `closing_question` e `hold_closing_question` (trattenuta = richiesta di sintesi/pausa
  rilevata con `backend.control_markers.guided_hold_intent`); `apply_checks` marca
  `hold` sul turno; `aggregate` aggiunge le due quote per modello · ragionamento · strumento;
  legenda e intestazione trascrizione (`trattenuta`) aggiornate.
- Test: 4 nuovi test in `scripts/tests/test_simulate_conversations.py` + asserzioni in
  `--self-test` (test prima del codice).
- `docs/operations/conversation-simulation.md`: sezione «Domande di chiusura» con la base.

## Verifiche

- `python3 scripts/simulate_conversations.py --self-test` → ok
- `python3 -m pytest scripts/tests/test_simulate_conversations.py -q` → 10 passed
- `make guidance-check` → documentazione allineata
- Base terzo giro (`modelli/*-v3-ripresa/`, 48 conv, sola lettura): closing_question
  556/739 (75%), hold_closing_question 10/17 (59%); per modello/strumento nel doc e in PR.

## Prossimi passi

- PR non in bozza verso `main`, milestone «Tappe a scelta e niente rilancio», project 5.
- Timoniere riporta la base nel diario degli esperimenti.
- F2 (`no_follow_up`) usa questa misura (quota non d'apertura) come «prima».

## Blocchi e rischi

- Il simulatore ora importa `backend.control_markers` (namespace package leggero): serve
  che backend/ sia presente accanto a `scripts/` (vero in ogni checkout del repo).
- Base reale 75%, non il 90-100% atteso dal piano: è il dato, non un difetto del misuratore.
