# Conversazioni simulate — dati

Solo dati dei controlli deterministici di `scripts/simulate_conversations.py` (nessun giudizio, nessuna proposta). Counselor Luz sul canale locale, studente sintetico su un modello locale. Ogni cella conta i turni con il segnale. Ragionamento `on`/`off` = `disable_thinking` spento/acceso sul preset del counselor (DB di test); con `on` il backend lo spegne comunque nei passi di presentazione e ne limita la riserva sui modelli locali. Rigenerato da `python3 scripts/simulate_conversations.py --summarize`; coda e stato in `conversazioni-simulate/queue.json` (vedi `docs/operations/conversation-simulation.md`).

53 conversazioni, 844 turni del counselor.

| modello · ragionamento · strumento | turns | avg_seconds | avg_chars | max_chars | over_1200 | multi_question | sycophancy | disclaimers | foreign_words | masculine_default | garbled | score_errors | not_x_but_y | visible_ids | orientation_phrase | repeated_sentences | notebook_every_turn | canned_fallback | reasoning_only | errors | fallback | trascrizioni |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma4:12b · off · QSA | 44 | 10.4 | 1361 | 1904 | 33 | 8 | 6 | 1 | 2 | 7 | 0 | 0 | 15 | 0 | 1 | 0 | 22/44 | 0 | 0/44 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/gemma4_12b-off/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_12b-off/qsa-local-confuso.md) |
| gemma4:12b · on · QSA | 44 | 46.9 | 998 | 1873 | 18 | 1 | 3 | 2 | 2 | 3 | 0 | 0 | 10 | 6 | 0 | 0 | 12/44 | 5 | 13/50 | 2 | 8 | [brevissimo](conversazioni-simulate/modelli/gemma4_12b/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_12b/qsa-local-confuso.md) |
| gemma4:12b · on · QSAr | 40 | 41.0 | 1089 | 1540 | 22 | 3 | 1 | 1 | 3 | 5 | 0 | 0 | 9 | 0 | 0 | 0 | 13/40 | 0 | 5/42 | 3 | 5 | [brevissimo](conversazioni-simulate/modelli/gemma4_12b/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_12b/qsar-local-confuso.md) |
| gemma4:12b · on · ZTPI | 16 | 32.8 | 1121 | 1861 | 6 | 0 | 0 | 1 | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 5/16 | 0 | 1/17 | 1 | 1 | [brevissimo](conversazioni-simulate/modelli/gemma4_12b/ztpi-local-brevissimo.md) |
| gemma4:e4b · off · QSA | 44 | 7.0 | 1332 | 1919 | 31 | 6 | 3 | 2 | 9 | 1 | 0 | 0 | 8 | 0 | 0 | 0 | 13/44 | 0 | 0/44 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/gemma4_e4b-off/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_e4b-off/qsa-local-confuso.md) |
| gemma4:e4b · on · QSA | 44 | 11.0 | 1398 | 2040 | 37 | 8 | 3 | 1 | 10 | 7 | 0 | 1 | 19 | 0 | 0 | 0 | 10/44 | 0 | 0/44 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/gemma4_e4b/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_e4b/qsa-local-confuso.md) |
| gemma4:e4b · on · QSAr | 40 | 10.0 | 1317 | 1863 | 26 | 7 | 6 | 4 | 6 | 4 | 0 | 0 | 13 | 0 | 0 | 0 | 8/40 | 0 | 0/40 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/gemma4_e4b/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/gemma4_e4b/qsar-local-confuso.md) |
| qwen3.5:9b · on · FILO | 8 | 16.0 | 730 | 1509 | 2 | 3 | 2 | 1 | 0 | 4 | 0 | 0 | 2 | 0 | 0 | 0 | 2/8 | 0 | 0/0 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/filo-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/filo-local-confuso.md) |
| qwen3.5:9b · on · LIBERA | 6 | 28.8 | 1119 | 1360 | 2 | 1 | 1 | 1 | 0 | 2 | 1 | 0 | 3 | 0 | 0 | 0 | 3/6 | 0 | 3/9 | 0 | 3 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/libera-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/libera-local-confuso.md) |
| qwen3.5:9b · on · QAP | 32 | 25.5 | 999 | 2996 | 5 | 15 | 6 | 3 | 10 | 12 | 0 | 0 | 7 | 6 | 0 | 0 | 16/32 | 1 | 9/39 | 2 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qap-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qap-local-confuso.md) |
| qwen3.5:9b · on · QPCC | 36 | 24.5 | 888 | 3405 | 5 | 16 | 5 | 4 | 5 | 12 | 0 | 0 | 5 | 16 | 0 | 0 | 17/36 | 1 | 13/46 | 3 | 12 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qpcc-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qpcc-local-confuso.md) |
| qwen3.5:9b · on · QPCS | 36 | 27.4 | 1013 | 3124 | 7 | 12 | 2 | 4 | 2 | 11 | 0 | 1 | 8 | 8 | 1 | 0 | 20/36 | 1 | 10/43 | 2 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qpcs-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qpcs-local-confuso.md) |
| qwen3.5:9b · on · QSA | 44 | 32.7 | 1059 | 1965 | 18 | 17 | 3 | 2 | 8 | 10 | 0 | 0 | 7 | 2 | 1 | 0 | 13/44 | 2 | 19/59 | 2 | 17 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qsa-local-confuso.md) |
| qwen3.5:9b · on · QSAr | 40 | 28.8 | 852 | 1581 | 9 | 11 | 2 | 1 | 4 | 6 | 0 | 0 | 8 | 3 | 0 | 0 | 20/40 | 4 | 19/55 | 3 | 17 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/qsar-local-confuso.md) |
| qwen3.5:9b · on · RIASEC | 20 | 31.5 | 994 | 3166 | 3 | 1 | 3 | 3 | 3 | 4 | 0 | 0 | 2 | 0 | 0 | 0 | 7/20 | 3 | 14/33 | 0 | 13 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/riasec-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/riasec-local-confuso.md) |
| qwen3.5:9b · on · SAVICKAS | 32 | 24.9 | 826 | 1446 | 2 | 11 | 2 | 0 | 2 | 6 | 0 | 0 | 5 | 0 | 0 | 1 | 6/32 | 0 | 8/39 | 1 | 8 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/savickas-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/savickas-local-confuso.md) |
| qwen3.5:9b · on · ZTPI | 32 | 26.9 | 966 | 1484 | 7 | 6 | 4 | 3 | 2 | 9 | 0 | 0 | 8 | 0 | 0 | 0 | 18/32 | 1 | 10/40 | 1 | 9 | [brevissimo](conversazioni-simulate/modelli/qwen3.5_9b/ztpi-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.5_9b/ztpi-local-confuso.md) |
| qwen3.8:latest · on · FILO | 8 | 12.0 | 1025 | 1348 | 3 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 3/8 | 0 | 0/0 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/filo-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/filo-local-confuso.md) |
| qwen3.8:latest · on · LIBERA | 6 | 22.8 | 1030 | 1251 | 1 | 3 | 2 | 1 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 4/6 | 0 | 0/6 | 0 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/libera-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/libera-local-confuso.md) |
| qwen3.8:latest · on · QAP | 32 | 23.7 | 961 | 2713 | 6 | 15 | 6 | 4 | 6 | 2 | 0 | 0 | 4 | 4 | 1 | 0 | 19/32 | 2 | 2/31 | 1 | 2 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qap-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qap-local-confuso.md) |
| qwen3.8:latest · on · QPCC | 36 | 22.9 | 926 | 2943 | 8 | 15 | 7 | 5 | 4 | 2 | 0 | 0 | 2 | 16 | 0 | 0 | 17/36 | 3 | 3/34 | 2 | 3 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qpcc-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qpcc-local-confuso.md) |
| qwen3.8:latest · on · QPCS | 36 | 21.7 | 984 | 3189 | 6 | 12 | 5 | 6 | 1 | 4 | 0 | 0 | 1 | 12 | 0 | 0 | 19/36 | 0 | 0/33 | 3 | 0 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qpcs-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qpcs-local-confuso.md) |
| qwen3.8:latest · on · QSA | 44 | 25.9 | 801 | 1652 | 9 | 11 | 5 | 4 | 2 | 3 | 0 | 0 | 3 | 7 | 0 | 0 | 12/44 | 7 | 9/44 | 2 | 8 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qsa-local-confuso.md) |
| qwen3.8:latest · on · QSAr | 40 | 22.6 | 816 | 1520 | 10 | 6 | 1 | 3 | 1 | 1 | 0 | 0 | 4 | 3 | 0 | 0 | 16/40 | 5 | 5/37 | 4 | 5 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/qsar-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/qsar-local-confuso.md) |
| qwen3.8:latest · on · RIASEC | 20 | 20.4 | 1124 | 2397 | 4 | 4 | 5 | 6 | 3 | 8 | 0 | 0 | 1 | 0 | 0 | 0 | 12/20 | 1 | 1/20 | 1 | 1 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/riasec-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/riasec-local-confuso.md) |
| qwen3.8:latest · on · SAVICKAS | 32 | 18.0 | 724 | 1256 | 1 | 8 | 3 | 1 | 1 | 5 | 0 | 0 | 3 | 1 | 0 | 2 | 10/32 | 2 | 1/30 | 2 | 1 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/savickas-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/savickas-local-confuso.md) |
| qwen3.8:latest · on · ZTPI | 32 | 20.3 | 797 | 1310 | 11 | 1 | 4 | 5 | 2 | 5 | 0 | 0 | 7 | 0 | 0 | 0 | 16/32 | 4 | 4/29 | 4 | 4 | [brevissimo](conversazioni-simulate/modelli/qwen3.8_latest/ztpi-local-brevissimo.md), [confuso](conversazioni-simulate/modelli/qwen3.8_latest/ztpi-local-confuso.md) |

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
- `reasoning_only`: tentativi del modello finiti con solo ragionamento, senza testo visibile / tentativi con esito registrato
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
