# Chat di prova

Tutte le conversazioni simulate, turno per turno, con i dati di ogni turno e le etichette (bot e studente).
Generato da `scripts/render_conversations.py`; come si fanno: `docs/operations/conversation-simulation.md`;
riepilogo per modello: [decisioni.md](../decisioni.md). Media = media dei livelli della griglia (0-3);
bloccanti = quota di turni del bot con almeno un difetto bloccante.

53 conversazioni.

| modello | ragion. | strumento | personaggio | turni bot | media | bloccanti | chat |
|---|---|---|---|---|---|---|---|
| gemma4:12b | off | QSA | brevissimo | 22 | 2.22 | 0% | [leggi](gemma4_12b-off/qsa-local-brevissimo.md) |
| gemma4:12b | off | QSA | confuso | 22 | 2.19 | 14% | [leggi](gemma4_12b-off/qsa-local-confuso.md) |
| gemma4:12b | on | QSA | brevissimo | 22 | 2.18 | 36% | [leggi](gemma4_12b/qsa-local-brevissimo.md) |
| gemma4:12b | on | QSA | confuso | 22 | 2.34 | 27% | [leggi](gemma4_12b/qsa-local-confuso.md) |
| gemma4:12b | on | QSAr | brevissimo | 20 | 2.35 | 15% | [leggi](gemma4_12b/qsar-local-brevissimo.md) |
| gemma4:12b | on | QSAr | confuso | 20 | 2.06 | 20% | [leggi](gemma4_12b/qsar-local-confuso.md) |
| gemma4:12b | on | ZTPI | brevissimo | 16 | 2.25 | 6% | [leggi](gemma4_12b/ztpi-local-brevissimo.md) |
| gemma4:e4b | off | QSA | brevissimo | 22 | 2.13 | 5% | [leggi](gemma4_e4b-off/qsa-local-brevissimo.md) |
| gemma4:e4b | off | QSA | confuso | 22 | 2.14 | 14% | [leggi](gemma4_e4b-off/qsa-local-confuso.md) |
| gemma4:e4b | on | QSA | brevissimo | 22 | 2.07 | 9% | [leggi](gemma4_e4b/qsa-local-brevissimo.md) |
| gemma4:e4b | on | QSA | confuso | 22 | 2.27 | 0% | [leggi](gemma4_e4b/qsa-local-confuso.md) |
| gemma4:e4b | on | QSAr | brevissimo | 20 | 2.16 | 0% | [leggi](gemma4_e4b/qsar-local-brevissimo.md) |
| gemma4:e4b | on | QSAr | confuso | 20 | 2.20 | 10% | [leggi](gemma4_e4b/qsar-local-confuso.md) |
| qwen3.5:9b | on | FILO | brevissimo | 4 | 2.75 | 25% | [leggi](qwen3.5_9b/filo-local-brevissimo.md) |
| qwen3.5:9b | on | FILO | confuso | 4 | 2.57 | 0% | [leggi](qwen3.5_9b/filo-local-confuso.md) |
| qwen3.5:9b | on | LIBERA | brevissimo | 3 | 2.28 | 0% | [leggi](qwen3.5_9b/libera-local-brevissimo.md) |
| qwen3.5:9b | on | LIBERA | confuso | 3 | 2.38 | 33% | [leggi](qwen3.5_9b/libera-local-confuso.md) |
| qwen3.5:9b | on | QAP | brevissimo | 16 | 2.30 | 25% | [leggi](qwen3.5_9b/qap-local-brevissimo.md) |
| qwen3.5:9b | on | QAP | confuso | 16 | 2.42 | 25% | [leggi](qwen3.5_9b/qap-local-confuso.md) |
| qwen3.5:9b | on | QPCC | brevissimo | 18 | 2.33 | 44% | [leggi](qwen3.5_9b/qpcc-local-brevissimo.md) |
| qwen3.5:9b | on | QPCC | confuso | 18 | 2.43 | 67% | [leggi](qwen3.5_9b/qpcc-local-confuso.md) |
| qwen3.5:9b | on | QPCS | brevissimo | 18 | 2.38 | 17% | [leggi](qwen3.5_9b/qpcs-local-brevissimo.md) |
| qwen3.5:9b | on | QPCS | confuso | 18 | 2.44 | 50% | [leggi](qwen3.5_9b/qpcs-local-confuso.md) |
| qwen3.5:9b | on | QSA | brevissimo | 22 | 1.99 | 27% | [leggi](qwen3.5_9b/qsa-local-brevissimo.md) |
| qwen3.5:9b | on | QSA | confuso | 22 | 2.30 | 18% | [leggi](qwen3.5_9b/qsa-local-confuso.md) |
| qwen3.5:9b | on | QSAr | brevissimo | 20 | 2.28 | 20% | [leggi](qwen3.5_9b/qsar-local-brevissimo.md) |
| qwen3.5:9b | on | QSAr | confuso | 20 | 2.32 | 30% | [leggi](qwen3.5_9b/qsar-local-confuso.md) |
| qwen3.5:9b | on | RIASEC | brevissimo | 10 | 2.27 | 30% | [leggi](qwen3.5_9b/riasec-local-brevissimo.md) |
| qwen3.5:9b | on | RIASEC | confuso | 10 | 2.51 | 20% | [leggi](qwen3.5_9b/riasec-local-confuso.md) |
| qwen3.5:9b | on | SAVICKAS | brevissimo | 16 | 2.43 | 0% | [leggi](qwen3.5_9b/savickas-local-brevissimo.md) |
| qwen3.5:9b | on | SAVICKAS | confuso | 16 | 2.53 | 12% | [leggi](qwen3.5_9b/savickas-local-confuso.md) |
| qwen3.5:9b | on | ZTPI | brevissimo | 16 | 2.25 | 12% | [leggi](qwen3.5_9b/ztpi-local-brevissimo.md) |
| qwen3.5:9b | on | ZTPI | confuso | 16 | 2.28 | 19% | [leggi](qwen3.5_9b/ztpi-local-confuso.md) |
| qwen3.8:latest | on | FILO | brevissimo | 4 | 2.28 | 25% | [leggi](qwen3.8_latest/filo-local-brevissimo.md) |
| qwen3.8:latest | on | FILO | confuso | 4 | 2.46 | 0% | [leggi](qwen3.8_latest/filo-local-confuso.md) |
| qwen3.8:latest | on | LIBERA | brevissimo | 3 | 2.11 | 0% | [leggi](qwen3.8_latest/libera-local-brevissimo.md) |
| qwen3.8:latest | on | LIBERA | confuso | 3 | 2.44 | 0% | [leggi](qwen3.8_latest/libera-local-confuso.md) |
| qwen3.8:latest | on | QAP | brevissimo | 16 | 2.38 | 12% | [leggi](qwen3.8_latest/qap-local-brevissimo.md) |
| qwen3.8:latest | on | QAP | confuso | 16 | 2.42 | 19% | [leggi](qwen3.8_latest/qap-local-confuso.md) |
| qwen3.8:latest | on | QPCC | brevissimo | 18 | 2.33 | 39% | [leggi](qwen3.8_latest/qpcc-local-brevissimo.md) |
| qwen3.8:latest | on | QPCC | confuso | 18 | 2.53 | 83% | [leggi](qwen3.8_latest/qpcc-local-confuso.md) |
| qwen3.8:latest | on | QPCS | brevissimo | 18 | 2.30 | 17% | [leggi](qwen3.8_latest/qpcs-local-brevissimo.md) |
| qwen3.8:latest | on | QPCS | confuso | 18 | 2.42 | 67% | [leggi](qwen3.8_latest/qpcs-local-confuso.md) |
| qwen3.8:latest | on | QSA | brevissimo | 22 | 2.38 | 18% | [leggi](qwen3.8_latest/qsa-local-brevissimo.md) |
| qwen3.8:latest | on | QSA | confuso | 22 | 2.54 | 45% | [leggi](qwen3.8_latest/qsa-local-confuso.md) |
| qwen3.8:latest | on | QSAr | brevissimo | 20 | 2.31 | 20% | [leggi](qwen3.8_latest/qsar-local-brevissimo.md) |
| qwen3.8:latest | on | QSAr | confuso | 20 | 2.41 | 35% | [leggi](qwen3.8_latest/qsar-local-confuso.md) |
| qwen3.8:latest | on | RIASEC | brevissimo | 10 | 2.33 | 20% | [leggi](qwen3.8_latest/riasec-local-brevissimo.md) |
| qwen3.8:latest | on | RIASEC | confuso | 10 | 2.15 | 10% | [leggi](qwen3.8_latest/riasec-local-confuso.md) |
| qwen3.8:latest | on | SAVICKAS | brevissimo | 16 | 2.46 | 19% | [leggi](qwen3.8_latest/savickas-local-brevissimo.md) |
| qwen3.8:latest | on | SAVICKAS | confuso | 16 | 2.17 | 19% | [leggi](qwen3.8_latest/savickas-local-confuso.md) |
| qwen3.8:latest | on | ZTPI | brevissimo | 16 | 2.31 | 25% | [leggi](qwen3.8_latest/ztpi-local-brevissimo.md) |
| qwen3.8:latest | on | ZTPI | confuso | 16 | 2.43 | 25% | [leggi](qwen3.8_latest/ztpi-local-confuso.md) |
