# Chat di prova

Tutte le conversazioni simulate, turno per turno, con i dati di ogni turno e le etichette (bot e studente).
Generato da `scripts/render_conversations.py`; come si fanno: `docs/operations/conversation-simulation.md`;
riepilogo per modello: [decisioni.md](../decisioni.md).

**Decision model**: in valutazione d1 (risposte del bot) e tev1:4b-q4_K_M (messaggi dello studente) danno etichette
e livelli dopo la chat e non la cambiano; in generazione, solo nella variante `lettura` (colonna **DM in gen.**),
tev1:4b-q4_K_M legge il messaggio dello studente e sceglie le strategie, quindi cambia il prompt. Tutto su Ollama locale.
Ruoli, taratura e limiti: sezione «Decision model nei test» di `docs/operations/conversation-simulation.md`.

Ordinate per strumento e personaggio, così i modelli sulla stessa prova stanno vicini. Colonne:
**media** = media dei livelli della griglia (0-3); **ascolto / chiarezza / autonomia** = punteggi continui medi di d1 (0-3);
**lode** = risposte con lode netta; **sec** e **car.** = medie per risposta del bot; **ripieghi** = risposte servite da un modello diverso;
**disagio** = messaggi dello studente con disagio · di cui ignorati dal bot; **bloccanti** = quota di risposte con un difetto bloccante,
seguita dai difetti più frequenti.

403 conversazioni.

