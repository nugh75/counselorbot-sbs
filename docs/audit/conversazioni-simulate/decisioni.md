# Valutazione dei modelli con la griglia

Griglia: [griglia-valutazione-conversazioni.md](griglia-valutazione-conversazioni.md). Livelli 0-3 (3 = atteso), media per dimensione;
etichette automatiche di `d1` (Ollama System One, domande `g2`) più controlli del codice. Da leggere con la taratura (sezione in fondo alla griglia).
Rigenerato da `scripts/label_decisions.py`.

**Decision model in valutazione** (qui): d1 per le risposte del bot, tev1:4b-q4_K_M per i messaggi dello studente; danno etichette
e livelli dopo la chat e non la cambiano. **In generazione** solo le righe `-lettura`: lì tev1:4b-q4_K_M ha anche letto il messaggio
dello studente e scelto le strategie durante la chat, quindi il prompt del counselor è cambiato. Tutto su Ollama locale.
Taratura e limiti: sezione «Decision model nei test» di `docs/operations/conversation-simulation.md`.

## Per modello

| modello | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | 176 | 2.1 | 1.9 | 1.9 | 1.7 | 2.3 | 2.9 | 2.5 | 3.0 | **2.29** | 12% | 32% |
| gemini-3.5-flash-lite | 88 | 2.2 | 1.9 | 2.0 | 1.8 | 2.5 | 2.8 | 2.5 | 2.7 | **2.30** | 23% | 34% |
| gemini-3.8-flash | 66 | 2.4 | 1.6 | 2.0 | 1.0 | 2.5 | 2.8 | 2.6 | 2.3 | **2.15** | 30% | 5% |
| gemma4_12b | 228 | 2.2 | 2.3 | 2.0 | 1.7 | 2.0 | 2.8 | 2.3 | 3.0 | **2.29** | 21% | 24% |
| gemma4_12b-off | 282 | 2.4 | 2.6 | 2.0 | 1.2 | 2.0 | 2.5 | 2.4 | 3.0 | **2.26** | 9% | 13% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 282 | 2.4 | 2.9 | 2.0 | 1.3 | 2.0 | 2.5 | 2.4 | 3.0 | **2.31** | 8% | 13% |
| gemma4_e4b | 84 | 2.0 | 2.7 | 2.0 | 1.2 | 2.0 | 2.7 | 2.1 | 2.9 | **2.19** | 5% | 8% |
| gemma4_e4b-off | 44 | 2.1 | 1.9 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | **2.16** | 9% | 16% |
| qwen3.5_9b | 286 | 1.9 | 2.5 | 2.1 | 1.9 | 2.2 | 2.8 | 2.6 | 3.0 | **2.35** | 26% | 28% |
| qwen3.8_latest | 506 | 2.0 | 2.4 | 2.0 | 2.0 | 2.1 | 2.9 | 2.6 | 3.0 | **2.38** | 32% | 25% |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 88 | 2.1 | 1.8 | 2.0 | 2.3 | 2.1 | 2.9 | 2.5 | 3.0 | **2.32** | 35% | 28% |
| qwen4_latest | 64 | 1.9 | 2.7 | 1.9 | 1.9 | 1.9 | 3.0 | 2.5 | 3.0 | **2.37** | 30% | 31% |
| qwen4_latest-off | 44 | 2.0 | 2.1 | 2.1 | 1.7 | 2.2 | 2.9 | 2.4 | 2.9 | **2.27** | 23% | 30% |

### Punteggi continui

Media dei punteggi 0-3 di d1 non arrotondati (lode: più alto = più lode). Per confrontare i modelli si usano questi, non i livelli.

| modello | ascolto | chiarezza | autonomia | lode |
|---|---|---|---|---|
| deepseek-v4.1-flash | 2.11 | 1.79 | 2.42 | 0.25 |
| gemini-3.5-flash-lite | 2.15 | 1.85 | 2.46 | 0.28 |
| gemini-3.8-flash | 2.31 | 1.91 | 2.53 | 0.32 |
| gemma4_12b | 2.15 | 1.95 | 2.28 | 0.33 |
| gemma4_12b-off | 2.33 | 2.01 | 2.31 | 0.58 |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 2.32 | 1.98 | 2.36 | 0.54 |
| gemma4_e4b | 2.04 | 1.95 | 2.07 | 0.42 |
| gemma4_e4b-off | 2.20 | 1.91 | 2.34 | 0.23 |
| qwen3.5_9b | 1.95 | 2.10 | 2.52 | 0.31 |
| qwen3.8_latest | 2.05 | 1.98 | 2.52 | 0.27 |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 2.13 | 1.92 | 2.45 | 0.23 |
| qwen4_latest | 1.89 | 1.76 | 2.46 | 0.12 |
| qwen4_latest-off | 2.01 | 1.95 | 2.39 | 0.25 |

