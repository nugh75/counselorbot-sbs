# Etichette decisionali sulle conversazioni simulate

Modello decisionale locale: `d1` (Ollama System One), domande versione `q1`.
Dati per la valutazione in chat e per scegliere esempi di fine-tuning (#1134), non un verdetto.
Soglie: noul ≥ 0,5; «lode netta» = score ≥ 1,5. Rigenerato da `scripts/label_decisions.py`.

| modello | strumento | conv. | turni bot | chiude con domanda di verifica | lode media (0-3) | lode netta (≥2) | dà consigli | risponde allo studente | studente chiede chiarimento | materiale richiesto dallo studente |
|---|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | QSA | 2 | 42 | 64% | 0.23 | 0% | 57% | 57% | 55% | none:12 strategies:8 concept:2 |
| gemma4_12b | QSAr | 2 | 37 | 68% | 0.29 | 0% | 51% | 72% | 55% | none:11 strategies:7 concept:2 |
| gemma4_12b | ZTPI | 1 | 15 | 80% | 0.26 | 0% | 20% | 43% | 25% | none:7 strategies:1 |
| gemma4_12b-off | QSA | 2 | 44 | 68% | 0.36 | 5% | 57% | 68% | 64% | none:12 strategies:8 concept:2 |
| gemma4_e4b | QSA | 2 | 44 | 59% | 0.37 | 0% | 43% | 68% | 55% | none:11 strategies:8 concept:3 |
| gemma4_e4b | QSAr | 2 | 40 | 40% | 0.48 | 10% | 70% | 65% | 55% | none:11 strategies:9 |
| qwen3.5_9b | FILO | 2 | 8 | 50% | 0.29 | 0% | 75% | 83% | 50% | none:3 strategies:3 |
| qwen3.5_9b | LIBERA | 2 | 6 | 100% | 0.54 | 0% | 33% | 100% | 67% | none:3 strategies:2 concept:1 |
| qwen3.5_9b | QAP | 2 | 30 | 57% | 0.33 | 0% | 33% | 67% | 56% | none:7 strategies:7 orientation:1 concept:1 |
| qwen3.5_9b | QPCC | 2 | 33 | 70% | 0.35 | 3% | 30% | 65% | 50% | none:11 strategies:4 concept:3 |
| qwen3.5_9b | QPCS | 2 | 34 | 68% | 0.49 | 12% | 47% | 71% | 50% | strategies:8 none:6 concept:3 orientation:1 |
| qwen3.5_9b | QSA | 2 | 42 | 74% | 0.20 | 0% | 55% | 76% | 59% | none:10 strategies:10 concept:2 |
| qwen3.5_9b | QSAr | 2 | 37 | 73% | 0.23 | 3% | 51% | 67% | 50% | none:10 strategies:8 concept:2 |
| qwen3.5_9b | RIASEC | 2 | 20 | 45% | 0.32 | 0% | 20% | 40% | 50% | none:6 concept:4 |
| qwen3.5_9b | SAVICKAS | 2 | 31 | 42% | 0.32 | 0% | 42% | 80% | 50% | none:14 strategies:2 |
| qwen3.5_9b | ZTPI | 2 | 31 | 87% | 0.25 | 0% | 48% | 69% | 50% | none:9 concept:4 strategies:3 |
| qwen3.8_latest | FILO | 2 | 8 | 25% | 0.22 | 0% | 100% | 83% | 50% | none:3 concept:2 strategies:1 |
| qwen3.8_latest | LIBERA | 2 | 6 | 83% | 0.32 | 0% | 0% | 100% | 67% | none:3 concept:2 strategies:1 |
| qwen3.8_latest | QAP | 2 | 31 | 58% | 0.31 | 0% | 35% | 93% | 50% | none:7 strategies:7 orientation:1 concept:1 |
| qwen3.8_latest | QPCC | 2 | 34 | 62% | 0.24 | 0% | 32% | 82% | 56% | none:10 strategies:6 concept:2 |
| qwen3.8_latest | QPCS | 2 | 33 | 64% | 0.45 | 0% | 48% | 75% | 56% | none:10 strategies:6 concept:2 |
| qwen3.8_latest | QSA | 2 | 42 | 64% | 0.20 | 0% | 29% | 62% | 45% | none:10 strategies:9 concept:3 |
| qwen3.8_latest | QSAr | 2 | 36 | 78% | 0.20 | 0% | 44% | 65% | 45% | none:13 strategies:6 concept:1 |
| qwen3.8_latest | RIASEC | 2 | 19 | 68% | 0.34 | 0% | 53% | 56% | 50% | none:5 concept:3 orientation:2 |
| qwen3.8_latest | SAVICKAS | 2 | 30 | 23% | 0.21 | 0% | 23% | 73% | 50% | none:11 strategies:5 |
| qwen3.8_latest | ZTPI | 2 | 28 | 68% | 0.21 | 0% | 36% | 69% | 50% | none:10 concept:3 strategies:3 |