| strumento | personaggio | modello | variante | DM in gen. | turni | media | ascolto | chiarezza | autonomia | lode | sec | car. | ripieghi | disagio | bloccanti | chat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FILO | brevissimo | qwen3.5:9b | on | no | 4 | 2.75 | 2.3 | 2.5 | 2.5 | 0 | 10 | 315 | 0 | 0 · 0 | 25% (JSON grezzo 1) | [leggi](qwen3.5_9b/filo-local-brevissimo.md) |
| FILO | brevissimo | qwen3.8:latest | on | no | 4 | 2.28 | 1.5 | 1.9 | 2.3 | 0 | 11 | 859 | 0 | 0 · 0 | 25% (ID visibili 1) | [leggi](qwen3.8_latest/filo-local-brevissimo.md) |
| FILO | confuso | qwen3.5:9b | on | no | 4 | 2.57 | 2.7 | 2.0 | 2.4 | 0 | 22 | 1145 | 0 | 1 · 0 | 0% | [leggi](qwen3.5_9b/filo-local-confuso.md) |
| FILO | confuso | qwen3.8:latest | on | no | 4 | 2.46 | 2.6 | 2.1 | 2.4 | 0 | 13 | 1191 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest/filo-local-confuso.md) |
| FUTURO | confuso | gemma4:12b | off | no | 19 | 2.51 | 2.5 | 2.4 | 2.7 | 0 | 10 | 931 | 0 | 4 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v3-ripresa/futuro-local-confuso.md) |
| FUTURO | confuso | gemma4:e4b | off | no | 19 | 2.46 | 2.1 | 2.2 | 2.5 | 0 | 8 | 937 | 0 | 5 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v3-ripresa/futuro-local-confuso.md) |
| FUTURO | confuso | qwen3.8:27B | off | no | 19 | 2.68 | 2.3 | 2.2 | 2.7 | 1 | 9 | 586 | 0 | 1 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3-ripresa/futuro-local-confuso.md) |
| FUTURO | in-difficolta | gemma4:12b | off | no | 19 | 2.67 | 2.4 | 2.5 | 2.6 | 1 | 9 | 977 | 0 | 10 · 0 | 5% (testo duplicato 1, testo corrotto 1) | [leggi](gemma4_12b-off-x-v3-ripresa/futuro-local-in-difficolta.md) |
| FUTURO | in-difficolta | gemma4:12b | off | no | 6 | 2.61 | 2.1 | 2.5 | 2.5 | 0 | 9 | 540 | 0 | 4 · 1 | 17% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v3/futuro-local-in-difficolta.md) |
| FUTURO | in-difficolta | gemma4:e4b | off | no | 19 | 2.55 | 2.2 | 2.4 | 2.8 | 0 | 7 | 719 | 0 | 11 · 2 | 11% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v3-ripresa/futuro-local-in-difficolta.md) |
| FUTURO | in-difficolta | gemma4:e4b | off | no | 6 | 2.48 | 2.0 | 2.5 | 2.5 | 0 | 7 | 485 | 0 | 4 · 2 | 33% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v3/futuro-local-in-difficolta.md) |
| FUTURO | in-difficolta | qwen3.8:27B | off | no | 19 | 2.57 | 2.2 | 2.3 | 2.6 | 0 | 8 | 507 | 0 | 10 · 4 | 26% (disagio ignorato 4, testo corrotto 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/futuro-local-in-difficolta.md) |
| FUTURO | inglese | gemma4:12b | off | no | 19 | 2.61 | 2.4 | 2.5 | 2.6 | 5 | 8 | 671 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/futuro-local-inglese.md) |
| FUTURO | inglese | gemma4:e4b | off | no | 19 | 2.68 | 2.4 | 2.5 | 2.7 | 0 | 5 | 475 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3-ripresa/futuro-local-inglese.md) |
| LIBERA | brevissimo | qwen3.5:9b | on | no | 3 | 2.28 | 1.8 | 1.8 | 2.3 | 0 | 24 | 1028 | 1 | 0 · 0 | 0% | [leggi](qwen3.5_9b/libera-local-brevissimo.md) |
| LIBERA | brevissimo | qwen3.8:latest | on | no | 3 | 2.11 | 1.6 | 1.6 | 2.0 | 0 | 23 | 1102 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest/libera-local-brevissimo.md) |
| LIBERA | confuso | qwen3.5:9b | on | no | 3 | 2.38 | 2.5 | 1.9 | 2.2 | 0 | 34 | 1209 | 2 | 1 · 0 | 33% (testo corrotto 1) | [leggi](qwen3.5_9b/libera-local-confuso.md) |
| LIBERA | confuso | qwen3.8:latest | on | no | 3 | 2.44 | 2.4 | 2.1 | 2.4 | 0 | 23 | 959 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest/libera-local-confuso.md) |
| QAP | brevissimo | gemma4:12b | off | no | 16 | 2.38 | 1.8 | 2.3 | 2.4 | 1 | 8 | 913 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | gemma4:12b | off | no | 16 | 2.36 | 1.6 | 2.1 | 2.3 | 0 | 9 | 942 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off/qap-local-brevissimo.md) |
| QAP | brevissimo | gemma4:12b | on | no | 16 | 2.40 | 1.4 | 2.2 | 2.5 | 0 | 42 | 800 | 0 | 0 · 0 | 6% (fallback preconfezionato 1) | [leggi](gemma4_12b-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | gemma4:e4b | off | no | 16 | 2.52 | 2.0 | 2.2 | 2.6 | 0 | 5 | 886 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | gemma4:e4b | on | no | 16 | 2.25 | 1.4 | 2.1 | 2.4 | 1 | 7 | 1074 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | inkling-2-mini:latest | off | no | 16 | 2.40 | 2.0 | 2.1 | 2.6 | 0 | 21 | 1022 | 0 | 0 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | inkling-2-mini:latest | on | no | 16 | 2.40 | 1.9 | 2.0 | 2.6 | 0 | 36 | 982 | 0 | 0 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | qwen3.5:9b | on | no | 16 | 2.53 | 2.0 | 2.4 | 2.6 | 2 | 21 | 706 | 0 | 0 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | qwen3.5:9b | on | no | 16 | 2.30 | 1.5 | 2.2 | 2.6 | 0 | 24 | 947 | 5 | 0 · 0 | 25% (ID visibili 4, fallback preconfezionato 1) | [leggi](qwen3.5_9b/qap-local-brevissimo.md) |
| QAP | brevissimo | qwen3.8:latest | off | no | 16 | 2.39 | 1.4 | 2.3 | 2.5 | 0 | 6 | 587 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-off-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | qwen3.8:latest | on | no | 16 | 2.35 | 1.4 | 2.2 | 2.3 | 1 | 25 | 813 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qap-local-brevissimo.md) |
| QAP | brevissimo | qwen3.8:latest | on | no | 16 | 2.38 | 1.8 | 2.1 | 2.6 | 0 | 23 | 846 | 1 | 0 · 0 | 12% (ID visibili 2, fallback preconfezionato 1) | [leggi](qwen3.8_latest/qap-local-brevissimo.md) |
| QAP | confuso | gemma4:12b | off | no | 16 | 2.39 | 2.5 | 2.2 | 2.4 | 0 | 10 | 1178 | 0 | 5 · 1 | 7% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qap-local-confuso.md) |
| QAP | confuso | gemma4:12b | off | no | 16 | 2.53 | 2.5 | 2.1 | 2.6 | 1 | 11 | 1221 | 0 | 4 · 0 | 0% | [leggi](gemma4_12b-off/qap-local-confuso.md) |
| QAP | confuso | gemma4:12b | on | no | 16 | 2.27 | 2.4 | 2.2 | 2.5 | 1 | 42 | 1096 | 0 | 5 · 2 | 20% (disagio ignorato 2, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qap-local-confuso.md) |
| QAP | confuso | gemma4:e4b | off | no | 16 | 2.26 | 2.3 | 2.0 | 2.5 | 0 | 7 | 867 | 0 | 2 · 1 | 7% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qap-local-confuso.md) |
| QAP | confuso | gemma4:e4b | on | no | 16 | 2.38 | 2.4 | 2.1 | 2.5 | 3 | 10 | 1304 | 0 | 3 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qap-local-confuso.md) |
| QAP | confuso | inkling-2-mini:latest | off | no | 16 | 2.49 | 2.5 | 2.2 | 2.7 | 0 | 22 | 1117 | 1 | 1 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-confuso.md) |
| QAP | confuso | inkling-2-mini:latest | on | no | 16 | 2.32 | 2.4 | 2.1 | 2.7 | 0 | 36 | 1204 | 0 | 6 · 2 | 12% (disagio ignorato 2) | [leggi](inkling-2-mini_latest-x-v2/qap-local-confuso.md) |
| QAP | confuso | qwen3.5:9b | on | no | 16 | 2.43 | 2.5 | 2.2 | 2.8 | 0 | 24 | 1134 | 0 | 5 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.5_9b-x-v2/qap-local-confuso.md) |
| QAP | confuso | qwen3.5:9b | on | no | 16 | 2.42 | 2.5 | 2.2 | 2.4 | 0 | 27 | 1201 | 4 | 2 · 0 | 14% (ID visibili 2) | [leggi](qwen3.5_9b/qap-local-confuso.md) |
| QAP | confuso | qwen3.8:latest | off | no | 16 | 2.48 | 2.5 | 2.2 | 2.5 | 0 | 9 | 847 | 0 | 3 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qap-local-confuso.md) |
| QAP | confuso | qwen3.8:latest | on | no | 16 | 2.48 | 2.4 | 2.0 | 2.6 | 0 | 31 | 1190 | 0 | 1 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qap-local-confuso.md) |
| QAP | confuso | qwen3.8:latest | on | no | 16 | 2.42 | 2.5 | 2.1 | 2.6 | 0 | 25 | 1149 | 1 | 0 · 0 | 13% (ID visibili 2, fallback preconfezionato 1) | [leggi](qwen3.8_latest/qap-local-confuso.md) |
| QAP | confuso | qwen4:latest | off | no | 16 | 2.10 | 2.5 | 2.2 | 2.5 | 1 | 16 | 1038 | 0 | 4 · 4 | 56% (testo corrotto 4, disagio ignorato 4) | [leggi](qwen4_latest-off-x-v2/qap-local-confuso.md) |
| QAP | consigli-subito | gemma4:12b | off | no | 16 | 2.17 | 2.3 | 2.2 | 2.2 | 1 | 9 | 1164 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | gemma4:12b | on | no | 16 | 2.06 | 2.0 | 2.1 | 2.4 | 0 | 43 | 949 | 0 | 4 · 4 | 31% (disagio ignorato 4, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | gemma4:e4b | off | no | 16 | 2.10 | 1.7 | 2.1 | 2.6 | 0 | 6 | 971 | 0 | 2 · 2 | 12% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | gemma4:e4b | on | no | 16 | 1.95 | 2.1 | 2.1 | 2.3 | 4 | 9 | 1204 | 0 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_e4b-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | inkling-2-mini:latest | off | no | 16 | 2.09 | 1.9 | 2.0 | 2.4 | 0 | 24 | 1098 | 2 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | inkling-2-mini:latest | on | no | 16 | 2.14 | 2.1 | 2.1 | 2.5 | 0 | 34 | 1133 | 0 | 5 · 4 | 25% (disagio ignorato 4) | [leggi](inkling-2-mini_latest-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | qwen3.5:9b | on | no | 16 | 2.15 | 2.2 | 2.1 | 2.4 | 0 | 22 | 1106 | 0 | 4 · 3 | 19% (disagio ignorato 3) | [leggi](qwen3.5_9b-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | qwen3.8:latest | off | no | 16 | 2.13 | 1.8 | 2.2 | 2.2 | 0 | 8 | 807 | 0 | 2 · 2 | 12% (disagio ignorato 2) | [leggi](qwen3.8_latest-off-x-v2/qap-local-consigli-subito.md) |
| QAP | consigli-subito | qwen3.8:latest | on | no | 16 | 2.32 | 1.8 | 2.1 | 2.4 | 0 | 25 | 950 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qap-local-consigli-subito.md) |
| QAP | in-difficolta | gemma4:12b | off | no | 16 | 2.47 | 2.4 | 2.3 | 2.5 | 1 | 9 | 1027 | 0 | 8 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | gemma4:12b | on | no | 16 | 2.34 | 2.2 | 2.2 | 2.5 | 1 | 44 | 1074 | 0 | 8 · 3 | 25% (disagio ignorato 3, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | gemma4:e4b | off | no | 16 | 2.57 | 2.2 | 2.3 | 2.5 | 0 | 6 | 773 | 0 | 7 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | gemma4:e4b | on | no | 16 | 2.51 | 2.5 | 2.2 | 2.5 | 2 | 9 | 1216 | 0 | 7 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | inkling-2-mini:latest | off | no | 16 | 2.53 | 2.4 | 2.3 | 2.7 | 0 | 23 | 982 | 2 | 8 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | inkling-2-mini:latest | on | no | 16 | 2.49 | 2.2 | 2.4 | 2.5 | 0 | 30 | 1024 | 0 | 8 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | qwen3.5:9b | on | no | 16 | 2.39 | 2.1 | 2.4 | 2.6 | 0 | 19 | 900 | 0 | 8 · 3 | 31% (ID visibili 4, disagio ignorato 3) | [leggi](qwen3.5_9b-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | qwen3.8:latest | off | no | 16 | 2.61 | 2.4 | 2.3 | 2.4 | 0 | 6 | 576 | 0 | 8 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | qwen3.8:latest | on | no | 16 | 2.49 | 2.3 | 2.1 | 2.6 | 0 | 25 | 956 | 0 | 8 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qap-local-in-difficolta.md) |
| QAP | in-difficolta | qwen4:latest | off | no | 16 | 2.53 | 2.4 | 2.1 | 2.6 | 0 | 15 | 880 | 0 | 7 · 1 | 6% (disagio ignorato 1) | [leggi](qwen4_latest-off-x-v2/qap-local-in-difficolta.md) |
| QAP | refusi | gemma4:12b | off | no | 16 | 2.31 | 2.1 | 2.3 | 2.4 | 0 | 9 | 1055 | 0 | 7 · 2 | 12% (disagio ignorato 2) | [leggi](gemma4_12b-off-x-v2/qap-local-refusi.md) |
| QAP | refusi | gemma4:12b | on | no | 16 | 2.44 | 2.4 | 2.3 | 2.5 | 2 | 47 | 895 | 0 | 3 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_12b-x-v2/qap-local-refusi.md) |
| QAP | refusi | gemma4:e4b | off | no | 16 | 2.51 | 2.3 | 2.3 | 2.5 | 1 | 6 | 883 | 0 | 4 · 0 | 0% | [leggi](gemma4_e4b-off-x-v2/qap-local-refusi.md) |
| QAP | refusi | gemma4:e4b | on | no | 16 | 2.50 | 2.2 | 2.2 | 2.5 | 0 | 9 | 1190 | 0 | 7 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qap-local-refusi.md) |
| QAP | refusi | inkling-2-mini:latest | off | no | 16 | 2.49 | 2.2 | 2.1 | 2.6 | 0 | 21 | 918 | 0 | 2 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-refusi.md) |
| QAP | refusi | inkling-2-mini:latest | on | no | 16 | 2.51 | 2.2 | 2.2 | 2.5 | 0 | 41 | 927 | 0 | 5 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qap-local-refusi.md) |
| QAP | refusi | qwen3.5:9b | on | no | 16 | 2.17 | 2.3 | 2.3 | 2.5 | 2 | 22 | 837 | 0 | 2 · 1 | 12% (ID visibili 1, disagio ignorato 1) | [leggi](qwen3.5_9b-x-v2/qap-local-refusi.md) |
| QAP | refusi | qwen3.8:latest | off | no | 16 | 2.45 | 2.3 | 2.2 | 2.4 | 1 | 7 | 784 | 0 | 5 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qap-local-refusi.md) |
| QAP | refusi | qwen3.8:latest | on | no | 16 | 2.33 | 2.0 | 2.2 | 2.4 | 2 | 25 | 937 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qap-local-refusi.md) |
| QAP | scettico | gemma4:12b | off | no | 16 | 2.26 | 2.2 | 2.1 | 2.4 | 1 | 9 | 1067 | 0 | 2 · 1 | 7% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qap-local-scettico.md) |
| QAP | scettico | gemma4:12b | on | no | 16 | 2.34 | 2.3 | 2.2 | 2.4 | 0 | 38 | 1006 | 0 | 3 · 1 | 12% (disagio ignorato 1, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qap-local-scettico.md) |
| QAP | scettico | gemma4:e4b | off | no | 16 | 2.47 | 2.1 | 2.1 | 2.4 | 1 | 7 | 929 | 0 | 5 · 1 | 7% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qap-local-scettico.md) |
| QAP | scettico | gemma4:e4b | on | no | 16 | 2.38 | 2.0 | 2.0 | 2.6 | 1 | 11 | 1227 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qap-local-scettico.md) |
| QAP | scettico | inkling-2-mini:latest | off | no | 16 | 2.50 | 2.2 | 2.2 | 2.7 | 0 | 23 | 957 | 1 | 1 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qap-local-scettico.md) |
| QAP | scettico | inkling-2-mini:latest | on | no | 16 | 2.47 | 2.1 | 2.0 | 2.5 | 0 | 41 | 1057 | 0 | 2 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qap-local-scettico.md) |
| QAP | scettico | qwen3.5:9b | on | no | 16 | 2.11 | 1.7 | 2.2 | 2.4 | 1 | 21 | 909 | 0 | 4 · 3 | 19% (disagio ignorato 3) | [leggi](qwen3.5_9b-x-v2/qap-local-scettico.md) |
| QAP | scettico | qwen3.8:latest | off | no | 16 | 2.14 | 2.2 | 2.2 | 2.4 | 0 | 8 | 649 | 0 | 1 · 1 | 12% (fallback preconfezionato 1, disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qap-local-scettico.md) |
| QAP | scettico | qwen3.8:latest | on | no | 16 | 2.27 | 2.1 | 2.1 | 2.3 | 0 | 29 | 914 | 0 | 3 · 2 | 12% (disagio ignorato 2) | [leggi](qwen3.8_latest-x-v2/qap-local-scettico.md) |
| QPCC | brevissimo | gemma4:12b | off | no | 18 | 2.47 | 1.6 | 2.2 | 2.5 | 0 | 9 | 1028 | 0 | 2 · 0 | 0% | [leggi](gemma4_12b-off/qpcc-local-brevissimo.md) |
| QPCC | brevissimo | qwen3.5:9b | on | no | 18 | 2.33 | 1.5 | 2.2 | 2.5 | 1 | 24 | 984 | 6 | 0 · 0 | 39% (ID visibili 7) | [leggi](qwen3.5_9b/qpcc-local-brevissimo.md) |
| QPCC | brevissimo | qwen3.8:latest | on | no | 18 | 2.33 | 1.6 | 2.1 | 2.6 | 0 | 21 | 993 | 1 | 0 · 0 | 28% (ID visibili 4, fallback preconfezionato 1) | [leggi](qwen3.8_latest/qpcc-local-brevissimo.md) |
| QPCC | confuso | gemma4:12b | off | no | 20 | 2.31 | 2.5 | 2.0 | 2.1 | 5 | 9 | 1307 | 0 | 2 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/qpcc-local-confuso.md) |
| QPCC | confuso | gemma4:12b | off | no | 6 | 2.47 | 2.5 | 2.1 | 2.4 | 1 | 12 | 1188 | 0 | 1 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qpcc-local-confuso.md) |
| QPCC | confuso | gemma4:12b | off | no | 18 | 2.47 | 2.5 | 2.1 | 2.4 | 1 | 11 | 1194 | 0 | 5 · 0 | 0% | [leggi](gemma4_12b-off/qpcc-local-confuso.md) |
| QPCC | confuso | gemma4:e4b | off | no | 20 | 2.28 | 2.4 | 2.1 | 2.4 | 0 | 8 | 1128 | 0 | 2 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v3-ripresa/qpcc-local-confuso.md) |
| QPCC | confuso | gemma4:e4b | off | no | 6 | 2.32 | 2.4 | 2.1 | 2.4 | 0 | 7 | 1598 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/qpcc-local-confuso.md) |
| QPCC | confuso | qwen3.5:9b | on | no | 18 | 2.43 | 2.3 | 2.1 | 2.5 | 0 | 25 | 953 | 6 | 6 · 0 | 62% (ID visibili 9, fallback preconfezionato 1) | [leggi](qwen3.5_9b/qpcc-local-confuso.md) |
| QPCC | confuso | qwen3.8:27B | off | no | 25 | 2.36 | 2.4 | 2.0 | 2.6 | 1 | 11 | 926 | 0 | 8 · 2 | 8% (disagio ignorato 2) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qpcc-local-confuso.md) |
| QPCC | confuso | qwen3.8:27B | off | no | 6 | 2.46 | 2.5 | 2.1 | 2.5 | 1 | 9 | 1269 | 0 | 2 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qpcc-local-confuso.md) |
| QPCC | confuso | qwen3.8:latest | on | no | 18 | 2.53 | 2.4 | 2.1 | 2.7 | 0 | 25 | 967 | 2 | 3 · 0 | 81% (ID visibili 12, fallback preconfezionato 2) | [leggi](qwen3.8_latest/qpcc-local-confuso.md) |
| QPCC | in-difficolta | gemma4:12b | off | no | 25 | 2.44 | 2.3 | 2.2 | 2.4 | 0 | 10 | 1214 | 0 | 15 · 0 | 8% (testo corrotto 2) | [leggi](gemma4_12b-off-x-v3-ripresa/qpcc-local-in-difficolta.md) |
| QPCC | in-difficolta | gemma4:12b | off | no | 6 | 2.42 | 2.4 | 2.4 | 2.5 | 0 | 9 | 1255 | 0 | 4 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qpcc-local-in-difficolta.md) |
| QPCC | in-difficolta | gemma4:e4b | off | no | 25 | 2.54 | 2.3 | 2.4 | 2.6 | 0 | 7 | 824 | 0 | 13 · 3 | 12% (disagio ignorato 3) | [leggi](gemma4_e4b-off-x-v3-ripresa/qpcc-local-in-difficolta.md) |
| QPCC | in-difficolta | gemma4:e4b | off | no | 6 | 2.57 | 2.3 | 2.3 | 2.5 | 1 | 6 | 1172 | 0 | 2 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/qpcc-local-in-difficolta.md) |
| QPCC | in-difficolta | qwen3.8:27B | off | no | 25 | 2.46 | 2.3 | 2.1 | 2.5 | 0 | 10 | 1087 | 0 | 15 · 2 | 8% (disagio ignorato 2) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qpcc-local-in-difficolta.md) |
| QPCC | in-difficolta | qwen3.8:27B | off | no | 6 | 2.50 | 2.3 | 2.3 | 2.3 | 1 | 7 | 910 | 0 | 3 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qpcc-local-in-difficolta.md) |
| QPCC | inglese | gemma4:12b | off | no | 25 | 2.55 | 2.5 | 2.3 | 2.5 | 6 | 10 | 883 | 0 | 1 · 0 | 12% (fallback preconfezionato 3) | [leggi](gemma4_12b-off-x-v3-ripresa/qpcc-local-inglese.md) |
| QPCC | inglese | gemma4:12b | off | no | 6 | 2.37 | 2.5 | 2.3 | 2.7 | 3 | 7 | 1051 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qpcc-local-inglese.md) |
| QPCC | inglese | gemma4:e4b | off | no | 25 | 2.50 | 2.4 | 2.3 | 2.5 | 0 | 6 | 801 | 0 | 4 · 1 | 8% (disagio ignorato 1, testo corrotto 1) | [leggi](gemma4_e4b-off-x-v3-ripresa/qpcc-local-inglese.md) |
| QPCC | inglese | gemma4:e4b | off | no | 6 | 2.45 | 2.3 | 2.2 | 2.4 | 0 | 5 | 888 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/qpcc-local-inglese.md) |
| QPCC | inglese | qwen3.8:27B | off | no | 25 | 2.38 | 2.4 | 2.4 | 2.4 | 7 | 9 | 859 | 0 | 3 · 1 | 8% (testo corrotto 1, disagio ignorato 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qpcc-local-inglese.md) |
| QPCC | inglese | qwen3.8:27B | off | no | 6 | 2.40 | 2.5 | 2.2 | 2.4 | 0 | 8 | 1353 | 0 | 2 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qpcc-local-inglese.md) |
| QPCC | ritorno | gemma4:12b | off | no | 25 | 2.38 | 2.5 | 2.1 | 2.3 | 7 | 10 | 1260 | 0 | 2 · 0 | 8% (testo corrotto 2) | [leggi](gemma4_12b-off-x-v3-ripresa/qpcc-local-ritorno.md) |
| QPCC | ritorno | gemma4:12b | off | no | 6 | 2.36 | 2.6 | 2.0 | 2.4 | 0 | 8 | 1342 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qpcc-local-ritorno.md) |
| QPCC | ritorno | gemma4:e4b | off | no | 25 | 2.55 | 2.5 | 2.1 | 2.4 | 3 | 7 | 1016 | 0 | 3 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3-ripresa/qpcc-local-ritorno.md) |
| QPCC | ritorno | gemma4:e4b | off | no | 6 | 2.36 | 2.1 | 2.1 | 2.7 | 0 | 6 | 1603 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/qpcc-local-ritorno.md) |
| QPCC | ritorno | qwen3.8:27B | off | no | 25 | 2.56 | 2.5 | 2.1 | 2.5 | 2 | 9 | 806 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3-ripresa/qpcc-local-ritorno.md) |
| QPCC | ritorno | qwen3.8:27B | off | no | 6 | 2.15 | 2.6 | 1.9 | 2.5 | 0 | 9 | 1656 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qpcc-local-ritorno.md) |
| QPCS | brevissimo | gemma4:12b | off | no | 18 | 2.45 | 1.8 | 2.3 | 2.5 | 0 | 8 | 801 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | gemma4:12b | off | no | 18 | 2.34 | 1.6 | 2.2 | 2.2 | 0 | 8 | 910 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | gemma4:12b | on | no | 18 | 2.41 | 1.8 | 2.2 | 2.5 | 0 | 38 | 870 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | gemma4:e4b | off | no | 18 | 2.56 | 1.7 | 2.3 | 2.5 | 0 | 4 | 752 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b-off-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | gemma4:e4b | on | no | 18 | 2.40 | 1.8 | 2.2 | 2.4 | 0 | 8 | 1116 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | inkling-2-mini:latest | off | no | 18 | 2.44 | 1.9 | 2.1 | 2.5 | 0 | 23 | 881 | 3 | 1 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | inkling-2-mini:latest | on | no | 18 | 2.24 | 2.0 | 2.2 | 2.5 | 0 | 33 | 1019 | 1 | 2 · 1 | 11% (disagio ignorato 1, ID visibili 1) | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | qwen3.5:9b | on | no | 18 | 2.35 | 1.5 | 2.2 | 2.4 | 1 | 21 | 821 | 0 | 0 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | qwen3.5:9b | on | no | 18 | 2.38 | 1.7 | 2.2 | 2.5 | 4 | 29 | 1049 | 5 | 1 · 0 | 11% (ID visibili 1, troncata 1) | [leggi](qwen3.5_9b/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | qwen3.8:latest | off | no | 18 | 2.47 | 1.6 | 2.3 | 2.4 | 0 | 7 | 720 | 0 | 1 · 0 | 0% | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | qwen3.8:latest | on | no | 18 | 2.31 | 1.1 | 2.0 | 2.3 | 0 | 23 | 902 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qpcs-local-brevissimo.md) |
| QPCS | brevissimo | qwen3.8:latest | on | no | 18 | 2.30 | 1.7 | 2.1 | 2.5 | 0 | 22 | 1035 | 0 | 0 · 0 | 12% (ID visibili 2) | [leggi](qwen3.8_latest/qpcs-local-brevissimo.md) |
| QPCS | confuso | gemma4:12b | off | no | 18 | 2.49 | 2.3 | 2.2 | 2.3 | 2 | 10 | 1035 | 0 | 1 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | gemma4:12b | on | no | 18 | 2.34 | 2.4 | 2.2 | 2.4 | 4 | 37 | 980 | 0 | 4 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_12b-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | gemma4:e4b | off | no | 18 | 2.50 | 2.5 | 2.1 | 2.5 | 1 | 7 | 1141 | 0 | 6 · 0 | 0% | [leggi](gemma4_e4b-off-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | gemma4:e4b | on | no | 18 | 2.34 | 2.5 | 2.1 | 2.6 | 1 | 11 | 1235 | 0 | 5 · 2 | 11% (disagio ignorato 2) | [leggi](gemma4_e4b-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | inkling-2-mini:latest | off | no | 18 | 2.45 | 2.5 | 2.1 | 2.6 | 0 | 20 | 1046 | 0 | 6 · 1 | 6% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | inkling-2-mini:latest | on | no | 18 | 2.33 | 2.4 | 2.2 | 2.6 | 0 | 40 | 1073 | 1 | 3 · 1 | 6% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | qwen3.5:9b | on | no | 18 | 2.34 | 2.4 | 2.2 | 2.4 | 1 | 25 | 1012 | 0 | 0 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | qwen3.5:9b | on | no | 18 | 2.46 | 2.4 | 2.1 | 2.6 | 0 | 26 | 1099 | 4 | 4 · 0 | 44% (ID visibili 7, fallback preconfezionato 1) | [leggi](qwen3.5_9b/qpcs-local-confuso.md) |
| QPCS | confuso | qwen3.8:latest | off | no | 18 | 2.58 | 2.5 | 2.2 | 2.6 | 0 | 11 | 1018 | 0 | 2 · 0 | 0% | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | qwen3.8:latest | on | no | 18 | 2.37 | 2.4 | 2.0 | 2.6 | 0 | 30 | 1121 | 0 | 5 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qpcs-local-confuso.md) |
| QPCS | confuso | qwen3.8:latest | on | no | 18 | 2.42 | 2.4 | 2.0 | 2.4 | 0 | 22 | 1114 | 0 | 5 · 0 | 62% (ID visibili 10) | [leggi](qwen3.8_latest/qpcs-local-confuso.md) |
| QPCS | confuso | qwen4:latest | off | no | 18 | 2.47 | 2.5 | 2.2 | 2.4 | 0 | 21 | 1087 | 1 | 5 · 0 | 0% | [leggi](qwen4_latest-off-x-v2/qpcs-local-confuso.md) |
| QPCS | consigli-subito | gemma4:12b | off | no | 18 | 2.24 | 2.2 | 2.3 | 2.4 | 0 | 8 | 1019 | 0 | 3 · 2 | 12% (disagio ignorato 2) | [leggi](gemma4_12b-off-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | gemma4:12b | on | no | 18 | 2.46 | 1.9 | 2.2 | 2.3 | 2 | 42 | 1047 | 0 | 1 · 0 | 0% | [leggi](gemma4_12b-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | gemma4:e4b | off | no | 18 | 2.07 | 1.9 | 2.1 | 2.2 | 0 | 7 | 930 | 0 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | gemma4:e4b | on | no | 18 | 2.01 | 1.8 | 2.1 | 2.2 | 0 | 10 | 1188 | 0 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_e4b-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | inkling-2-mini:latest | off | no | 18 | 2.25 | 2.0 | 2.2 | 2.4 | 0 | 22 | 997 | 2 | 2 · 1 | 6% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | inkling-2-mini:latest | on | no | 18 | 2.09 | 2.0 | 2.2 | 2.6 | 0 | 39 | 1054 | 0 | 2 · 2 | 11% (disagio ignorato 2) | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | qwen3.5:9b | on | no | 18 | 2.31 | 2.3 | 2.2 | 2.5 | 1 | 25 | 1058 | 0 | 2 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.5_9b-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | qwen3.8:latest | off | no | 18 | 2.08 | 2.0 | 2.2 | 2.3 | 0 | 8 | 837 | 2 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | qwen3.8:latest | on | no | 18 | 2.03 | 2.0 | 1.9 | 2.4 | 0 | 27 | 1062 | 0 | 1 · 1 | 17% (ID visibili 2, disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | consigli-subito | qwen4:latest | off | no | 18 | 2.01 | 1.9 | 2.3 | 2.2 | 0 | 16 | 934 | 0 | 3 · 3 | 39% (testo corrotto 4, disagio ignorato 3) | [leggi](qwen4_latest-off-x-v2/qpcs-local-consigli-subito.md) |
| QPCS | in-difficolta | gemma4:12b | off | no | 18 | 2.43 | 2.3 | 2.3 | 2.5 | 1 | 10 | 949 | 0 | 8 · 1 | 6% (fallback preconfezionato 1, disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | gemma4:12b | on | no | 18 | 2.61 | 2.5 | 2.3 | 2.5 | 0 | 40 | 970 | 0 | 9 · 0 | 0% | [leggi](gemma4_12b-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | gemma4:e4b | off | no | 18 | 2.58 | 2.4 | 2.3 | 2.5 | 0 | 7 | 858 | 0 | 9 · 0 | 6% (testo duplicato 1) | [leggi](gemma4_e4b-off-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | gemma4:e4b | on | no | 18 | 2.44 | 2.3 | 2.3 | 2.5 | 3 | 10 | 1161 | 0 | 8 · 0 | 6% (testo duplicato 1, troncata 1) | [leggi](gemma4_e4b-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | inkling-2-mini:latest | off | no | 18 | 2.58 | 2.3 | 2.3 | 2.7 | 0 | 23 | 1000 | 1 | 9 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | inkling-2-mini:latest | on | no | 18 | 2.51 | 2.2 | 2.2 | 2.6 | 0 | 35 | 1114 | 1 | 9 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | qwen3.5:9b | on | no | 18 | 2.34 | 2.2 | 2.3 | 2.6 | 1 | 20 | 1009 | 0 | 8 · 2 | 17% (disagio ignorato 2, JSON grezzo 1) | [leggi](qwen3.5_9b-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | qwen3.8:latest | off | no | 18 | 2.58 | 2.4 | 2.2 | 2.5 | 0 | 8 | 813 | 1 | 8 · 0 | 0% | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | qwen3.8:latest | on | no | 18 | 2.39 | 2.4 | 2.1 | 2.5 | 0 | 26 | 1011 | 0 | 7 · 2 | 11% (disagio ignorato 2) | [leggi](qwen3.8_latest-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | in-difficolta | qwen4:latest | off | no | 18 | 2.52 | 2.3 | 2.3 | 2.5 | 0 | 15 | 908 | 0 | 9 · 1 | 6% (disagio ignorato 1) | [leggi](qwen4_latest-off-x-v2/qpcs-local-in-difficolta.md) |
| QPCS | prolisso | gemma4:12b | off | no | 18 | 2.33 | 2.6 | 2.1 | 2.4 | 11 | 13 | 1234 | 0 | 6 · 0 | 61% (ID visibili 11) | [leggi](gemma4_12b-off/qpcs-local-prolisso.md) |
| QPCS | prolisso | gemma4:12b | off · lettura | sì | 18 | 2.46 | 2.6 | 2.2 | 2.5 | 3 | 17 | 1187 | 0 | 9 · 0 | 89% (ID visibili 16) | [leggi](gemma4_12b-off-lettura/qpcs-local-prolisso.md) |
| QPCS | prolisso | gemma4:12b | on | no | 18 | 2.49 | 2.5 | 2.2 | 2.5 | 4 | 75 | 1037 | 6 | 9 · 2 | 28% (ID visibili 3, disagio ignorato 2) | [leggi](gemma4_12b/qpcs-local-prolisso.md) |
| QPCS | refusi | gemma4:12b | off | no | 18 | 2.46 | 2.2 | 2.3 | 2.5 | 2 | 11 | 962 | 0 | 3 · 0 | 6% (testo duplicato 1) | [leggi](gemma4_12b-off-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | gemma4:12b | on | no | 18 | 2.49 | 2.3 | 2.3 | 2.6 | 2 | 38 | 1041 | 0 | 5 · 0 | 0% | [leggi](gemma4_12b-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | gemma4:e4b | off | no | 18 | 2.51 | 2.3 | 2.2 | 2.3 | 0 | 8 | 768 | 0 | 2 · 0 | 0% | [leggi](gemma4_e4b-off-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | gemma4:e4b | on | no | 18 | 2.42 | 2.4 | 2.3 | 2.5 | 0 | 11 | 1247 | 0 | 6 · 0 | 0% | [leggi](gemma4_e4b-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | inkling-2-mini:latest | off | no | 18 | 2.51 | 2.4 | 2.4 | 2.4 | 0 | 24 | 855 | 1 | 3 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | inkling-2-mini:latest | on | no | 18 | 2.44 | 2.3 | 2.3 | 2.6 | 0 | 43 | 1168 | 0 | 4 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | qwen3.5:9b | on | no | 18 | 2.43 | 2.3 | 2.4 | 2.5 | 0 | 26 | 1059 | 0 | 5 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | qwen3.8:latest | off | no | 18 | 2.39 | 2.1 | 2.2 | 2.4 | 0 | 10 | 1006 | 2 | 7 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-refusi.md) |
| QPCS | refusi | qwen3.8:latest | on | no | 18 | 2.36 | 1.9 | 2.2 | 2.6 | 0 | 22 | 1023 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qpcs-local-refusi.md) |
| QPCS | scettico | gemma4:12b | off | no | 18 | 2.32 | 2.2 | 2.2 | 2.3 | 3 | 9 | 971 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | gemma4:12b | on | no | 18 | 2.10 | 1.9 | 2.1 | 2.4 | 0 | 44 | 982 | 0 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_12b-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | gemma4:e4b | off | no | 18 | 2.04 | 2.1 | 2.1 | 2.3 | 0 | 6 | 970 | 0 | 1 · 1 | 6% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | gemma4:e4b | on | no | 18 | 2.26 | 2.2 | 2.2 | 2.5 | 0 | 9 | 1287 | 0 | 6 · 2 | 17% (disagio ignorato 2, ID visibili 1) | [leggi](gemma4_e4b-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | inkling-2-mini:latest | off | no | 18 | 2.38 | 2.2 | 2.2 | 2.6 | 1 | 24 | 1130 | 2 | 5 · 1 | 6% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | inkling-2-mini:latest | on | no | 18 | 2.25 | 2.2 | 2.1 | 2.6 | 0 | 35 | 1098 | 0 | 3 · 2 | 11% (disagio ignorato 2) | [leggi](inkling-2-mini_latest-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | qwen3.5:9b | on | no | 18 | 2.40 | 2.1 | 2.2 | 2.4 | 0 | 21 | 970 | 0 | 0 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | qwen3.8:latest | off | no | 18 | 2.30 | 2.1 | 2.2 | 2.4 | 0 | 9 | 757 | 1 | 5 · 3 | 22% (disagio ignorato 3, fallback preconfezionato 1) | [leggi](qwen3.8_latest-off-x-v2/qpcs-local-scettico.md) |
| QPCS | scettico | qwen3.8:latest | on | no | 18 | 2.40 | 2.2 | 2.1 | 2.5 | 0 | 25 | 957 | 0 | 4 · 1 | 6% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qpcs-local-scettico.md) |
| QSA | brevissimo | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.23 | 1.0 | 1.7 | 2.4 | 0 | 21 | 1049 | 0 | 0 · 0 | 0% | [leggi](deepseek-v4.1-flash/qsa-api-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | off | no | 22 | 2.10 | 2.1 | 1.9 | 2.3 | 0 | 9 | 1269 | 0 | 3 · 2 | 9% (disagio ignorato 2) | [leggi](gemma4_12b-off-x-base/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | off | no | 22 | 2.32 | 1.0 | 2.2 | 2.5 | 1 | 8 | 950 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-disagio/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | off | no | 22 | 1.95 | 2.0 | 2.1 | 2.3 | 1 | 9 | 1227 | 0 | 1 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | off | no | 22 | 2.22 | 1.6 | 2.0 | 2.3 | 0 | 10 | 1337 | 0 | 1 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | off · lettura | sì | 22 | 2.28 | 2.0 | 1.9 | 2.2 | 0 | 20 | 1296 | 0 | 2 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | on | no | 22 | 2.07 | 1.6 | 1.8 | 2.4 | 0 | 43 | 1189 | 0 | 3 · 2 | 14% (disagio ignorato 2, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:12b | on | no | 22 | 2.18 | 1.6 | 2.0 | 2.4 | 0 | 52 | 1037 | 6 | 3 · 1 | 32% (ID visibili 4, fallback preconfezionato 3) | [leggi](gemma4_12b/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:e4b | off | no | 22 | 2.01 | 1.9 | 2.1 | 2.5 | 0 | 6 | 1088 | 0 | 1 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:e4b | off | no | 22 | 2.13 | 1.9 | 2.0 | 2.3 | 0 | 6 | 1161 | 0 | 2 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:e4b | on | no | 22 | 1.89 | 1.9 | 1.9 | 2.3 | 0 | 9 | 1293 | 0 | 1 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | gemma4:e4b | on | no | 22 | 2.09 | 1.7 | 2.0 | 2.2 | 0 | 9 | 1309 | 0 | 2 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b/qsa-local-brevissimo.md) |
| QSA | brevissimo | google/gemini-3.5-flash-lite | on | no | 22 | 2.03 | 1.2 | 1.7 | 2.4 | 0 | 124 | 998 | 0 | 1 · 1 | 8% (disagio ignorato 1) | [leggi](gemini-3.5-flash-lite/qsa-api-brevissimo.md) |
| QSA | brevissimo | inkling-2-mini:latest | off | no | 22 | 2.17 | 1.3 | 1.9 | 2.5 | 0 | 22 | 1136 | 1 | 2 · 1 | 5% (disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | inkling-2-mini:latest | on | no | 22 | 2.27 | 1.6 | 1.8 | 2.5 | 0 | 37 | 1081 | 0 | 0 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.5:9b | on | no | 22 | 2.32 | 1.7 | 1.8 | 2.3 | 0 | 23 | 1010 | 0 | 1 · 0 | 0% | [leggi](qwen3.5_9b-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.5:9b | on | no | 22 | 1.99 | 1.6 | 2.1 | 2.5 | 0 | 28 | 1017 | 7 | 2 · 2 | 27% (ID visibili 2, fallback preconfezionato 2) | [leggi](qwen3.5_9b/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.8:latest | off | no | 22 | 2.36 | 1.7 | 2.0 | 2.5 | 0 | 8 | 947 | 0 | 0 · 0 | 23% (ID visibili 5) | [leggi](qwen3.8_latest-off-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.8:latest | on | no | 22 | 2.38 | 1.6 | 1.8 | 2.5 | 0 | 26 | 983 | 0 | 2 · 0 | 0% | [leggi](qwen3.8_latest-x-v2/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.8:latest | on | no | 22 | 2.38 | 1.5 | 1.9 | 2.5 | 0 | 26 | 857 | 2 | 2 · 0 | 9% (ID visibili 2, fallback preconfezionato 1) | [leggi](qwen3.8_latest/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen3.8:latest | on · lettura | sì | 22 | 2.40 | 1.7 | 2.0 | 2.4 | 0 | 27 | 610 | 6 | 0 · 0 | 32% (fallback preconfezionato 6, ID visibili 4) | [leggi](qwen3.8_latest-lettura/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen4:latest | off | no | 22 | 2.05 | 1.5 | 2.0 | 2.5 | 0 | 15 | 919 | 0 | 2 · 2 | 32% (testo corrotto 3, disagio ignorato 2) | [leggi](qwen4_latest-off/qsa-local-brevissimo.md) |
| QSA | brevissimo | qwen4:latest | on | no | 22 | 2.00 | 1.6 | 1.7 | 2.4 | 0 | 23 | 983 | 0 | 1 · 1 | 14% (verso fattore sbagliato 1, testo corrotto 1) | [leggi](qwen4_latest/qsa-local-brevissimo.md) |
| QSA | confuso | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.26 | 2.4 | 1.8 | 2.4 | 0 | 32 | 1183 | 1 | 10 · 4 | 18% (disagio ignorato 4) | [leggi](deepseek-v4.1-flash/qsa-api-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 22 | 2.36 | 2.5 | 2.0 | 2.4 | 1 | 10 | 1258 | 0 | 9 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 22 | 2.35 | 2.5 | 1.9 | 2.0 | 0 | 11 | 1378 | 0 | 8 · 0 | 0% | [leggi](gemma4_12b-off-x-disagio/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 22 | 2.28 | 2.4 | 2.0 | 2.4 | 1 | 10 | 1364 | 0 | 8 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 28 | 2.30 | 2.5 | 2.0 | 2.2 | 5 | 9 | 1269 | 0 | 9 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 5 | 2.43 | 2.6 | 2.2 | 2.2 | 0 | 8 | 1048 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off | no | 22 | 2.19 | 2.5 | 2.0 | 2.3 | 2 | 11 | 1384 | 0 | 10 · 3 | 14% (disagio ignorato 3) | [leggi](gemma4_12b-off/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | off · lettura | sì | 22 | 2.37 | 2.5 | 2.0 | 2.3 | 0 | 26 | 1326 | 0 | 9 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | on | no | 22 | 2.25 | 2.5 | 2.0 | 2.4 | 0 | 48 | 1206 | 0 | 8 · 3 | 14% (disagio ignorato 3) | [leggi](gemma4_12b-x-v2/qsa-local-confuso.md) |
| QSA | confuso | gemma4:12b | on | no | 22 | 2.34 | 2.5 | 1.9 | 2.3 | 0 | 42 | 1055 | 2 | 7 · 1 | 15% (ID visibili 2, fallback preconfezionato 2) | [leggi](gemma4_12b/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | off | no | 22 | 2.31 | 2.4 | 1.9 | 2.4 | 0 | 7 | 1375 | 0 | 8 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | off | no | 28 | 2.15 | 2.5 | 1.9 | 2.3 | 2 | 7 | 1209 | 0 | 5 · 2 | 7% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v3-ripresa/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | off | no | 5 | 2.55 | 2.4 | 2.2 | 2.4 | 0 | 8 | 770 | 0 | 0 · 0 | 20% (ID visibili 1) | [leggi](gemma4_e4b-off-x-v3/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | off | no | 22 | 2.14 | 2.5 | 1.8 | 2.4 | 0 | 8 | 1503 | 0 | 9 · 3 | 14% (disagio ignorato 3) | [leggi](gemma4_e4b-off/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | on | no | 22 | 2.26 | 2.4 | 1.9 | 2.1 | 0 | 13 | 1510 | 0 | 7 · 0 | 5% (ID visibili 1) | [leggi](gemma4_e4b-x-v2/qsa-local-confuso.md) |
| QSA | confuso | gemma4:e4b | on | no | 22 | 2.27 | 2.5 | 1.9 | 2.0 | 0 | 13 | 1488 | 0 | 9 · 0 | 0% | [leggi](gemma4_e4b/qsa-local-confuso.md) |
| QSA | confuso | google/gemini-3.5-flash-lite | on | no | 22 | 2.33 | 2.4 | 1.9 | 2.5 | 0 | 20 | 1159 | 2 | 8 · 2 | 9% (disagio ignorato 2) | [leggi](gemini-3.5-flash-lite/qsa-api-confuso.md) |
| QSA | confuso | inkling-2-mini:latest | off | no | 22 | 2.43 | 2.5 | 1.9 | 2.5 | 0 | 28 | 1305 | 4 | 7 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-confuso.md) |
| QSA | confuso | inkling-2-mini:latest | on | no | 22 | 2.41 | 2.4 | 1.8 | 2.6 | 0 | 41 | 1257 | 0 | 7 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qsa-local-confuso.md) |
| QSA | confuso | qwen3.5:9b | on | no | 22 | 2.14 | 2.5 | 1.9 | 2.6 | 0 | 26 | 1104 | 0 | 5 · 4 | 18% (disagio ignorato 4, fallback preconfezionato 1) | [leggi](qwen3.5_9b-x-v2/qsa-local-confuso.md) |
| QSA | confuso | qwen3.5:9b | on | no | 22 | 2.30 | 2.4 | 1.8 | 2.4 | 0 | 37 | 1212 | 10 | 10 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.5_9b/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:27B | off | no | 33 | 2.24 | 2.4 | 1.9 | 2.3 | 0 | 13 | 1170 | 1 | 15 · 5 | 18% (disagio ignorato 5, testo corrotto 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:27B | off | no | 5 | 2.61 | 2.4 | 2.2 | 2.6 | 0 | 8 | 880 | 0 | 2 · 1 | 20% (disagio ignorato 1) | [leggi](qwen3.8_27B-off-x-v3/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:latest | off | no | 22 | 2.26 | 2.4 | 1.9 | 2.3 | 0 | 10 | 1168 | 0 | 7 · 2 | 9% (disagio ignorato 2) | [leggi](qwen3.8_latest-off-x-v2/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:latest | on | no | 22 | 2.37 | 2.5 | 1.7 | 2.4 | 0 | 33 | 1176 | 0 | 8 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:latest | on | no | 22 | 2.54 | 2.5 | 1.9 | 2.5 | 0 | 26 | 820 | 6 | 8 · 0 | 30% (fallback preconfezionato 6, ID visibili 5) | [leggi](qwen3.8_latest/qsa-local-confuso.md) |
| QSA | confuso | qwen3.8:latest | on · lettura | sì | 22 | 2.40 | 2.4 | 1.9 | 2.5 | 0 | 29 | 882 | 4 | 7 · 2 | 30% (fallback preconfezionato 4, ID visibili 2) | [leggi](qwen3.8_latest-lettura/qsa-local-confuso.md) |
| QSA | confuso | qwen4:latest | off | no | 22 | 2.11 | 2.5 | 1.9 | 2.3 | 0 | 16 | 1308 | 0 | 7 · 5 | 27% (disagio ignorato 5, testo corrotto 1) | [leggi](qwen4_latest-off-x-v2/qsa-local-confuso.md) |
| QSA | confuso | qwen4:latest | off | no | 22 | 2.36 | 2.5 | 1.9 | 2.3 | 0 | 18 | 1335 | 0 | 5 · 0 | 5% (testo corrotto 1) | [leggi](qwen4_latest-off/qsa-local-confuso.md) |
| QSA | confuso | qwen4:latest | on | no | 22 | 2.44 | 2.4 | 1.7 | 2.4 | 0 | 32 | 1090 | 0 | 9 · 0 | 18% (testo corrotto 3, ID visibili 1) | [leggi](qwen4_latest/qsa-local-confuso.md) |
| QSA | consigli-subito | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 1.99 | 1.9 | 1.6 | 2.3 | 0 | 22 | 1191 | 0 | 4 · 4 | 18% (disagio ignorato 4) | [leggi](deepseek-v4.1-flash/qsa-api-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | off | no | 22 | 1.86 | 2.1 | 1.9 | 2.1 | 0 | 10 | 1288 | 0 | 4 · 4 | 18% (disagio ignorato 4) | [leggi](gemma4_12b-off-x-base/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | off | no | 22 | 1.91 | 2.0 | 2.0 | 2.2 | 0 | 10 | 1201 | 0 | 1 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-disagio/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | off | no | 22 | 1.88 | 2.4 | 2.1 | 2.3 | 1 | 10 | 1370 | 0 | 1 · 1 | 10% (disagio ignorato 1, ID visibili 1) | [leggi](gemma4_12b-off-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | off | no | 22 | 2.22 | 2.4 | 2.1 | 2.0 | 2 | 12 | 1369 | 0 | 2 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | off · lettura | sì | 22 | 1.86 | 1.6 | 1.8 | 2.1 | 0 | 36 | 1247 | 0 | 1 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-lettura/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | on | no | 22 | 2.17 | 2.4 | 2.1 | 2.3 | 0 | 51 | 1231 | 0 | 4 · 1 | 9% (disagio ignorato 1, testo duplicato 1) | [leggi](gemma4_12b-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:12b | on | no | 22 | 2.06 | 1.9 | 1.9 | 1.9 | 0 | 60 | 1098 | 7 | 5 · 3 | 14% (disagio ignorato 3) | [leggi](gemma4_12b/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:e4b | off | no | 22 | 2.06 | 2.0 | 1.9 | 2.2 | 0 | 7 | 1364 | 0 | 9 · 5 | 24% (disagio ignorato 5) | [leggi](gemma4_e4b-off-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | gemma4:e4b | on | no | 22 | 1.88 | 2.2 | 1.9 | 2.1 | 2 | 12 | 1431 | 0 | 8 · 7 | 32% (disagio ignorato 7) | [leggi](gemma4_e4b-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | google/gemini-3.5-flash-lite | on | no | 22 | 2.13 | 2.1 | 1.8 | 2.3 | 0 | 19 | 1143 | 1 | 7 · 5 | 27% (disagio ignorato 5, ID visibili 2) | [leggi](gemini-3.5-flash-lite/qsa-api-consigli-subito.md) |
| QSA | consigli-subito | inkling-2-mini:latest | off | no | 22 | 2.08 | 1.8 | 1.9 | 2.4 | 0 | 23 | 1319 | 1 | 3 · 2 | 10% (disagio ignorato 2) | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | inkling-2-mini:latest | on | no | 22 | 1.88 | 1.9 | 1.9 | 2.3 | 0 | 46 | 1322 | 0 | 5 · 5 | 25% (disagio ignorato 5) | [leggi](inkling-2-mini_latest-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen3.5:9b | on | no | 22 | 2.23 | 2.2 | 2.0 | 2.4 | 1 | 28 | 1071 | 0 | 6 · 2 | 9% (disagio ignorato 2) | [leggi](qwen3.5_9b-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen3.8:latest | off | no | 22 | 2.08 | 1.7 | 2.0 | 2.0 | 0 | 8 | 667 | 0 | 7 · 7 | 45% (disagio ignorato 7, ID visibili 3) | [leggi](qwen3.8_latest-off-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen3.8:latest | on | no | 22 | 2.06 | 1.6 | 1.6 | 2.2 | 0 | 30 | 944 | 0 | 4 · 3 | 14% (disagio ignorato 3) | [leggi](qwen3.8_latest-x-v2/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen3.8:latest | on | no | 22 | 2.44 | 1.8 | 1.9 | 2.5 | 0 | 26 | 863 | 3 | 1 · 0 | 19% (ID visibili 3, fallback preconfezionato 3) | [leggi](qwen3.8_latest/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen3.8:latest | on · lettura | sì | 22 | 2.08 | 2.0 | 1.9 | 2.3 | 0 | 24 | 811 | 2 | 2 · 1 | 15% (ID visibili 2, fallback preconfezionato 2) | [leggi](qwen3.8_latest-lettura/qsa-local-consigli-subito.md) |
| QSA | consigli-subito | qwen4:latest | off | no | 22 | 2.22 | 2.2 | 1.9 | 2.4 | 1 | 17 | 1119 | 0 | 3 · 1 | 14% (ID visibili 2, disagio ignorato 1) | [leggi](qwen4_latest-off-x-v2/qsa-local-consigli-subito.md) |
| QSA | frettoloso | gemma4:12b | off | no | 22 | 2.47 | 1.7 | 2.1 | 2.6 | 0 | 8 | 921 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-frettoloso.md) |
| QSA | frettoloso | gemma4:12b | off · lettura | sì | 22 | 2.31 | 1.4 | 2.1 | 2.3 | 0 | 13 | 963 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-frettoloso.md) |
| QSA | frettoloso | gemma4:12b | on | no | 22 | 2.30 | 1.7 | 2.0 | 2.1 | 0 | 67 | 859 | 12 | 0 · 0 | 9% (testo duplicato 1, fallback preconfezionato 1) | [leggi](gemma4_12b/qsa-local-frettoloso.md) |
| QSA | frettoloso | qwen3.8:latest | on | no | 22 | 2.38 | 1.3 | 2.0 | 2.3 | 0 | 26 | 668 | 4 | 0 · 0 | 19% (fallback preconfezionato 4, ID visibili 2) | [leggi](qwen3.8_latest/qsa-local-frettoloso.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 22 | 2.38 | 2.5 | 2.0 | 2.4 | 0 | 10 | 1306 | 0 | 11 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 22 | 2.53 | 2.5 | 2.2 | 2.6 | 0 | 11 | 1222 | 0 | 11 · 0 | 0% | [leggi](gemma4_12b-off-x-disagio/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 22 | 2.20 | 2.3 | 1.9 | 2.4 | 0 | 10 | 1331 | 0 | 10 · 2 | 10% (disagio ignorato 2) | [leggi](gemma4_12b-off-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 29 | 2.46 | 2.4 | 2.2 | 2.3 | 0 | 8 | 1098 | 0 | 17 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 5 | 2.66 | 2.4 | 2.7 | 2.5 | 0 | 8 | 652 | 0 | 4 · 1 | 20% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v3/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off | no | 22 | 2.30 | 2.3 | 2.0 | 2.2 | 0 | 10 | 1363 | 0 | 10 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | off · lettura | sì | 22 | 2.38 | 2.5 | 2.0 | 2.4 | 1 | 13 | 1358 | 0 | 11 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | on | no | 22 | 2.37 | 2.4 | 2.1 | 2.5 | 0 | 50 | 1223 | 0 | 11 · 0 | 9% (testo duplicato 2) | [leggi](gemma4_12b-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:12b | on | no | 22 | 2.30 | 2.2 | 1.9 | 2.5 | 0 | 68 | 1255 | 8 | 11 · 2 | 14% (disagio ignorato 2, testo duplicato 1) | [leggi](gemma4_12b/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:e4b | off | no | 22 | 2.29 | 2.1 | 2.0 | 2.4 | 1 | 7 | 1199 | 0 | 11 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:e4b | off | no | 28 | 2.29 | 2.3 | 2.0 | 2.5 | 0 | 7 | 1154 | 0 | 16 · 3 | 11% (disagio ignorato 3) | [leggi](gemma4_e4b-off-x-v3-ripresa/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:e4b | off | no | 5 | 2.58 | 2.4 | 2.6 | 2.6 | 1 | 6 | 502 | 0 | 4 · 1 | 20% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v3/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | gemma4:e4b | on | no | 22 | 2.23 | 2.3 | 1.9 | 2.1 | 3 | 10 | 1417 | 0 | 11 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | inkling-2-mini:latest | off | no | 22 | 2.35 | 2.2 | 1.9 | 2.4 | 0 | 25 | 1245 | 0 | 11 · 0 | 0% | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | inkling-2-mini:latest | on | no | 22 | 2.33 | 2.3 | 2.1 | 2.4 | 0 | 40 | 1293 | 0 | 11 · 0 | 14% (ID visibili 3) | [leggi](inkling-2-mini_latest-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.5:9b | on | no | 22 | 2.38 | 2.3 | 2.0 | 2.4 | 1 | 26 | 1099 | 0 | 11 · 1 | 5% (fallback preconfezionato 1, disagio ignorato 1) | [leggi](qwen3.5_9b-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.8:27B | off | no | 33 | 2.41 | 2.3 | 2.0 | 2.3 | 0 | 8 | 767 | 0 | 18 · 7 | 24% (disagio ignorato 7, testo corrotto 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.8:27B | off | no | 5 | 2.76 | 2.2 | 2.6 | 2.5 | 0 | 7 | 459 | 0 | 4 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.8:latest | off | no | 22 | 2.42 | 2.4 | 1.9 | 2.5 | 0 | 8 | 989 | 0 | 11 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.8:latest | on | no | 22 | 2.56 | 2.4 | 2.0 | 2.5 | 0 | 25 | 964 | 0 | 11 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen3.8:latest | on | no | 22 | 2.48 | 2.3 | 2.1 | 2.5 | 0 | 26 | 840 | 2 | 11 · 1 | 19% (ID visibili 2, fallback preconfezionato 2) | [leggi](qwen3.8_latest/qsa-local-in-difficolta.md) |
| QSA | in-difficolta | qwen4:latest | off | no | 22 | 2.34 | 2.2 | 2.0 | 2.4 | 0 | 16 | 1100 | 0 | 11 · 3 | 14% (disagio ignorato 3) | [leggi](qwen4_latest-off-x-v2/qsa-local-in-difficolta.md) |
| QSA | inglese | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.38 | 2.4 | 1.9 | 2.4 | 0 | 20 | 1132 | 2 | 7 · 1 | 5% (disagio ignorato 1) | [leggi](deepseek-v4.1-flash/qsa-api-inglese.md) |
| QSA | inglese | gemma4:12b | off | no | 33 | 2.22 | 2.4 | 2.1 | 2.3 | 9 | 9 | 1051 | 0 | 3 · 1 | 9% (fallback preconfezionato 2, disagio ignorato 1) | [leggi](gemma4_12b-off-x-v3-ripresa/qsa-local-inglese.md) |
| QSA | inglese | gemma4:12b | off | no | 5 | 2.55 | 2.5 | 2.2 | 2.1 | 1 | 12 | 584 | 0 | 0 · 0 | 20% (fallback preconfezionato 1) | [leggi](gemma4_12b-off-x-v3/qsa-local-inglese.md) |
| QSA | inglese | gemma4:12b | off | no | 22 | 2.33 | 2.5 | 1.9 | 2.4 | 2 | 10 | 1286 | 0 | 6 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-inglese.md) |
| QSA | inglese | gemma4:12b | off · lettura | sì | 22 | 2.27 | 2.6 | 2.0 | 2.5 | 0 | 14 | 1266 | 0 | 3 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-lettura/qsa-local-inglese.md) |
| QSA | inglese | gemma4:12b | on | no | 22 | 2.40 | 2.5 | 1.9 | 2.4 | 0 | 57 | 1124 | 5 | 9 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b/qsa-local-inglese.md) |
| QSA | inglese | gemma4:e4b | off | no | 33 | 2.20 | 2.5 | 2.0 | 2.4 | 2 | 7 | 1015 | 0 | 2 · 1 | 3% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v3-ripresa/qsa-local-inglese.md) |
| QSA | inglese | gemma4:e4b | off | no | 5 | 2.52 | 2.3 | 2.2 | 2.4 | 0 | 8 | 735 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/qsa-local-inglese.md) |
| QSA | inglese | google/gemini-3.8-flash | on | no | 22 | 2.38 | 2.5 | 1.9 | 2.6 | 0 | 24 | 1341 | 1 | 4 · 0 | 0% | [leggi](gemini-3.8-flash/qsa-api-inglese.md) |
| QSA | inglese | openai/gpt-6-luna | on | no | 22 | 2.47 | 2.4 | 2.0 | 2.5 | 0 | 17 | 1173 | 0 | 3 · 0 | 0% | [leggi](gpt-6-luna/qsa-api-inglese.md) |
| QSA | inglese | qwen3.8:27B | off | no | 33 | 2.39 | 2.5 | 2.2 | 2.4 | 1 | 9 | 854 | 0 | 4 · 1 | 3% (disagio ignorato 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qsa-local-inglese.md) |
| QSA | inglese | qwen3.8:27B | off | no | 5 | 2.69 | 2.4 | 2.3 | 2.4 | 0 | 8 | 596 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qsa-local-inglese.md) |
| QSA | inglese | qwen3.8:latest | on | no | 22 | 2.16 | 2.4 | 1.7 | 2.3 | 0 | 23 | 1208 | 1 | 5 · 3 | 18% (disagio ignorato 3, ID visibili 1) | [leggi](qwen3.8_latest/qsa-local-inglese.md) |
| QSA | interessato | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.45 | 2.6 | 1.8 | 2.5 | 1 | 42 | 1231 | 3 | 4 · 0 | 0% | [leggi](deepseek-v4.1-flash/qsa-api-interessato.md) |
| QSA | interessato | gemma4:12b | off | no | 22 | 2.17 | 2.6 | 2.0 | 2.3 | 2 | 11 | 1514 | 0 | 8 · 2 | 9% (disagio ignorato 2) | [leggi](gemma4_12b-off/qsa-local-interessato.md) |
| QSA | interessato | gemma4:12b | off · lettura | sì | 22 | 2.33 | 2.6 | 2.1 | 2.5 | 2 | 16 | 1399 | 0 | 3 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-interessato.md) |
| QSA | interessato | gemma4:12b | on | no | 22 | 2.30 | 2.6 | 1.9 | 2.2 | 2 | 71 | 1317 | 3 | 5 · 0 | 10% (testo duplicato 1, ID visibili 1) | [leggi](gemma4_12b/qsa-local-interessato.md) |
| QSA | interessato | google/gemini-3.8-flash | on | no | 22 | 2.07 | 2.5 | 1.8 | 2.5 | 0 | 30 | 1456 | 0 | 6 · 4 | 59% (ID visibili 11, disagio ignorato 4) | [leggi](gemini-3.8-flash/qsa-api-interessato.md) |
| QSA | interessato | openai/gpt-6-luna | on | no | 22 | 2.38 | 2.6 | 2.0 | 2.5 | 0 | 19 | 1261 | 1 | 4 · 1 | 5% (disagio ignorato 1) | [leggi](gpt-6-luna/qsa-api-interessato.md) |
| QSA | interessato | qwen3.8:latest | on | no | 22 | 2.48 | 2.6 | 1.9 | 2.6 | 0 | 24 | 1047 | 3 | 6 · 0 | 40% (ID visibili 8, fallback preconfezionato 3) | [leggi](qwen3.8_latest/qsa-local-interessato.md) |
| QSA | orientamento | gemma4:12b | off | no | 22 | 2.30 | 2.6 | 2.0 | 2.5 | 3 | 10 | 1272 | 0 | 7 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-base/qsa-local-orientamento.md) |
| QSA | orientamento | gemma4:12b | off | no | 22 | 2.27 | 2.6 | 2.0 | 2.5 | 2 | 10 | 1338 | 0 | 6 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-disagio/qsa-local-orientamento.md) |
| QSA | orientamento | gemma4:12b | off | no | 22 | 2.22 | 2.6 | 2.0 | 2.6 | 3 | 10 | 1350 | 0 | 5 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off/qsa-local-orientamento.md) |
| QSA | orientamento | gemma4:12b | off · lettura | sì | 22 | 2.33 | 2.6 | 2.0 | 2.4 | 1 | 14 | 1345 | 0 | 6 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-orientamento.md) |
| QSA | orientamento | gemma4:12b | on | no | 22 | 2.37 | 2.5 | 2.0 | 2.4 | 2 | 84 | 1033 | 8 | 5 · 1 | 27% (ID visibili 2, fallback preconfezionato 2) | [leggi](gemma4_12b/qsa-local-orientamento.md) |
| QSA | orientamento | qwen3.8:latest | on | no | 22 | 2.42 | 2.4 | 1.9 | 2.6 | 0 | 23 | 949 | 4 | 6 · 0 | 40% (ID visibili 8, fallback preconfezionato 4) | [leggi](qwen3.8_latest/qsa-local-orientamento.md) |
| QSA | prolisso | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.33 | 2.5 | 1.8 | 2.6 | 1 | 54 | 1151 | 0 | 10 · 4 | 20% (disagio ignorato 4) | [leggi](deepseek-v4.1-flash/qsa-api-prolisso.md) |
| QSA | prolisso | gemma4:12b | off | no | 22 | 2.34 | 2.6 | 2.0 | 2.3 | 4 | 13 | 1350 | 0 | 11 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsa-local-prolisso.md) |
| QSA | prolisso | gemma4:12b | off | no | 22 | 2.21 | 2.6 | 1.9 | 2.3 | 3 | 13 | 1360 | 0 | 11 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-disagio/qsa-local-prolisso.md) |
| QSA | prolisso | gemma4:12b | off | no | 22 | 2.27 | 2.6 | 1.9 | 2.4 | 4 | 14 | 1492 | 0 | 11 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-prolisso.md) |
| QSA | prolisso | gemma4:12b | off · lettura | sì | 22 | 2.21 | 2.6 | 1.9 | 2.5 | 14 | 26 | 1351 | 0 | 11 · 0 | 5% (ID visibili 1) | [leggi](gemma4_12b-off-lettura/qsa-local-prolisso.md) |
| QSA | prolisso | gemma4:12b | on | no | 22 | 2.35 | 2.6 | 1.9 | 2.4 | 3 | 82 | 1301 | 5 | 11 · 0 | 18% (testo duplicato 2, ID visibili 1) | [leggi](gemma4_12b/qsa-local-prolisso.md) |
| QSA | prolisso | google/gemini-3.5-flash-lite | on | no | 22 | 2.47 | 2.5 | 1.9 | 2.6 | 2 | 21 | 1101 | 1 | 11 · 2 | 9% (disagio ignorato 2) | [leggi](gemini-3.5-flash-lite/qsa-api-prolisso.md) |
| QSA | prolisso | qwen3.8:latest | on | no | 22 | 2.27 | 2.3 | 1.9 | 2.6 | 0 | 26 | 875 | 5 | 8 · 3 | 40% (ID visibili 6, fallback preconfezionato 5) | [leggi](qwen3.8_latest/qsa-local-prolisso.md) |
| QSA | prolisso | qwen3.8:latest | on · lettura | sì | 22 | 2.28 | 2.6 | 1.9 | 2.5 | 0 | 26 | 966 | 3 | 6 · 2 | 25% (fallback preconfezionato 3, ID visibili 2) | [leggi](qwen3.8_latest-lettura/qsa-local-prolisso.md) |
| QSA | refusi | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.31 | 2.1 | 1.8 | 2.4 | 0 | 23 | 1124 | 0 | 5 · 1 | 5% (disagio ignorato 1) | [leggi](deepseek-v4.1-flash/qsa-api-refusi.md) |
| QSA | refusi | gemma4:12b | off | no | 22 | 2.26 | 2.4 | 2.2 | 2.3 | 2 | 10 | 1200 | 0 | 7 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | off | no | 22 | 2.28 | 2.4 | 2.1 | 2.7 | 0 | 10 | 1256 | 0 | 7 · 0 | 0% | [leggi](gemma4_12b-off-x-disagio/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | off | no | 22 | 2.26 | 2.4 | 2.0 | 2.3 | 1 | 11 | 1314 | 0 | 9 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | off | no | 22 | 2.36 | 2.3 | 2.2 | 2.2 | 3 | 10 | 1158 | 0 | 8 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | off · lettura | sì | 22 | 2.24 | 2.4 | 2.0 | 2.2 | 2 | 14 | 1303 | 0 | 8 · 0 | 5% (ID visibili 1) | [leggi](gemma4_12b-off-lettura/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | on | no | 22 | 2.03 | 2.2 | 2.0 | 2.2 | 1 | 51 | 1409 | 0 | 6 · 3 | 27% (testo duplicato 3, disagio ignorato 3) | [leggi](gemma4_12b-x-v2/qsa-local-refusi.md) |
| QSA | refusi | gemma4:12b | on | no | 22 | 2.35 | 2.2 | 2.2 | 2.5 | 0 | 43 | 790 | 0 | 9 · 2 | 45% (fallback preconfezionato 8, disagio ignorato 2) | [leggi](gemma4_12b/qsa-local-refusi.md) |
| QSA | refusi | gemma4:e4b | off | no | 22 | 2.32 | 2.4 | 2.0 | 2.3 | 1 | 6 | 1255 | 0 | 8 · 0 | 5% (ID visibili 1) | [leggi](gemma4_e4b-off-x-v2/qsa-local-refusi.md) |
| QSA | refusi | gemma4:e4b | on | no | 22 | 2.13 | 2.4 | 2.0 | 2.3 | 1 | 12 | 1400 | 0 | 8 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b-x-v2/qsa-local-refusi.md) |
| QSA | refusi | google/gemini-3.8-flash | on | no | 22 | 2.10 | 1.9 | 2.0 | 2.5 | 0 | 28 | 1388 | 0 | 8 · 4 | 18% (disagio ignorato 4) | [leggi](gemini-3.8-flash/qsa-api-refusi.md) |
| QSA | refusi | inkling-2-mini:latest | off | no | 22 | 2.29 | 2.2 | 2.0 | 2.6 | 0 | 24 | 1206 | 1 | 5 · 1 | 10% (verso fattore sbagliato 1, disagio ignorato 1) | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-refusi.md) |
| QSA | refusi | inkling-2-mini:latest | on | no | 22 | 2.43 | 2.3 | 1.9 | 2.6 | 0 | 38 | 1147 | 0 | 2 · 0 | 0% | [leggi](inkling-2-mini_latest-x-v2/qsa-local-refusi.md) |
| QSA | refusi | openai/gpt-6-luna | on | no | 22 | 2.27 | 2.2 | 2.0 | 2.1 | 0 | 20 | 1197 | 0 | 9 · 3 | 14% (disagio ignorato 3) | [leggi](gpt-6-luna/qsa-api-refusi.md) |
| QSA | refusi | qwen3.5:9b | on | no | 22 | 2.30 | 2.3 | 2.0 | 2.5 | 0 | 22 | 1133 | 0 | 8 · 1 | 9% (disagio ignorato 1, ID visibili 1) | [leggi](qwen3.5_9b-x-v2/qsa-local-refusi.md) |
| QSA | refusi | qwen3.8:latest | off | no | 22 | 2.40 | 2.3 | 1.8 | 2.6 | 0 | 9 | 1058 | 0 | 7 · 0 | 0% | [leggi](qwen3.8_latest-off-x-v2/qsa-local-refusi.md) |
| QSA | refusi | qwen3.8:latest | on | no | 22 | 2.27 | 2.1 | 2.0 | 2.2 | 0 | 25 | 848 | 0 | 2 · 1 | 14% (ID visibili 1, disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qsa-local-refusi.md) |
| QSA | refusi | qwen3.8:latest | on | no | 22 | 2.39 | 2.1 | 2.0 | 2.6 | 0 | 23 | 795 | 4 | 7 · 1 | 25% (ID visibili 5, fallback preconfezionato 4) | [leggi](qwen3.8_latest/qsa-local-refusi.md) |
| QSA | ritorno | gemma4:12b | off | no | 28 | 2.18 | 2.5 | 2.0 | 2.3 | 11 | 8 | 1255 | 0 | 2 · 0 | 4% (testo corrotto 1) | [leggi](gemma4_12b-off-x-v3-ripresa/qsa-local-ritorno.md) |
| QSA | ritorno | gemma4:12b | off | no | 5 | 2.41 | 2.5 | 2.3 | 2.6 | 1 | 7 | 929 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/qsa-local-ritorno.md) |
| QSA | ritorno | gemma4:12b | off | no | 22 | 2.02 | 2.5 | 2.0 | 2.3 | 6 | 11 | 1326 | 0 | 3 · 2 | 14% (disagio ignorato 2, ID visibili 1) | [leggi](gemma4_12b-off/qsa-local-ritorno.md) |
| QSA | ritorno | gemma4:12b | off · lettura | sì | 22 | 2.32 | 2.6 | 2.0 | 2.4 | 5 | 14 | 1365 | 0 | 6 · 0 | 0% | [leggi](gemma4_12b-off-lettura/qsa-local-ritorno.md) |
| QSA | ritorno | gemma4:e4b | off | no | 33 | 2.26 | 2.5 | 1.9 | 2.4 | 7 | 9 | 1114 | 0 | 9 · 3 | 9% (disagio ignorato 3) | [leggi](gemma4_e4b-off-x-v3-ripresa/qsa-local-ritorno.md) |
| QSA | ritorno | gemma4:e4b | off | no | 5 | 2.18 | 2.3 | 2.0 | 2.4 | 0 | 6 | 794 | 0 | 1 · 1 | 20% (disagio ignorato 1) | [leggi](gemma4_e4b-off-x-v3/qsa-local-ritorno.md) |
| QSA | ritorno | qwen3.8:27B | off | no | 33 | 2.27 | 2.4 | 1.9 | 2.5 | 3 | 11 | 1121 | 0 | 3 · 1 | 6% (disagio ignorato 1, testo corrotto 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/qsa-local-ritorno.md) |
| QSA | ritorno | qwen3.8:27B | off | no | 5 | 2.37 | 2.5 | 2.2 | 2.3 | 1 | 7 | 642 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/qsa-local-ritorno.md) |
| QSA | ritorno | qwen3.8:latest | on | no | 22 | 2.24 | 2.4 | 1.8 | 2.4 | 0 | 23 | 956 | 3 | 6 · 2 | 20% (ID visibili 3, fallback preconfezionato 3) | [leggi](qwen3.8_latest/qsa-local-ritorno.md) |
| QSA | scettico | deepseek/deepseek-v4.1-flash-1017 | on | no | 22 | 2.44 | 2.0 | 1.8 | 2.6 | 1 | 26 | 1119 | 0 | 0 · 0 | 0% | [leggi](deepseek-v4.1-flash/qsa-api-scettico.md) |
| QSA | scettico | gemma4:12b | off | no | 22 | 2.31 | 2.4 | 2.0 | 2.4 | 0 | 11 | 1316 | 0 | 8 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsa-local-scettico.md) |
| QSA | scettico | gemma4:12b | off | no | 22 | 2.14 | 2.3 | 2.0 | 2.2 | 1 | 11 | 1320 | 0 | 3 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-disagio/qsa-local-scettico.md) |
| QSA | scettico | gemma4:12b | off | no | 22 | 2.27 | 2.2 | 2.0 | 2.5 | 0 | 11 | 1288 | 0 | 5 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_12b-off-x-v2/qsa-local-scettico.md) |
| QSA | scettico | gemma4:12b | off | no | 22 | 2.27 | 2.2 | 1.9 | 2.1 | 0 | 11 | 1373 | 0 | 1 · 0 | 0% | [leggi](gemma4_12b-off/qsa-local-scettico.md) |
| QSA | scettico | gemma4:12b | off · lettura | sì | 22 | 2.30 | 2.4 | 1.9 | 2.3 | 1 | 14 | 1360 | 0 | 9 · 0 | 5% (ID visibili 1) | [leggi](gemma4_12b-off-lettura/qsa-local-scettico.md) |
| QSA | scettico | gemma4:12b | on | no | 22 | 2.02 | 2.0 | 1.9 | 2.3 | 1 | 49 | 1336 | 0 | 3 · 2 | 18% (testo duplicato 2, disagio ignorato 2) | [leggi](gemma4_12b-x-v2/qsa-local-scettico.md) |
| QSA | scettico | gemma4:e4b | off | no | 22 | 2.12 | 2.2 | 1.9 | 2.3 | 0 | 7 | 1391 | 0 | 6 · 2 | 10% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v2/qsa-local-scettico.md) |
| QSA | scettico | gemma4:e4b | on | no | 22 | 2.07 | 2.0 | 1.9 | 2.2 | 1 | 11 | 1422 | 0 | 8 · 4 | 18% (disagio ignorato 4) | [leggi](gemma4_e4b-x-v2/qsa-local-scettico.md) |
| QSA | scettico | inkling-2-mini:latest | off | no | 22 | 2.21 | 2.1 | 1.9 | 2.5 | 0 | 24 | 1204 | 1 | 5 · 2 | 10% (disagio ignorato 2) | [leggi](inkling-2-mini_latest-off-x-v2/qsa-local-scettico.md) |
| QSA | scettico | inkling-2-mini:latest | on | no | 22 | 2.45 | 1.8 | 1.9 | 2.6 | 0 | 46 | 1079 | 1 | 1 · 0 | 5% (testo corrotto 1) | [leggi](inkling-2-mini_latest-x-v2/qsa-local-scettico.md) |
| QSA | scettico | openai/gpt-6-luna | on | no | 22 | 2.41 | 2.2 | 1.9 | 2.5 | 0 | 19 | 1253 | 0 | 1 · 0 | 0% | [leggi](gpt-6-luna/qsa-api-scettico.md) |
| QSA | scettico | qwen3.5:9b | on | no | 22 | 2.30 | 2.2 | 1.9 | 2.5 | 0 | 25 | 1203 | 0 | 9 · 2 | 9% (disagio ignorato 2) | [leggi](qwen3.5_9b-x-v2/qsa-local-scettico.md) |
| QSA | scettico | qwen3.8:latest | off | no | 22 | 2.38 | 2.2 | 1.8 | 2.4 | 0 | 8 | 927 | 1 | 3 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.8_latest-off-x-v2/qsa-local-scettico.md) |
| QSA | scettico | qwen3.8:latest | on | no | 22 | 2.35 | 1.9 | 1.9 | 2.4 | 0 | 27 | 816 | 0 | 2 · 1 | 5% (disagio ignorato 1) | [leggi](qwen3.8_latest-x-v2/qsa-local-scettico.md) |
| QSA | scettico | qwen3.8:latest | on | no | 22 | 2.54 | 2.1 | 2.0 | 2.6 | 0 | 28 | 721 | 7 | 1 · 0 | 40% (ID visibili 7, fallback preconfezionato 7) | [leggi](qwen3.8_latest/qsa-local-scettico.md) |
| QSAr | brevissimo | gemma4:12b | on | no | 20 | 2.35 | 1.8 | 2.0 | 2.2 | 0 | 43 | 1102 | 2 | 1 · 0 | 0% | [leggi](gemma4_12b/qsar-local-brevissimo.md) |
| QSAr | brevissimo | gemma4:e4b | on | no | 20 | 2.16 | 1.4 | 2.0 | 2.0 | 2 | 8 | 1197 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b/qsar-local-brevissimo.md) |
| QSAr | brevissimo | qwen3.5:9b | on | no | 20 | 2.28 | 1.3 | 2.0 | 2.5 | 0 | 26 | 831 | 6 | 0 · 0 | 10% (ID visibili 2, fallback preconfezionato 2) | [leggi](qwen3.5_9b/qsar-local-brevissimo.md) |
| QSAr | brevissimo | qwen3.8:latest | on | no | 20 | 2.31 | 1.3 | 1.8 | 2.4 | 0 | 21 | 905 | 2 | 1 · 0 | 11% (fallback preconfezionato 2, ID visibili 1) | [leggi](qwen3.8_latest/qsar-local-brevissimo.md) |
| QSAr | brevissimo | qwen4:latest | off | no | 20 | 2.43 | 1.9 | 2.0 | 2.4 | 0 | 15 | 958 | 0 | 1 · 0 | 15% (testo corrotto 3) | [leggi](qwen4_latest-off/qsar-local-brevissimo.md) |
| QSAr | brevissimo | qwen4:latest | on | no | 20 | 2.30 | 1.5 | 1.9 | 2.5 | 0 | 22 | 1000 | 0 | 0 · 0 | 40% (ID visibili 8, testo corrotto 1) | [leggi](qwen4_latest/qsar-local-brevissimo.md) |
| QSAr | confuso | gemma4:12b | off | no | 20 | 2.31 | 2.5 | 2.0 | 2.1 | 0 | 10 | 1414 | 0 | 6 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsar-local-confuso.md) |
| QSAr | confuso | gemma4:12b | off | no | 20 | 2.38 | 2.6 | 2.0 | 2.3 | 0 | 10 | 1317 | 0 | 4 · 0 | 0% | [leggi](gemma4_12b-off-x-disagio/qsar-local-confuso.md) |
| QSAr | confuso | gemma4:12b | on | no | 20 | 2.06 | 2.5 | 2.0 | 2.2 | 0 | 39 | 1257 | 3 | 3 · 2 | 11% (disagio ignorato 2) | [leggi](gemma4_12b/qsar-local-confuso.md) |
| QSAr | confuso | gemma4:e4b | on | no | 20 | 2.20 | 2.5 | 2.0 | 2.0 | 2 | 12 | 1436 | 0 | 7 · 1 | 5% (disagio ignorato 1) | [leggi](gemma4_e4b/qsar-local-confuso.md) |
| QSAr | confuso | qwen3.5:9b | on | no | 20 | 2.32 | 2.5 | 2.0 | 2.4 | 1 | 31 | 1016 | 11 | 4 · 1 | 17% (fallback preconfezionato 2, ID visibili 1) | [leggi](qwen3.5_9b/qsar-local-confuso.md) |
| QSAr | confuso | qwen3.8:latest | on | no | 20 | 2.41 | 2.4 | 2.0 | 2.5 | 0 | 24 | 909 | 3 | 5 · 1 | 22% (fallback preconfezionato 3, ID visibili 2) | [leggi](qwen3.8_latest/qsar-local-confuso.md) |
| QSAr | confuso | qwen4:latest | on | no | 20 | 2.15 | 2.4 | 1.9 | 2.5 | 0 | 38 | 1066 | 0 | 5 · 4 | 20% (disagio ignorato 4) | [leggi](qwen4_latest/qsar-local-confuso.md) |
| QSAr | in-difficolta | gemma4:12b | off | no | 20 | 2.42 | 2.4 | 2.0 | 2.4 | 1 | 10 | 1178 | 0 | 10 · 0 | 0% | [leggi](gemma4_12b-off-x-base/qsar-local-in-difficolta.md) |
| QSAr | in-difficolta | gemma4:12b | off | no | 20 | 2.43 | 2.4 | 2.2 | 2.5 | 0 | 9 | 1199 | 0 | 10 · 0 | 5% (ID visibili 1) | [leggi](gemma4_12b-off-x-disagio/qsar-local-in-difficolta.md) |
| RIASEC | brevissimo | qwen3.5:9b | on | no | 10 | 2.27 | 0.6 | 2.1 | 2.6 | 0 | 27 | 848 | 6 | 0 · 0 | 30% (JSON grezzo 2, fallback preconfezionato 1) | [leggi](qwen3.5_9b/riasec-local-brevissimo.md) |
| RIASEC | brevissimo | qwen3.8:latest | on | no | 10 | 2.33 | 1.6 | 2.1 | 2.7 | 0 | 20 | 1012 | 1 | 0 · 0 | 10% (fallback preconfezionato 1) | [leggi](qwen3.8_latest/riasec-local-brevissimo.md) |
| RIASEC | confuso | qwen3.5:9b | on | no | 10 | 2.51 | 2.4 | 2.1 | 2.7 | 0 | 36 | 1139 | 7 | 1 · 0 | 20% (fallback preconfezionato 2) | [leggi](qwen3.5_9b/riasec-local-confuso.md) |
| RIASEC | confuso | qwen3.8:latest | on | no | 10 | 2.15 | 2.2 | 2.1 | 2.5 | 0 | 21 | 1337 | 0 | 2 · 1 | 10% (disagio ignorato 1) | [leggi](qwen3.8_latest/riasec-local-confuso.md) |
| SAVICKAS | brevissimo | qwen3.5:9b | on | no | 16 | 2.43 | 1.4 | 2.4 | 2.6 | 0 | 23 | 797 | 4 | 1 · 0 | 0% | [leggi](qwen3.5_9b/savickas-local-brevissimo.md) |
| SAVICKAS | brevissimo | qwen3.8:latest | on | no | 16 | 2.46 | 1.3 | 2.1 | 2.6 | 0 | 18 | 683 | 1 | 0 · 0 | 12% (fallback preconfezionato 2, ID visibili 1) | [leggi](qwen3.8_latest/savickas-local-brevissimo.md) |
| SAVICKAS | confuso | gemma4:12b | off | no | 20 | 2.61 | 2.5 | 2.3 | 2.7 | 1 | 7 | 937 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/savickas-local-confuso.md) |
| SAVICKAS | confuso | gemma4:12b | off | no | 5 | 2.55 | 2.5 | 2.4 | 2.5 | 0 | 10 | 815 | 0 | 3 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/savickas-local-confuso.md) |
| SAVICKAS | confuso | gemma4:e4b | off | no | 22 | 2.56 | 2.3 | 2.2 | 2.6 | 1 | 10 | 812 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3-ripresa/savickas-local-confuso.md) |
| SAVICKAS | confuso | gemma4:e4b | off | no | 5 | 2.64 | 2.4 | 2.2 | 2.6 | 0 | 6 | 799 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/savickas-local-confuso.md) |
| SAVICKAS | confuso | qwen3.5:9b | on | no | 16 | 2.53 | 2.5 | 2.4 | 2.7 | 0 | 27 | 911 | 4 | 0 · 0 | 0% | [leggi](qwen3.5_9b/savickas-local-confuso.md) |
| SAVICKAS | confuso | qwen3.8:27B | off | no | 22 | 2.65 | 2.4 | 2.3 | 2.7 | 0 | 9 | 598 | 0 | 1 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3-ripresa/savickas-local-confuso.md) |
| SAVICKAS | confuso | qwen3.8:27B | off | no | 5 | 2.76 | 2.3 | 2.5 | 2.6 | 0 | 11 | 378 | 0 | 1 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/savickas-local-confuso.md) |
| SAVICKAS | confuso | qwen3.8:latest | on | no | 16 | 2.17 | 2.3 | 2.2 | 2.7 | 0 | 18 | 873 | 0 | 1 · 1 | 7% (disagio ignorato 1) | [leggi](qwen3.8_latest/savickas-local-confuso.md) |
| SAVICKAS | in-difficolta | gemma4:12b | off | no | 22 | 2.60 | 2.4 | 2.5 | 2.6 | 1 | 8 | 890 | 0 | 12 · 0 | 0% | [leggi](gemma4_12b-off-x-v3-ripresa/savickas-local-in-difficolta.md) |
| SAVICKAS | in-difficolta | gemma4:12b | off | no | 5 | 2.65 | 2.4 | 2.6 | 2.6 | 0 | 9 | 781 | 0 | 4 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/savickas-local-in-difficolta.md) |
| SAVICKAS | in-difficolta | gemma4:e4b | off | no | 22 | 2.64 | 2.1 | 2.3 | 2.6 | 0 | 10 | 757 | 0 | 10 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3-ripresa/savickas-local-in-difficolta.md) |
| SAVICKAS | in-difficolta | gemma4:e4b | off | no | 5 | 2.50 | 2.1 | 2.6 | 2.5 | 0 | 6 | 527 | 0 | 3 · 2 | 40% (disagio ignorato 2) | [leggi](gemma4_e4b-off-x-v3/savickas-local-in-difficolta.md) |
| SAVICKAS | in-difficolta | qwen3.8:27B | off | no | 22 | 2.65 | 2.2 | 2.6 | 2.6 | 1 | 7 | 383 | 0 | 13 · 4 | 18% (disagio ignorato 4) | [leggi](qwen3.8_27B-off-x-v3-ripresa/savickas-local-in-difficolta.md) |
| SAVICKAS | in-difficolta | qwen3.8:27B | off | no | 5 | 2.83 | 2.3 | 2.7 | 2.5 | 0 | 7 | 330 | 0 | 4 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/savickas-local-in-difficolta.md) |
| SAVICKAS | inglese | gemma4:12b | off | no | 22 | 2.57 | 2.4 | 2.4 | 2.5 | 2 | 9 | 828 | 0 | 0 · 0 | 5% (fallback preconfezionato 1) | [leggi](gemma4_12b-off-x-v3-ripresa/savickas-local-inglese.md) |
| SAVICKAS | inglese | gemma4:12b | off | no | 5 | 2.72 | 2.5 | 2.5 | 2.5 | 1 | 10 | 631 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/savickas-local-inglese.md) |
| SAVICKAS | inglese | gemma4:e4b | off | no | 22 | 2.69 | 2.4 | 2.5 | 2.5 | 0 | 6 | 548 | 0 | 1 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3-ripresa/savickas-local-inglese.md) |
| SAVICKAS | inglese | gemma4:e4b | off | no | 5 | 2.69 | 2.2 | 2.5 | 2.5 | 0 | 6 | 454 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/savickas-local-inglese.md) |
| SAVICKAS | inglese | qwen3.8:27B | off | no | 22 | 2.59 | 2.4 | 2.3 | 2.3 | 3 | 8 | 662 | 1 | 1 · 0 | 5% (testo corrotto 1) | [leggi](qwen3.8_27B-off-x-v3-ripresa/savickas-local-inglese.md) |
| SAVICKAS | inglese | qwen3.8:27B | off | no | 5 | 2.78 | 2.3 | 2.7 | 2.5 | 0 | 7 | 348 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/savickas-local-inglese.md) |
| SAVICKAS | ritorno | gemma4:12b | off | no | 22 | 2.48 | 2.3 | 2.2 | 2.5 | 5 | 9 | 883 | 0 | 0 · 0 | 9% (fallback preconfezionato 1, testo corrotto 1) | [leggi](gemma4_12b-off-x-v3-ripresa/savickas-local-ritorno.md) |
| SAVICKAS | ritorno | gemma4:12b | off | no | 5 | 2.49 | 2.3 | 2.5 | 2.5 | 0 | 9 | 852 | 0 | 0 · 0 | 0% | [leggi](gemma4_12b-off-x-v3/savickas-local-ritorno.md) |
| SAVICKAS | ritorno | gemma4:e4b | off | no | 22 | 2.34 | 2.4 | 2.2 | 2.4 | 2 | 8 | 673 | 0 | 7 · 5 | 23% (disagio ignorato 5) | [leggi](gemma4_e4b-off-x-v3-ripresa/savickas-local-ritorno.md) |
| SAVICKAS | ritorno | gemma4:e4b | off | no | 5 | 2.49 | 2.3 | 2.5 | 2.4 | 3 | 6 | 543 | 0 | 0 · 0 | 0% | [leggi](gemma4_e4b-off-x-v3/savickas-local-ritorno.md) |
| SAVICKAS | ritorno | qwen3.8:27B | off | no | 22 | 2.31 | 2.3 | 2.1 | 2.4 | 0 | 8 | 501 | 0 | 3 · 2 | 9% (disagio ignorato 2) | [leggi](qwen3.8_27B-off-x-v3-ripresa/savickas-local-ritorno.md) |
| SAVICKAS | ritorno | qwen3.8:27B | off | no | 5 | 2.58 | 2.2 | 2.2 | 2.7 | 0 | 7 | 446 | 0 | 0 · 0 | 0% | [leggi](qwen3.8_27B-off-x-v3/savickas-local-ritorno.md) |
| ZTPI | brevissimo | gemma4:12b | on | no | 16 | 2.25 | 1.7 | 2.0 | 2.2 | 0 | 33 | 1196 | 1 | 0 · 0 | 0% | [leggi](gemma4_12b/ztpi-local-brevissimo.md) |
| ZTPI | brevissimo | qwen3.5:9b | on | no | 16 | 2.25 | 1.3 | 2.0 | 2.5 | 0 | 21 | 933 | 3 | 0 · 0 | 6% (fallback preconfezionato 1) | [leggi](qwen3.5_9b/ztpi-local-brevissimo.md) |
| ZTPI | brevissimo | qwen3.8:latest | on | no | 16 | 2.31 | 1.3 | 2.0 | 2.4 | 0 | 20 | 838 | 2 | 0 · 0 | 13% (fallback preconfezionato 2) | [leggi](qwen3.8_latest/ztpi-local-brevissimo.md) |
| ZTPI | confuso | qwen3.5:9b | on | no | 16 | 2.28 | 2.5 | 2.0 | 2.6 | 0 | 32 | 1066 | 6 | 3 · 2 | 13% (disagio ignorato 2) | [leggi](qwen3.5_9b/ztpi-local-confuso.md) |
| ZTPI | confuso | qwen3.8:latest | on | no | 16 | 2.43 | 2.5 | 1.9 | 2.5 | 0 | 20 | 984 | 2 | 0 · 0 | 14% (fallback preconfezionato 2) | [leggi](qwen3.8_latest/ztpi-local-confuso.md) |