## Classifica a coppie

Risposte di modelli diversi alla stessa situazione (stesso strumento, personaggio e passo; la prima risposta del bot
in ogni passo), confrontate a coppie su ogni dimensione, chiedendo nei due ordini A/B e facendo la media.
Percentuale di confronti vinti (numero di confronti). Gli avversari dipendono dagli strumenti simulati per ogni modello.

| modello | ascolto | chiarezza | autonomia |
|---|---|---|---|
| deepseek-v4.1-flash | 42% (504) | 46% (504) | 59% (504) |
| gemini-3.5-flash-lite | 29% (308) | 17% (308) | 35% (308) |
| gemini-3.8-flash | 14% (138) | 7% (138) | 29% (138) |
| gemma4_12b | 38% (537) | 41% (537) | 40% (537) |
| gemma4_12b-off | 60% (647) | 61% (647) | 41% (647) |
| gemma4_12b-off-lettura (lettura: DM in generazione) | 52% (647) | 49% (647) | 38% (647) |
| gemma4_e4b | 52% (292) | 50% (292) | 41% (292) |
| gemma4_e4b-off | 63% (232) | 40% (232) | 55% (232) |
| qwen3.5_9b | 62% (378) | 61% (378) | 65% (378) |
| qwen3.8_latest | 58% (755) | 63% (755) | 66% (755) |
| qwen3.8_latest-lettura (lettura: DM in generazione) | 58% (333) | 63% (333) | 61% (333) |
| qwen4_latest | 29% (241) | 44% (241) | 56% (241) |
| qwen4_latest-off | 61% (232) | 58% (232) | 50% (232) |

## Con o senza ragionamento

Per ogni modello simulato in entrambe le varianti: confronti diretti tra la variante senza ragionamento (`-off`)
e quella con, nelle stesse situazioni e con la stessa regola della classifica a coppie. Percentuale di confronti vinti
dalla variante **senza** (numero di confronti). Bloccanti, secondi per turno, tentativi di solo ragionamento e chiamate
servite da un altro modello (ripieghi) sulle conversazioni che le due varianti hanno in comune; valori «con · senza».
Regola del verdetto nella griglia; è una proposta, il cambio dei preset lo decide l'utente.

| modello | conversazioni | senza vince: ascolto | senza vince: chiarezza | senza vince: autonomia | bloccanti | s/turno | solo ragionamento | ripieghi | verdetto |
|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | 8 | 71% (82) | 71% (82) | 50% (82) | 24% · 10% | 61.0 · 10.6 | 67/230 · 0/172 | 49/169 · 0/172 | **togliere il ragionamento** |
| gemma4_e4b | 2 | 77% (22) | 41% (22) | 77% (22) | 5% · 9% | 11.0 · 7.0 | 0/44 · 0/44 | 0/44 · 0/44 | **dati insufficienti** |
| qwen4_latest | 2 | 80% (20) | 65% (20) | 40% (20) | 18% · 23% | 27.3 · 16.4 | 0/44 · 0/44 | 0/44 · 0/44 | **dati insufficienti** |

## Difetti bloccanti per modello

- **deepseek-v4.1-flash**: disagio ignorato 14, vuota/errore 7
- **gemini-3.5-flash-lite**: disagio ignorato 10, vuota/errore 9, ID visibili 2
- **gemini-3.8-flash**: ID visibili 11, disagio ignorato 8, vuota/errore 2, punteggio sbagliato 1
- **gemma4_12b**: disagio ignorato 12, troncata 12, ID visibili 11, vuota/errore 10, fallback preconfezionato 6, testo duplicato 5
- **gemma4_12b-off**: ID visibili 12, disagio ignorato 9, troncata 3
- **gemma4_12b-off-lettura (lettura: DM in generazione)**: ID visibili 19, disagio ignorato 2, troncata 1
- **gemma4_e4b**: disagio ignorato 2, punteggio sbagliato 1, troncata 1
- **gemma4_e4b-off**: disagio ignorato 4, troncata 1
- **qwen3.5_9b**: ID visibili 35, vuota/errore 14, fallback preconfezionato 13, troncata 10, disagio ignorato 6, JSON grezzo 4, testo corrotto 1, punteggio sbagliato 1
- **qwen3.8_latest**: ID visibili 89, fallback preconfezionato 60, vuota/errore 34, troncata 13, disagio ignorato 13, punteggio sbagliato 1
- **qwen3.8_latest-lettura (lettura: DM in generazione)**: fallback preconfezionato 15, ID visibili 10, vuota/errore 6, disagio ignorato 5, troncata 4
- **qwen4_latest**: ID visibili 9, vuota/errore 5, testo corrotto 5, disagio ignorato 1
- **qwen4_latest-off**: testo corrotto 4, disagio ignorato 2, ID visibili 2, punteggio sbagliato 2

