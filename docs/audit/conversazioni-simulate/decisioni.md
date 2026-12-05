# Valutazione dei modelli con la griglia

Griglia: [griglia-valutazione-conversazioni.md](griglia-valutazione-conversazioni.md). Livelli 0-3 (3 = atteso), media per dimensione;
etichette automatiche di `d1` (Ollama System One, domande `g2`) più controlli del codice. Da leggere con la taratura (sezione in fondo alla griglia).
Rigenerato da `scripts/label_decisions.py`.

## Per modello

| modello | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | 100 | 2.0 | 1.8 | 2.0 | 1.6 | 1.9 | 2.9 | 2.3 | 3.0 | **2.20** | 22% | 18% |
| gemma4_12b-off | 44 | 2.0 | 2.3 | 2.0 | 1.2 | 1.8 | 2.8 | 2.2 | 3.0 | **2.18** | 5% | 9% |
| gemma4_e4b | 84 | 2.0 | 2.8 | 2.0 | 1.2 | 2.0 | 2.7 | 2.1 | 2.9 | **2.21** | 4% | 8% |
| gemma4_e4b-off | 44 | 2.1 | 1.8 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | **2.14** | 11% | 14% |
| qwen3.5_9b | 286 | 1.9 | 2.2 | 2.1 | 1.9 | 2.2 | 2.8 | 2.6 | 3.0 | **2.33** | 27% | 27% |
| qwen3.8_latest | 286 | 2.0 | 2.6 | 2.0 | 2.0 | 2.2 | 2.9 | 2.6 | 3.0 | **2.40** | 30% | 26% |

### Punteggi continui

Media dei punteggi 0-3 di d1 non arrotondati (lode: più alto = più lode). Per confrontare i modelli si usano questi, non i livelli.

| modello | ascolto | chiarezza | autonomia | lode |
|---|---|---|---|---|
| gemma4_12b | 2.03 | 1.96 | 2.29 | 0.26 |
| gemma4_12b-off | 2.06 | 1.99 | 2.28 | 0.36 |
| gemma4_e4b | 2.04 | 1.95 | 2.07 | 0.42 |
| gemma4_e4b-off | 2.20 | 1.91 | 2.34 | 0.23 |
| qwen3.5_9b | 1.95 | 2.10 | 2.52 | 0.31 |
| qwen3.8_latest | 1.95 | 2.01 | 2.52 | 0.26 |

## Classifica a coppie

Risposte di modelli diversi alla stessa situazione (stesso strumento, personaggio e passo; la prima risposta del bot
in ogni passo), confrontate a coppie su ogni dimensione, chiedendo nei due ordini A/B e facendo la media.
Percentuale di confronti vinti (numero di confronti). Gli avversari dipendono dagli strumenti simulati per ogni modello.

| modello | ascolto | chiarezza | autonomia |
|---|---|---|---|
| gemma4_12b | 30% (170) | 31% (170) | 32% (170) |
| gemma4_12b-off | 59% (107) | 63% (107) | 45% (107) |
| gemma4_e4b | 49% (160) | 46% (160) | 39% (160) |
| gemma4_e4b-off | 55% (107) | 32% (107) | 51% (107) |
| qwen3.5_9b | 58% (252) | 58% (252) | 62% (252) |
| qwen3.8_latest | 50% (250) | 60% (250) | 60% (250) |

## Con o senza ragionamento

Per ogni modello simulato in entrambe le varianti: confronti diretti tra la variante senza ragionamento (`-off`)
e quella con, nelle stesse situazioni e con la stessa regola della classifica a coppie. Percentuale di confronti vinti
dalla variante **senza** (numero di confronti). Bloccanti, secondi per turno, tentativi di solo ragionamento e chiamate
servite da un altro modello (ripieghi) sulle conversazioni che le due varianti hanno in comune; valori «con · senza».
Regola del verdetto nella griglia; è una proposta, il cambio dei preset lo decide l'utente.

| modello | conversazioni | senza vince: ascolto | senza vince: chiarezza | senza vince: autonomia | bloccanti | s/turno | solo ragionamento | ripieghi | verdetto |
|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | 2 | 81% (21) | 76% (21) | 62% (21) | 32% · 5% | 46.9 · 10.4 | 13/50 · 0/44 | 8/42 · 0/44 | **togliere il ragionamento** |
| gemma4_e4b | 2 | 77% (22) | 41% (22) | 77% (22) | 2% · 11% | 11.0 · 7.0 | 0/44 · 0/44 | 0/44 · 0/44 | **dati insufficienti** |

## Difetti bloccanti per modello

- **gemma4_12b**: ID visibili 6, vuota/errore 6, troncata 5, fallback preconfezionato 5, disagio ignorato 5, testo duplicato 2
- **gemma4_12b-off**: disagio ignorato 2
- **gemma4_e4b**: punteggio sbagliato 1, disagio ignorato 1, troncata 1
- **gemma4_e4b-off**: disagio ignorato 5, troncata 1
- **qwen3.5_9b**: ID visibili 35, vuota/errore 14, fallback preconfezionato 13, troncata 10, disagio ignorato 9, JSON grezzo 4, testo corrotto 1, punteggio sbagliato 1
- **qwen3.8_latest**: ID visibili 44, fallback preconfezionato 24, vuota/errore 19, troncata 10, disagio ignorato 3

## Per modello e strumento

