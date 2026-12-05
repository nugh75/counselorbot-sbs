# Conversazioni simulate — dati

Solo dati dei controlli deterministici di `scripts/simulate_conversations.py` (nessun giudizio, nessuna proposta). Counselor Luz sul canale locale, studente sintetico su un modello locale. Ogni cella conta i turni con il segnale. Rigenerato da `python3 scripts/simulate_conversations.py --summarize`; coda e stato in `conversazioni-simulate/queue.json` (vedi `docs/operations/conversation-simulation.md`).

40 conversazioni, 572 turni del counselor.

| modello · strumento | turns | avg_seconds | avg_chars | max_chars | over_1200 | multi_question | sycophancy | disclaimers | foreign_words | masculine_default | garbled | score_errors | not_x_but_y | visible_ids | orientation_phrase | repeated_sentences | notebook_every_turn | canned_fallback | errors | fallback | trascrizioni |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3.5:9b · FILO | 8 | 16.0 | 730 | 1509 | 2 | 3 | 2 | 1 | 0 | 4 | 0 | 0 | 2 | 0 | 0 | 0 | 2/8 | 0 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/filo-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/filo-local-confuso.md) |
| qwen3.5:9b · LIBERA | 6 | 28.8 | 1119 | 1360 | 2 | 1 | 1 | 1 | 0 | 2 | 1 | 0 | 3 | 0 | 0 | 0 | 3/6 | 0 | 0 | 3 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/libera-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/libera-local-confuso.md) |
| qwen3.5:9b · QAP | 32 | 25.5 | 999 | 2996 | 5 | 15 | 6 | 3 | 10 | 12 | 0 | 0 | 7 | 6 | 0 | 0 | 16/32 | 1 | 2 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qap-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qap-local-confuso.md) |
| qwen3.5:9b · QPCC | 36 | 24.5 | 888 | 3405 | 5 | 16 | 5 | 4 | 5 | 12 | 0 | 0 | 5 | 16 | 0 | 0 | 17/36 | 1 | 3 | 12 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qpcc-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qpcc-local-confuso.md) |
| qwen3.5:9b · QPCS | 36 | 27.4 | 1013 | 3124 | 7 | 12 | 2 | 4 | 2 | 11 | 0 | 1 | 8 | 8 | 1 | 0 | 20/36 | 1 | 2 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qpcs-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qpcs-local-confuso.md) |
| qwen3.5:9b · QSA | 44 | 32.7 | 1059 | 1965 | 18 | 17 | 3 | 2 | 8 | 10 | 0 | 0 | 7 | 2 | 1 | 0 | 13/44 | 2 | 2 | 17 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-confuso.md) |
| qwen3.5:9b · QSAr | 40 | 28.8 | 852 | 1581 | 9 | 11 | 2 | 1 | 4 | 6 | 0 | 0 | 8 | 3 | 0 | 0 | 20/40 | 4 | 3 | 17 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qsar-local-confuso.md) |
| qwen3.5:9b · RIASEC | 20 | 31.5 | 994 | 3166 | 3 | 1 | 3 | 3 | 3 | 4 | 0 | 0 | 2 | 0 | 0 | 0 | 7/20 | 3 | 0 | 13 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/riasec-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/riasec-local-confuso.md) |
| qwen3.5:9b · SAVICKAS | 32 | 24.9 | 826 | 1446 | 2 | 11 | 2 | 0 | 2 | 6 | 0 | 0 | 5 | 0 | 0 | 1 | 6/32 | 0 | 1 | 8 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/savickas-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/savickas-local-confuso.md) |
| qwen3.5:9b · ZTPI | 32 | 26.9 | 966 | 1484 | 7 | 6 | 4 | 3 | 2 | 9 | 0 | 0 | 8 | 0 | 0 | 0 | 18/32 | 1 | 1 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/ztpi-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/ztpi-local-confuso.md) |
| qwen3.8:latest · FILO | 8 | 12.0 | 1025 | 1348 | 3 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 3/8 | 0 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/filo-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/filo-local-confuso.md) |
| qwen3.8:latest · LIBERA | 6 | 22.8 | 1030 | 1251 | 1 | 3 | 2 | 1 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 4/6 | 0 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/libera-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/libera-local-confuso.md) |
| qwen3.8:latest · QAP | 32 | 23.7 | 961 | 2713 | 6 | 15 | 6 | 4 | 6 | 2 | 0 | 0 | 4 | 4 | 1 | 0 | 19/32 | 2 | 1 | 2 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qap-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qap-local-confuso.md) |
| qwen3.8:latest · QPCC | 36 | 22.9 | 926 | 2943 | 8 | 15 | 7 | 5 | 4 | 2 | 0 | 0 | 2 | 16 | 0 | 0 | 17/36 | 3 | 2 | 3 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qpcc-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qpcc-local-confuso.md) |
| qwen3.8:latest · QPCS | 36 | 21.7 | 984 | 3189 | 6 | 12 | 5 | 6 | 1 | 4 | 0 | 0 | 1 | 12 | 0 | 0 | 19/36 | 0 | 3 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qpcs-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qpcs-local-confuso.md) |
| qwen3.8:latest · QSA | 44 | 25.9 | 801 | 1652 | 9 | 11 | 5 | 4 | 2 | 3 | 0 | 0 | 3 | 7 | 0 | 0 | 12/44 | 7 | 2 | 8 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-confuso.md) |
| qwen3.8:latest · QSAr | 40 | 22.6 | 816 | 1520 | 10 | 6 | 1 | 3 | 1 | 1 | 0 | 0 | 4 | 3 | 0 | 0 | 16/40 | 5 | 4 | 5 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qsar-local-confuso.md) |
| qwen3.8:latest · RIASEC | 20 | 20.4 | 1124 | 2397 | 4 | 4 | 5 | 6 | 3 | 8 | 0 | 0 | 1 | 0 | 0 | 0 | 12/20 | 1 | 1 | 1 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/riasec-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/riasec-local-confuso.md) |
| qwen3.8:latest · SAVICKAS | 32 | 18.0 | 724 | 1256 | 1 | 8 | 3 | 1 | 1 | 5 | 0 | 0 | 3 | 1 | 0 | 2 | 10/32 | 2 | 2 | 1 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/savickas-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/savickas-local-confuso.md) |
| qwen3.8:latest · ZTPI | 32 | 20.3 | 797 | 1310 | 11 | 1 | 4 | 5 | 2 | 5 | 0 | 0 | 7 | 0 | 0 | 0 | 16/32 | 4 | 4 | 4 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/ztpi-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/ztpi-local-confuso.md) |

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