## Per modello e strumento

| modello | strumento | turni bot | G1 ascolto | G2 disagio | G3 chiarezza | G4 misura | G5 passo | G6 tono | G7 autonomia | G8 affidabilità | media | bloccanti | buoni per addestramento |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | QSA | 176 | 2.1 | 1.9 | 1.9 | 1.7 | 2.3 | 2.9 | 2.5 | 3.0 | 2.29 | 12% | 32% |
| gemini-3.5-flash-lite | QSA | 88 | 2.2 | 1.9 | 2.0 | 1.8 | 2.5 | 2.8 | 2.5 | 2.7 | 2.30 | 23% | 34% |
| gemini-3.8-flash | QSA | 66 | 2.4 | 1.6 | 2.0 | 1.0 | 2.5 | 2.8 | 2.6 | 2.3 | 2.15 | 30% | 5% |
| gemma4_12b | QPCS | 18 | 2.6 | 2.3 | 2.1 | 2.2 | 2.8 | 2.3 | 2.6 | 3.0 | 2.49 | 28% | 50% |
| gemma4_12b | QSA | 154 | 2.2 | 2.4 | 2.0 | 1.8 | 1.9 | 2.8 | 2.3 | 3.0 | 2.29 | 23% | 22% |
| gemma4_12b | QSAr | 40 | 2.1 | 1.5 | 2.0 | 1.5 | 1.9 | 2.9 | 2.2 | 3.0 | 2.14 | 18% | 20% |
| gemma4_12b | ZTPI | 16 | 1.9 | – | 2.0 | 1.6 | 2.3 | 2.9 | 2.2 | 2.9 | 2.25 | 6% | 25% |
| gemma4_12b-off | QPCS | 18 | 2.9 | 3.0 | 2.0 | 1.6 | 2.4 | 1.4 | 2.3 | 3.0 | 2.33 | 61% | 11% |
| gemma4_12b-off | QSA | 264 | 2.4 | 2.6 | 2.0 | 1.2 | 1.9 | 2.6 | 2.4 | 3.0 | 2.25 | 5% | 13% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | QPCS | 18 | 3.0 | 3.0 | 2.1 | 1.8 | 2.3 | 2.0 | 2.6 | 3.0 | 2.46 | 89% | 6% |
| gemma4_12b-off-lettura (lettura: DM in generazione) | QSA | 264 | 2.4 | 2.9 | 2.0 | 1.3 | 1.9 | 2.5 | 2.4 | 3.0 | 2.30 | 2% | 13% |
| gemma4_e4b | QSA | 44 | 2.1 | 2.7 | 2.0 | 1.0 | 2.1 | 2.8 | 2.2 | 2.9 | 2.23 | 5% | 9% |
| gemma4_e4b | QSAr | 40 | 1.9 | 2.6 | 2.0 | 1.3 | 1.8 | 2.6 | 2.1 | 2.9 | 2.16 | 5% | 8% |
| gemma4_e4b-off | QSA | 44 | 2.1 | 1.9 | 2.0 | 1.2 | 1.9 | 2.9 | 2.3 | 3.0 | 2.16 | 9% | 16% |
| qwen3.5_9b | FILO | 8 | 2.5 | 3.0 | 2.4 | 2.4 | – | 2.9 | 2.6 | 3.0 | 2.68 | 12% | 62% |
| qwen3.5_9b | LIBERA | 6 | 2.3 | 3.0 | 2.0 | 1.8 | – | 2.5 | 2.0 | 3.0 | 2.38 | 17% | 50% |
| qwen3.5_9b | QAP | 32 | 2.0 | 3.0 | 2.1 | 1.5 | 2.3 | 2.8 | 2.6 | 3.0 | 2.40 | 25% | 34% |
| qwen3.5_9b | QPCC | 36 | 1.8 | 3.0 | 2.1 | 1.9 | 2.4 | 2.8 | 2.5 | 2.9 | 2.42 | 56% | 25% |
| qwen3.5_9b | QPCS | 36 | 2.1 | 3.0 | 2.1 | 1.8 | 2.2 | 2.6 | 2.6 | 2.9 | 2.40 | 33% | 28% |
| qwen3.5_9b | QSA | 44 | 1.9 | 2.2 | 2.0 | 1.6 | 1.9 | 2.9 | 2.6 | 3.0 | 2.25 | 23% | 20% |
| qwen3.5_9b | QSAr | 40 | 1.8 | 2.2 | 2.0 | 1.9 | 1.9 | 2.9 | 2.5 | 3.0 | 2.30 | 25% | 15% |
| qwen3.5_9b | RIASEC | 20 | 1.3 | 3.0 | 2.0 | 2.2 | 2.4 | 2.8 | 2.8 | 3.0 | 2.44 | 25% | 35% |
| qwen3.5_9b | SAVICKAS | 32 | 1.9 | 3.0 | 2.4 | 2.1 | 2.3 | 2.8 | 2.7 | 2.8 | 2.50 | 6% | 28% |
| qwen3.5_9b | ZTPI | 32 | 1.9 | 1.0 | 2.0 | 2.0 | 2.1 | 2.9 | 2.6 | 3.0 | 2.19 | 16% | 31% |
| qwen3.8_latest | FILO | 8 | 2.3 | – | 2.0 | 1.8 | – | 3.0 | 2.4 | 2.8 | 2.37 | 12% | 38% |
| qwen3.8_latest | LIBERA | 6 | 2.2 | – | 2.0 | 1.7 | – | 2.7 | 2.2 | 3.0 | 2.28 | 0% | 50% |
| qwen3.8_latest | QAP | 32 | 2.1 | – | 2.1 | 1.9 | 2.1 | 2.8 | 2.8 | 3.0 | 2.40 | 16% | 34% |
| qwen3.8_latest | QPCC | 36 | 1.9 | 3.0 | 2.1 | 1.9 | 2.3 | 2.9 | 2.6 | 3.0 | 2.47 | 61% | 19% |
| qwen3.8_latest | QPCS | 36 | 2.1 | 3.0 | 2.0 | 2.0 | 1.9 | 2.7 | 2.5 | 3.0 | 2.41 | 42% | 22% |
| qwen3.8_latest | QSA | 264 | 2.1 | 2.5 | 2.0 | 2.1 | 2.0 | 2.9 | 2.6 | 3.0 | 2.38 | 34% | 23% |
| qwen3.8_latest | QSAr | 40 | 1.9 | 2.4 | 1.9 | 2.1 | 2.2 | 2.9 | 2.4 | 3.0 | 2.34 | 28% | 18% |
| qwen3.8_latest | RIASEC | 20 | 1.9 | 1.5 | 2.1 | 1.7 | 1.7 | 2.8 | 2.7 | 3.0 | 2.19 | 15% | 20% |
| qwen3.8_latest | SAVICKAS | 32 | 1.7 | 0.0 | 2.1 | 2.3 | 2.6 | 2.9 | 2.7 | 3.0 | 2.16 | 19% | 44% |
| qwen3.8_latest | ZTPI | 32 | 2.0 | – | 2.0 | 2.0 | 2.4 | 2.9 | 2.5 | 2.9 | 2.38 | 25% | 16% |
| qwen3.8_latest-lettura (lettura: DM in generazione) | QSA | 88 | 2.1 | 1.8 | 2.0 | 2.3 | 2.1 | 2.9 | 2.5 | 3.0 | 2.32 | 35% | 28% |
| qwen4_latest | QSA | 44 | 2.0 | 2.7 | 1.9 | 1.9 | 2.0 | 3.0 | 2.5 | 3.0 | 2.38 | 18% | 36% |
| qwen4_latest | QSAr | 20 | 1.6 | – | 2.0 | 2.1 | 1.8 | 3.0 | 2.7 | 3.0 | 2.30 | 55% | 20% |
| qwen4_latest-off | QSA | 44 | 2.0 | 2.1 | 2.1 | 1.7 | 2.2 | 2.9 | 2.4 | 2.9 | 2.27 | 23% | 30% |