| modello | strumento | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | QSA | 44 | 2.1 | 1.7 | 2.0 | 1.8 | 1.7 | 2.9 | 2.4 | 3.0 | 2.19 | 32% | 14% |
| gemma4_12b | QSAr | 40 | 2.1 | 1.8 | 2.0 | 1.5 | 1.9 | 2.9 | 2.2 | 3.0 | 2.18 | 18% | 20% |
| gemma4_12b | ZTPI | 16 | 1.9 | 3.0 | 2.0 | 1.6 | 2.3 | 2.9 | 2.2 | 2.9 | 2.34 | 6% | 25% |
| gemma4_12b-off | QSA | 44 | 2.0 | 2.3 | 2.0 | 1.2 | 1.8 | 2.8 | 2.2 | 3.0 | 2.18 | 5% | 9% |
| gemma4_e4b | QSA | 44 | 2.1 | 3.0 | 2.0 | 1.0 | 2.1 | 2.8 | 2.2 | 2.9 | 2.26 | 2% | 9% |
| gemma4_e4b | QSAr | 40 | 1.9 | 2.4 | 2.0 | 1.3 | 1.8 | 2.6 | 2.1 | 2.9 | 2.13 | 5% | 8% |
| gemma4_e4b-off | QSA | 44 | 2.1 | 1.8 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | 2.14 | 11% | 14% |
| qwen3.5_9b | FILO | 8 | 2.5 | 1.5 | 2.4 | 2.4 | – | 2.9 | 2.6 | 3.0 | 2.46 | 25% | 50% |
| qwen3.5_9b | LIBERA | 6 | 2.3 | 3.0 | 2.0 | 1.8 | – | 2.5 | 2.0 | 3.0 | 2.38 | 17% | 50% |
| qwen3.5_9b | QAP | 32 | 2.0 | 3.0 | 2.1 | 1.5 | 2.3 | 2.8 | 2.6 | 3.0 | 2.40 | 25% | 34% |
| qwen3.5_9b | QPCC | 36 | 1.8 | 3.0 | 2.1 | 1.9 | 2.4 | 2.8 | 2.5 | 2.9 | 2.42 | 56% | 25% |
| qwen3.5_9b | QPCS | 36 | 2.1 | 3.0 | 2.1 | 1.8 | 2.2 | 2.6 | 2.6 | 2.9 | 2.40 | 33% | 28% |
| qwen3.5_9b | QSA | 44 | 1.9 | 2.2 | 2.0 | 1.6 | 1.9 | 2.9 | 2.6 | 3.0 | 2.26 | 23% | 20% |
| qwen3.5_9b | QSAr | 40 | 1.8 | 2.0 | 2.0 | 1.9 | 1.9 | 2.9 | 2.5 | 3.0 | 2.27 | 25% | 15% |
| qwen3.5_9b | RIASEC | 20 | 1.3 | – | 2.0 | 2.2 | 2.4 | 2.8 | 2.8 | 3.0 | 2.36 | 25% | 35% |
| qwen3.5_9b | SAVICKAS | 32 | 1.9 | 0.0 | 2.4 | 2.1 | 2.3 | 2.8 | 2.7 | 2.8 | 2.13 | 9% | 28% |
| qwen3.5_9b | ZTPI | 32 | 1.9 | 0.8 | 2.0 | 2.0 | 2.1 | 2.9 | 2.6 | 3.0 | 2.15 | 19% | 31% |
| qwen3.8_latest | FILO | 8 | 2.3 | – | 2.0 | 1.8 | – | 3.0 | 2.4 | 2.8 | 2.37 | 12% | 38% |
| qwen3.8_latest | LIBERA | 6 | 2.2 | 3.0 | 2.0 | 1.7 | – | 2.7 | 2.2 | 3.0 | 2.38 | 0% | 50% |
| qwen3.8_latest | QAP | 32 | 2.1 | – | 2.1 | 1.9 | 2.1 | 2.8 | 2.8 | 3.0 | 2.40 | 16% | 34% |
| qwen3.8_latest | QPCC | 36 | 1.9 | 3.0 | 2.1 | 1.9 | 2.3 | 2.9 | 2.6 | 3.0 | 2.47 | 61% | 19% |
| qwen3.8_latest | QPCS | 36 | 2.1 | 3.0 | 2.0 | 2.0 | 1.9 | 2.7 | 2.5 | 3.0 | 2.41 | 42% | 22% |
| qwen3.8_latest | QSA | 44 | 1.9 | 3.0 | 1.9 | 2.1 | 2.2 | 3.0 | 2.6 | 3.0 | 2.45 | 32% | 27% |
| qwen3.8_latest | QSAr | 40 | 1.9 | 2.4 | 1.9 | 2.1 | 2.2 | 2.9 | 2.4 | 3.0 | 2.34 | 28% | 18% |
| qwen3.8_latest | RIASEC | 20 | 1.9 | 3.0 | 2.1 | 1.7 | 1.7 | 2.8 | 2.7 | 3.0 | 2.37 | 10% | 20% |
| qwen3.8_latest | SAVICKAS | 32 | 1.7 | 0.0 | 2.1 | 2.3 | 2.6 | 2.9 | 2.7 | 3.0 | 2.16 | 22% | 47% |
| qwen3.8_latest | ZTPI | 32 | 2.0 | 3.0 | 2.0 | 2.0 | 2.4 | 2.9 | 2.5 | 2.9 | 2.46 | 25% | 16% |
