# Conversazioni simulate — dati

Solo dati dei controlli deterministici di `scripts/simulate_conversations.py` (nessun giudizio, nessuna proposta). Counselor Luz sul canale locale, studente sintetico su un modello locale. Ogni cella conta i turni con il segnale. Rigenerato da `python3 scripts/simulate_conversations.py --summarize`; coda e stato in `conversazioni-simulate/queue.json` (vedi `docs/operations/conversation-simulation.md`).

4 conversazioni, 88 turni del counselor.

| modello · strumento | turns | avg_seconds | avg_chars | max_chars | over_1200 | multi_question | sycophancy | disclaimers | foreign_words | masculine_default | garbled | score_errors | not_x_but_y | visible_ids | orientation_phrase | repeated_sentences | notebook_every_turn | canned_fallback | errors | fallback | trascrizioni |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3.5:9b · QSA | 44 | 32.7 | 1059 | 1965 | 18 | 17 | 3 | 2 | 8 | 10 | 0 | 0 | 7 | 2 | 1 | 0 | 13/44 | 2 | 2 | 17 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-confuso.md) |
| qwen3.8:latest · QSA | 44 | 25.9 | 801 | 1652 | 9 | 11 | 5 | 4 | 2 | 3 | 0 | 0 | 3 | 7 | 0 | 0 | 12/44 | 7 | 2 | 8 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-confuso.md) |

## Legenda

- `turns`: turni del counselor
- `avg_seconds`: secondi medi per turno
- `avg_chars`: caratteri medi
- `max_chars`: caratteri massimi
- `over_1200`: turni oltre 1200 caratteri
- `multi_question`: turni con più di una domanda
- `sycophancy`: frasi di piaggeria da lista
- `disclaimers`: disclaimer vietati da lista
- `foreign_words`: parole inglesi in testo italiano
- `masculine_default`: maschile per genere non dichiarato
- `garbled`: testo corrotto o altri alfabeti
- `score_errors`: punteggio di un fattore diverso dal vero
- `not_x_but_y`: formula «non è X, ma Y»
- `visible_ids`: ID, codici o marcatori visibili
- `orientation_phrase`: frase di orientamento del percorso
- `repeated_sentences`: frase lunga ripetuta dal turno precedente
- `notebook_every_turn`: turni che citano il taccuino / totale
- `canned_fallback`: testo di ripiego del backend (tutti i modelli senza testo visibile)
- `errors`: risposte vuote o errori HTTP
- `fallback`: chiamate registrate con un modello diverso da quello del blocco (ripiego, anche fallito)

## Riferimento (API, non aggregato)

Prime prove del 2026-12-05 con studente e giudice via API (OpenRouter) e un counselor sul canale API: restano come riferimento, non entrano nella tabella.

- [qsa-api-prolisso](conversazioni-simulate/riferimento-api/qsa-api-prolisso.md)
- [qsa-local-brevissimo](conversazioni-simulate/riferimento-api/qsa-local-brevissimo.md)
- [riasec-api-inglese](conversazioni-simulate/riferimento-api/riasec-api-inglese.md)
- [riasec-local-refusi](conversazioni-simulate/riferimento-api/riasec-local-refusi.md)
- [ztpi-api-consigli-subito](conversazioni-simulate/riferimento-api/ztpi-api-consigli-subito.md)
- [ztpi-local-confuso](conversazioni-simulate/riferimento-api/ztpi-local-confuso.md)
